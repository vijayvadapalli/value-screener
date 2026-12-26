// The miners quick screen: about 280 miners from the mining ETFs, in one table.

import { readPage } from '#lib/server/data.ts';
import type { MinersScreenPage } from '#lib/types.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = () => ({
	page: readPage<MinersScreenPage>('miners-screen.json'),
	width: 1640
});
