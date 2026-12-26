// RichText is a sentence the model wrote (valuescreen/site/out.py rich()): **bold** and line breaks, nothing else.
// It is split into plain pieces here and shown as text – the app never renders HTML from the data.

export interface Piece {
	text: string;
	bold: boolean;
}

/** "At **$12** a share\nnext" → [[{At ,plain}, {$12,bold}, { a share,plain}], [{next,plain}]] – one array per line. */
export function parse(text: string | null | undefined): Piece[][] {
	if (!text) return [];
	return text.split('\n').map((line) =>
		line
			.split('**')
			.map((part, i) => ({ text: part, bold: i % 2 === 1 }))
			.filter((p) => p.text !== '')
	);
}

/** The same sentence without its marks, for search and tooltips. */
export function plain(text: string | null | undefined): string {
	return (text ?? '').replaceAll('**', '');
}
