// The price charts' data as static files: /charts/us-screen/AAPL.chart.json is data/us-screen/AAPL.chart.json. Kept out
// of the pages themselves (100–300 KB each), so a page opens at once and its chart loads when it scrolls into view.

import { json } from '@sveltejs/kit';
import { readdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import { DATA_DIR, readPage } from '#lib/server/data.ts';
import type { PriceChart } from '#lib/types.ts';
import type { EntryGenerator, RequestHandler } from './$types';

export const prerender = true;

/** Every chart file under data/. */
export const entries: EntryGenerator = () =>
	(readdirSync(DATA_DIR, { recursive: true }) as string[])
		.filter((f) => f.endsWith('.chart.json'))
		.map((f) => ({ path: relative(DATA_DIR, join(DATA_DIR, f)).split('\\').join('/') }));

export const GET: RequestHandler = ({ params }) => json(readPage<PriceChart>(params.path));
