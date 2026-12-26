// A small static server for the private build (tools/private_site.sh): plain files, on this Mac only (127.0.0.1).
//   node web/scripts/serve.mjs <folder> [port]
// A page's address has no .html, as on the published site: /core/AEM is core/AEM.html, / is index.html.

import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize, resolve, sep } from 'node:path';

const [folder = 'build', port = '4174'] = process.argv.slice(2);
const ROOT = resolve(folder);
const TYPES = {
	'.html': 'text/html; charset=utf-8',
	'.js': 'text/javascript; charset=utf-8',
	'.css': 'text/css; charset=utf-8',
	'.json': 'application/json',
	'.svg': 'image/svg+xml',
	'.png': 'image/png',
	'.ico': 'image/x-icon',
	'.txt': 'text/plain; charset=utf-8',
	'.woff2': 'font/woff2'
};

async function isFile(path) {
	try {
		return (await stat(path)).isFile();
	} catch {
		return false;
	}
}

async function find(path) {
	for (const candidate of [path, `${path}.html`, join(path, 'index.html')]) {
		if (await isFile(candidate)) return candidate;
	}
	return null;
}

createServer(async (req, res) => {
	const url = new URL(req.url ?? '/', 'http://127.0.0.1');
	const path = join(ROOT, normalize(decodeURIComponent(url.pathname)));
	if (path !== ROOT && !path.startsWith(ROOT + sep)) {
		res.writeHead(403).end();
		return;
	}
	const found = await find(path);
	if (!found) {
		res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' }).end('Not found');
		return;
	}
	res.writeHead(200, {
		'content-type': TYPES[extname(found)] ?? 'application/octet-stream',
		'cache-control': 'no-store'
	});
	res.end(await readFile(found));
}).listen(Number(port), '127.0.0.1', () => {
	console.log(`Private site: http://127.0.0.1:${port}/  (this Mac only – Ctrl-C to stop)`);
});
