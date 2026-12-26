// The private research report for one week's capture (tools/research.py). Private build only: outside it there are
// no weeks, so the route makes no pages.

import { listPrivate, readPrivate } from '#lib/server/data.ts';
import type { ResearchPage } from '#lib/types.ts';
import type { EntryGenerator, PageServerLoad } from './$types';

export const entries: EntryGenerator = () => listPrivate('research').map((week) => ({ week }));

export const load: PageServerLoad = ({ params }) => ({
	page: readPrivate<ResearchPage>(`research/${params.week}.json`),
	run: listPrivate('research'), // the weeks that have a page, to move between them
	width: 1320
});
