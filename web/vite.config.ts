import { defineConfig } from 'vitest/config';
import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				// Runes everywhere except libraries. Can be removed in Svelte 6.
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			// A static site: every page is rendered at build time from data/ and served as plain files.
			adapter: adapter({ pages: 'build', assets: 'build', strict: true }),
			// a broken link anywhere fails the build
			prerender: { handleHttpError: 'fail' }
		})
	],
	test: {
		expect: { requireAssertions: true },
		include: ['src/**/*.test.ts']
	}
});
