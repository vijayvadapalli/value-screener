// One US company's page: how it does against the growth screen, its price chart, EPS by year and key figures. Only the
// companies that make the shortlist or are near it get one (us_screen.page_tickers).

import { listPages, readPage } from '#lib/server/data.ts';
import type { UsCompanyPage } from '#lib/types.ts';
import type { EntryGenerator, PageServerLoad } from './$types';

export const entries: EntryGenerator = () => listPages('us-screen').map((ticker) => ({ ticker }));

export const load: PageServerLoad = ({ params }) => ({
	page: readPage<UsCompanyPage>(`us-screen/${params.ticker}.json`)
});
