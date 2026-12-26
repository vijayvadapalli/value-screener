// The private pages' price charts (the research report's), in the private build only:
// /private/charts/research/2026-12-20/GOLD.chart.json is data-private/research/2026-12-20/GOLD.chart.json.

import { json } from '@sveltejs/kit';
import { privateChartFiles, readPrivate } from '#lib/server/data.ts';
import type { PriceChart } from '#lib/types.ts';
import type { EntryGenerator, RequestHandler } from './$types';

export const prerender = true;

export const entries: EntryGenerator = () => privateChartFiles().map((path) => ({ path }));

export const GET: RequestHandler = ({ params }) => json(readPrivate<PriceChart>(params.path));
