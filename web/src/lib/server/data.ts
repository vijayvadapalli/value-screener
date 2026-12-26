// Reads the pages Python writes (valuescreen/site/) at build time. Server-only: the folder is never shipped as is –
// each page's data goes into its prerendered page.
//
// The public pages come from web/data/ (VS_DATA_DIR points the build at another folder). The private pages come from
// web/data-private/, and only in the private build: tools/private_site.sh sets VS_PRIVATE_DIR, and without it there
// are no private pages at all – the published build never reads that folder.

import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { error } from '@sveltejs/kit';

export const DATA_DIR = resolve(process.env.VS_DATA_DIR ?? 'data');

/** web/data-private/ in the private build; null in the published one. */
export const PRIVATE_DIR = process.env.VS_PRIVATE_DIR ? resolve(process.env.VS_PRIVATE_DIR) : null;

function read<T>(root: string, relpath: string): T {
	const path = join(root, relpath);
	if (!existsSync(path)) error(404, `No data for this page: ${relpath} (run the report that writes it)`);
	return JSON.parse(readFileSync(path, 'utf-8')) as T;
}

function list(root: string, folder: string): string[] {
	const path = join(root, folder);
	if (!existsSync(path)) return [];
	return readdirSync(path)
		.filter((f) => f.endsWith('.json') && !f.endsWith('.chart.json'))
		.map((f) => f.slice(0, -'.json'.length))
		.sort();
}

/** Every chart file under a data folder, as paths relative to it. */
function charts(root: string): string[] {
	if (!existsSync(root)) return [];
	return (readdirSync(root, { recursive: true }) as string[])
		.filter((f) => f.endsWith('.chart.json'))
		.map((f) => relative(root, join(root, f)).split('\\').join('/'));
}

/** One page's data, typed by the caller from #lib/types.ts. A missing file is a 404, so the build names it. */
export function readPage<T>(relpath: string): T {
	return read<T>(DATA_DIR, relpath);
}

/** The JSON files in a folder of data/, without their extension: listPages('lists') → ['core', 'tech', …]. */
export function listPages(folder: string): string[] {
	return list(DATA_DIR, folder);
}

/** Does data/<relpath> exist? */
export function hasPage(relpath: string): boolean {
	return existsSync(join(DATA_DIR, relpath));
}

/** Every chart file under data/. */
export function chartFiles(): string[] {
	return charts(DATA_DIR);
}

/** A private page's data; outside the private build there is none (a 404). */
export function readPrivate<T>(relpath: string): T {
	if (!PRIVATE_DIR) error(404, `Private pages are only in the private build (tools/private_site.sh): ${relpath}`);
	return read<T>(PRIVATE_DIR, relpath);
}

/** The JSON files in a folder of data-private/; none outside the private build. */
export function listPrivate(folder: string): string[] {
	return PRIVATE_DIR ? list(PRIVATE_DIR, folder) : [];
}

/** Every chart file under data-private/; none outside the private build. */
export function privateChartFiles(): string[] {
	return PRIVATE_DIR ? charts(PRIVATE_DIR) : [];
}
