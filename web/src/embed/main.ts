// The built company-page file: the site's company page and price chart for pages outside the site.
//
// `npm run build:embed` turns this into one classic script, valuescreen/embed/vs-company.js: the components, their
// styles, the site's palette (app.css) and the chart library, with nothing to fetch. A classic script, not a
// module, so a page opened from disk (file://) can load it. It sets window.ValueScreener:
//
//   const places = ValueScreener.mountCompany(element, file);   // file: an EmbeddedCompany (types.ts)
//   const places = ValueScreener.mountChart(element, chart);    // chart: a PriceChart file, drawn on its own
//
// Each returns the empty elements where the page can put its own parts – afterHead (under the heading), beforeChart
// and afterChart (just above and under the price chart) and end (after the notes and sources), null where the view
// has no such place – and destroy(). The python side writes the files: `valuescreen run --tickers … --pages <name> --out <folder>`.
// portfolio-manager uses it for its holding pages; the two projects share only this file and the JSON shape.

import { flushSync, mount, unmount } from 'svelte';
import css from '../app.css?inline';
import Embedded from './Embedded.svelte';
import type { EmbeddedCompany, PriceChart as ChartFile } from '#lib/types.ts';

/** The EmbeddedCompany schema version this build draws; a page can check it against the file's `schema`. */
export const schema = 1;

export interface Places {
	afterHead: HTMLElement | null;
	beforeChart: HTMLElement | null;
	afterChart: HTMLElement | null;
	end: HTMLElement | null;
	destroy(): void;
}

/** The site's palette and base styles, once per page, before the page's own styles so they can override them. */
function addStyle() {
	if (document.getElementById('vs-style')) return;
	const style = document.createElement('style');
	style.id = 'vs-style';
	style.textContent = css;
	document.head.prepend(style);
}

function place(target: HTMLElement, props: { page?: EmbeddedCompany['page']; chart?: ChartFile | null }): Places {
	addStyle();
	const app = mount(Embedded, { target, props });
	flushSync(); // drawn now, so the places exist when this returns
	const at = (name: string) => target.querySelector<HTMLElement>(`[data-slot="${name}"]`);
	return {
		afterHead: at('after-head'),
		beforeChart: at('before-chart'),
		afterChart: at('after-chart'),
		end: at('end'),
		destroy: () => unmount(app)
	};
}

export function mountCompany(target: HTMLElement, file: EmbeddedCompany): Places {
	return place(target, { page: file.page, chart: file.chart });
}

export function mountChart(target: HTMLElement, chart: ChartFile): Places {
	return place(target, { chart });
}
