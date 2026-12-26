// See https://svelte.dev/docs/kit/types#app.d.ts
// for information about these interfaces
declare global {
	namespace App {
		// interface Error {}
		// interface Locals {}
		interface PageData {
			width?: number; // a page with a wide table sets its own maximum width, in px
		}
		// interface PageState {}
		// interface Platform {}
	}
}

export {};
