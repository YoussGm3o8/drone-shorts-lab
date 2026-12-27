// node engine/render.mjs <short.js> <out_dir> [--workers 3] [--range a:b] [--frames 1,2,3] [--still name,name] [--meta file.json]
// Opens headless Chromium pages (WebGL on SwiftShader, no GPU needed). Frames already on disk are skipped unless --force.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module';
const HERE = path.dirname(fileURLToPath(import.meta.url)), R10 = path.dirname(HERE), NM = process.env.NODE_MODULES || path.join(R10, 'node_modules');
const puppeteer = (await import(createRequire(NM + '/x.js').resolve('puppeteer-core'))).default;
const A = process.argv.slice(2), opt = k => { const i = A.indexOf('--' + k); return i < 0 ? null : (A[i + 1] ?? true); }, has = k => A.includes('--' + k);
const [mod, out] = A; fs.mkdirSync(out, { recursive: true });
const MIME = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.json': 'application/json' };
const srv = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split('?')[0]); p = p.startsWith('/THREE/') ? path.join(NM, 'three', p.slice(7)) : p.startsWith('/FONTS/') ? path.join(process.env.HOME, '.fonts', path.basename(p)) : path.join(R10, path.normalize('/' + p));
  fs.readFile(p, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); r.end(e ? '' : d); }); }).listen(0, '127.0.0.1');
await new Promise(r => srv.on('listening', r)); const port = srv.address().port;
const br = await puppeteer.launch({ executablePath: process.env.WII_CHROME || path.join(R10, 'chrome-headless-shell'), headless: 'shell', protocolTimeout: 600000,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--disable-dev-shm-usage', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--js-flags=--max-old-space-size=3000'] });
async function open(k) {
  for (let n = 0; ; n++) {
    const pg = await br.newPage(); let err = ''; pg.on('console', m => { if (['error', 'warn', 'log'].includes(m.type()) && !/GPU stall|swiftshader|WebGL-/i.test(m.text())) { console.log(`[p${k}]`, m.text().slice(0, 900)); } }); pg.on('pageerror', e => console.log('pageerror', e.message));
    try { await pg.goto(`http://127.0.0.1:${port}/engine/page.html?m=/shorts/${path.basename(mod)}&rs=${opt("rs") || .75}${has('nocap') ? '&nocap=1' : ''}`); await pg.waitForFunction('window.ready||window.fail', { timeout: 120000 }); if (await pg.evaluate('window.fail')) { err = await pg.evaluate('window.fail'); if (!/context/i.test(err)) { console.log(err); process.exit(1); } throw Error(err); } return pg; }
    catch (e) { if (n >= 4) throw e; console.log('retry', String(e.message).slice(0, 100)); await pg.close(); await new Promise(r => setTimeout(r, 1500)); }
  }
}
const save = (f, u) => fs.writeFileSync(path.join(out, f), Buffer.from(u.split(',')[1], 'base64'));
const p0 = await open(0), meta = await p0.evaluate('window.meta'), N = Math.round(meta.dur * meta.fps);
if (opt('meta')) fs.writeFileSync(opt('meta'), JSON.stringify(meta, null, 1));
if (opt('still')) { for (const s of opt('still').split(',')) { save(s + '.jpg', await p0.evaluate(s => window.still(s), s)); console.log('still', s); } }
else {
  let L = [...Array(N).keys()]; if (opt('range')) { const [a, b] = opt('range').split(':').map(Number); L = L.slice(a, b); } if (opt('frames')) L = opt('frames').split(',').map(Number); if (opt('every')) L = L.filter(i => i % +opt('every') === 0);
  if (!has('force')) L = L.filter(i => !fs.existsSync(path.join(out, String(i).padStart(5, '0') + '.jpg')));
  let done = 0; const t0 = Date.now(), tot = L.length, w = Math.min(+(opt('workers') || 3), tot);
  const work = async pg => { while (L.length) { const i = L.shift(); save(String(i).padStart(5, '0') + '.jpg', await pg.evaluate(i => window.frame(i), i)); if (++done % 60 === 0) console.log(`${done}/${tot} ${((Date.now() - t0) / 1000 / done).toFixed(3)} s/frame`); } };
  const ps = [work(p0)]; for (let k = 1; k < w; k++) { const pg = await open(k); ps.push(work(pg)); } await Promise.all(ps);
  console.log(`DONE frames=${done} of ${N} per_frame=${((Date.now() - t0) / 1000 / Math.max(1, done)).toFixed(3)}`);
}
await br.close(); srv.close();
