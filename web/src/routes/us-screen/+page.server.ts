// The S&P 500 / Nasdaq-100 quick screen: the value screen of about 520 US large caps, the growth screen with its
// settings panel, and the backtest.

import { readPage } from '#lib/server/data.ts';
import type { UsScreenPage } from '#lib/types.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = () => ({
	page: readPage<UsScreenPage>('us-screen.json'),
	width: 1640
});
