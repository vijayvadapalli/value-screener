// The home page: every report with the date of its last run and how its companies split by signal.

import { hasPage, readPage } from '#lib/server/data.ts';
import { SECTIONS } from '#lib/reports.ts';
import type { SignalCounts } from '#lib/types.ts';
import type { PageServerLoad } from './$types';

export interface ReportSummary {
	asOf: string;
	size: number; // companies screened, or holdings
	unit: string; // "companies" | "holdings"
	counts: SignalCounts | null; // null for the model portfolios
}

// What the home page needs from any report's file: the fields every page type shares.
interface AnyPage {
	as_of: string;
	counts?: SignalCounts;
	companies?: unknown[];
	rows?: unknown[];
	holdings?: unknown[];
}

function summarise(page: AnyPage): ReportSummary {
	const holdings = page.holdings?.length;
	return {
		asOf: page.as_of,
		size: holdings ?? page.companies?.length ?? page.rows?.length ?? 0,
		unit: holdings === undefined ? 'companies' : 'holdings',
		counts: page.counts ?? null
	};
}

export const load: PageServerLoad = () => {
	const summaries: Record<string, ReportSummary> = {};
	for (const report of SECTIONS.flatMap((s) => s.reports)) {
		if (hasPage(report.data)) summaries[report.href] = summarise(readPage<AnyPage>(report.data));
	}
	return { summaries };
};
