// One company on a list: its verdict, key figures, charts, the full working, and the notes behind it. Every company on
// the core, tech, oil, miners and watchlist lists (and the Indian lists' companies) has one.

import { listPages, readPage } from '#lib/server/data.ts';
import type { CompanyPage } from '#lib/types.ts';
import type { EntryGenerator, PageServerLoad } from './$types';

export const entries: EntryGenerator = () =>
	listPages('lists').flatMap((list) => listPages(`lists/${list}`).map((ticker) => ({ list, ticker })));

export const load: PageServerLoad = ({ params }) => ({
	page: readPage<CompanyPage>(`lists/${params.list}/${params.ticker}.json`),
	width: 1400
});
