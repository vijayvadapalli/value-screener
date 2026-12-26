// The built company-page file (src/embed/main.ts → ../valuescreen/embed/vs-company.js): plain Svelte, no SvelteKit,
// one classic script with its styles inside. `npm run build:embed`; the file is committed, so the Python runs that
// copy it next to their JSON need no Node.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { relative, resolve } from 'node:path';
import { defineConfig, type Plugin } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

const OUT = resolve(import.meta.dirname, '../valuescreen/embed');

/** vs-company.sources.json: every web/src file the build used, with a hash of their contents. The Python tests hash
 *  the same files again, so a change to a component without `npm run build:embed` fails a test. */
function listSources(): Plugin {
	return {
		name: 'list-sources',
		generateBundle(_, bundle) {
			const ids = Object.values(bundle).flatMap((c) => (c.type === 'chunk' ? Object.keys(c.modules) : []));
			const files = [...new Set(ids.map((id) => id.split('?')[0]))]
				.filter((f) => f.startsWith(resolve(import.meta.dirname, 'src')))
				.map((f) => relative(import.meta.dirname, f))
				.sort();
			const hash = createHash('sha256');
			for (const f of files) hash.update(f + '\n').update(readFileSync(resolve(import.meta.dirname, f)));
			writeFileSync(resolve(OUT, 'vs-company.sources.json'), JSON.stringify({ sha256: hash.digest('hex'), files }, null, 1) + '\n');
		}
	};
}

export default defineConfig({
	plugins: [
		svelte({
			compilerOptions: {
				css: 'injected', // each component's styles inside the script
				runes: ({ filename }) => (filename.split(/[/\\]/).includes('node_modules') ? undefined : true)
			}
		}),
		listSources()
	],
	publicDir: false,
	build: {
		outDir: OUT,
		emptyOutDir: false,
		target: 'es2020',
		// one file: an iife build has no code splitting, so the chart library is inside it too
		lib: { entry: 'src/embed/main.ts', name: 'ValueScreener', formats: ['iife'], fileName: () => 'vs-company.js' }
	}
});
