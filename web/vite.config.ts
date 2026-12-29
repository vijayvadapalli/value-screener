import { defineConfig } from 'vitest/config';
import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';

// The private build (tools/private_site.sh) is the whole site plus the private pages from web/data-private/. It goes
// to output/private/site/ – never to build/, the folder publish_site.sh uploads – and keeps its working files apart,
// so it cannot leave private pages behind for the published build.
const PRIVATE = Boolean(process.env.VS_PRIVATE_DIR);
const OUT = PRIVATE ? '../output/private/site' : 'build';

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				// Runes everywhere except libraries. Can be removed in Svelte 6.
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			// A static site: every page is rendered at build time from data/ and served as plain files.
			adapter: adapter({ pages: OUT, assets: OUT, strict: true }),
			outDir: PRIVATE ? '.svelte-kit-private' : '.svelte-kit',
			prerender: {
				// a broken link anywhere fails the build
				handleHttpError: 'fail',
				// a route with no pages fails it too – except the private ones, which have none in the published
				// build, and none in the private build until their report has run
				handleUnseenRoutes: ({ routes, message }) => {
					if (routes.some((r) => !r.startsWith('/private/'))) throw new Error(message);
				}
			}
		})
	],
	// the README and ARCHITECTURE.md pages show images from the repo's docs/ (lib/server/docs.ts)
	server: { fs: { allow: ['../docs'] } },
	test: {
		expect: { requireAssertions: true },
		include: ['src/**/*.test.ts']
	}
});
