// The price charts' data as static files: /charts/us-screen/AAPL.chart.json is data/us-screen/AAPL.chart.json. Kept out
// of the pages themselves (100–300 KB each), so a page opens at once and its chart loads when it scrolls into view.

import { json } from '@sveltejs/kit';
import { chartFiles, readPage } from '#lib/server/data.ts';
import type { PriceChart } from '#lib/types.ts';
import type { EntryGenerator, RequestHandler } from './$types';

export const prerender = true;

export const entries: EntryGenerator = () => chartFiles().map((path) => ({ path }));

export const GET: RequestHandler = ({ params }) => json(readPage<PriceChart>(params.path));
