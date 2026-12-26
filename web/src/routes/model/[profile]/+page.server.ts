// A model portfolio: /model/balanced, /model/resources – one page per file in data/model/.

import { listPages, readPage } from '#lib/server/data.ts';
import type { ModelPortfolioPage } from '#lib/types.ts';
import type { EntryGenerator, PageServerLoad } from './$types';

export const entries: EntryGenerator = () => listPages('model').map((profile) => ({ profile }));

export const load: PageServerLoad = ({ params }) => ({
	page: readPage<ModelPortfolioPage>(`model/${params.profile}.json`),
	width: 1500
});
