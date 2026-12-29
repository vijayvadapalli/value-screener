// The repo's own Markdown documents, shown on the site as they are: the README (how to read a report, how values are
// worked out) and docs/ARCHITECTURE.md (the diagram). Read at build time, so the site always shows the files as they
// were when it was built – one copy of the words, in the repo.
//
// Links between the two stay on the site; links to other files in the repo (the PDFs, PROJECT_INSTRUCTIONS.md) go to
// GitHub; images are served by the site itself.

import { readFileSync } from 'node:fs';
import { dirname, join, normalize, resolve } from 'node:path';
import { Marked, type Tokens } from 'marked';

const REPO_ROOT = resolve('..');
const GITHUB = 'https://github.com/vijayvadapalli/value-screener/blob/main/';

/** Every document the site shows, by its path in the repo. */
export const DOCS = {
	'README.md': { href: '/readme', title: 'README' },
	'docs/ARCHITECTURE.md': { href: '/architecture', title: 'Architecture' }
} as const;

export type DocPath = keyof typeof DOCS;

// The images the documents use, as the site's own files (Vite copies each into the build and gives its address).
const IMAGES = import.meta.glob('../../../../docs/**/*.png', {
	eager: true,
	query: '?url',
	import: 'default'
}) as Record<string, string>;

function imageUrl(repoPath: string): string {
	const url = IMAGES[`../../../../${repoPath}`];
	if (!url) throw new Error(`No image ${repoPath} – is it under docs/?`);
	return url;
}

/** GitHub's heading anchor: lower case, punctuation dropped, spaces to hyphens. */
export function slug(text: string): string {
	return text
		.toLowerCase()
		.replace(/<[^>]*>/g, '')
		.replace(/[^\p{L}\p{N}\s_-]/gu, '')
		.replace(/\s/g, '-');
}

/** Where a link in a document should go on the site. */
export function target(href: string, from: DocPath): string {
	if (/^([a-z]+:|#|\/)/i.test(href)) return href;
	const [path, hash] = href.split('#');
	const repoPath = normalize(join(dirname(from), path));
	const doc = DOCS[repoPath as DocPath];
	if (doc) return doc.href + (hash ? `#${hash}` : '');
	return GITHUB + repoPath + (hash ? `#${hash}` : '');
}

/** A document as HTML. */
export function render(path: DocPath): { title: string; html: string } {
	const seen = new Map<string, number>();
	const marked = new Marked({
		gfm: true,
		renderer: {
			heading(this: { parser: { parseInline: (t: Tokens.Generic[]) => string } }, { tokens, depth, text }) {
				const base = slug(text);
				const n = seen.get(base) ?? 0;
				seen.set(base, n + 1);
				const id = n ? `${base}-${n}` : base;
				return `<h${depth} id="${id}">${this.parser.parseInline(tokens)}</h${depth}>\n`;
			},
			link(this: { parser: { parseInline: (t: Tokens.Generic[]) => string } }, { href, tokens }) {
				const to = target(href, path);
				const away = /^https?:/.test(to) ? ' target="_blank" rel="noopener"' : '';
				return `<a href="${to}"${away}>${this.parser.parseInline(tokens)}</a>`;
			},
			// a Mermaid diagram (GitHub draws them) is drawn in the browser by DocPage
			code({ text, lang }) {
				const escaped = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
				return lang === 'mermaid' ? `<pre class="mermaid">${escaped}</pre>\n` : `<pre><code>${escaped}</code></pre>\n`;
			},
			image({ href, text }) {
				const repoPath = normalize(join(dirname(path), href));
				return `<img src="${imageUrl(repoPath)}" alt="${text.replace(/"/g, '&quot;')}" loading="lazy" />`;
			}
		}
	});
	const source = readFileSync(join(REPO_ROOT, path), 'utf-8');
	return { title: DOCS[path].title, html: marked.parse(source, { async: false }) };
}
