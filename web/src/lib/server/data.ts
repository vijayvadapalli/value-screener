// Reads the pages Python writes (valuescreen/site/) at build time. Server-only: the folder is never shipped as is –
// each page's data goes into its prerendered page.
//
// The folder is web/data/ by default; VS_DATA_DIR points the build at another one (the private, local-only build).

import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { error } from '@sveltejs/kit';

export const DATA_DIR = resolve(process.env.VS_DATA_DIR ?? 'data');

/** One page's data, typed by the caller from #lib/types.ts. A missing file is a 404, so the build names it. */
export function readPage<T>(relpath: string): T {
	const path = join(DATA_DIR, relpath);
	if (!existsSync(path)) error(404, `No data for this page: ${relpath} (run the report that writes it)`);
	return JSON.parse(readFileSync(path, 'utf-8')) as T;
}

/** The JSON files in a folder of data/, without their extension: listPages('lists') → ['core', 'tech', …]. */
export function listPages(folder: string): string[] {
	const path = join(DATA_DIR, folder);
	if (!existsSync(path)) return [];
	return readdirSync(path)
		.filter((f) => f.endsWith('.json') && !f.endsWith('.chart.json'))
		.map((f) => f.slice(0, -'.json'.length))
		.sort();
}

/** Does data/<relpath> exist? */
export function hasPage(relpath: string): boolean {
	return existsSync(join(DATA_DIR, relpath));
}
