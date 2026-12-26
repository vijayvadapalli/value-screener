// A list's buy zone with its whole decision log (buy_zone.py, tools/decide.py). Private build only: outside it there
// are no lists here, so the route makes no pages.

import { listPrivate, readPrivate } from '#lib/server/data.ts';
import type { DecisionsPage } from '#lib/types.ts';
import type { EntryGenerator, PageServerLoad } from './$types';

export const entries: EntryGenerator = () => listPrivate('decisions').map((list) => ({ list }));

export const load: PageServerLoad = ({ params }) => ({
	page: readPrivate<DecisionsPage>(`decisions/${params.list}.json`)
});
