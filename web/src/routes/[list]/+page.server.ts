// A list report: core, tech, oil, miners, watchlist, and the Indian lists (Nifty 50, Midcap 150) with their screen.

import { listPages, readPage } from '#lib/server/data.ts';
import type { ListPage } from '#lib/types.ts';
import type { EntryGenerator, PageServerLoad } from './$types';

export const entries: EntryGenerator = () => listPages('lists').map((list) => ({ list }));

export const load: PageServerLoad = ({ params }) => ({
	page: readPage<ListPage>(`lists/${params.list}.json`),
	width: 1640
});
