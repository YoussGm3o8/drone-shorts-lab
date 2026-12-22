// node render.mjs <scene_dir> <out_dir> [workers=2] [i0] [i1] [--mask]
// Serves the filesystem on localhost, opens <workers> headless Chromium pages (WebGL on SwiftShader, no GPU needed),
// and writes <out_dir>/00000.jpg ... one frame per pose row. Prints seconds per frame at the end.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const [dir, out, wk = '2', a0, a1] = process.argv.slice(2);
const CHROME = process.env.WII_CHROME || '/root/w/wiir/dl/chrome-headless-shell-linux64/chrome-headless-shell';
fs.mkdirSync(out, { recursive: true });
const MIME = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.obj': 'text/plain', '.bin': 'application/octet-stream' };
const srv = http.createServer((q, r) => {
  const p = decodeURIComponent(q.url.split('?')[0]);
  fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); r.end(d); });
}).listen(0, '127.0.0.1');
await new Promise(r => srv.on('listening', r));
const port = srv.address().port;
const spec = JSON.parse(fs.readFileSync(path.join(dir, 'scene.json')));
const n = spec.n, i0 = +(a0 ?? 0), i1 = +(a1 ?? n), W = +wk;
const br = await puppeteer.launch({ executablePath: CHROME, headless: 'shell',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--disable-dev-shm-usage', `--window-size=${spec.W},${spec.H}`].concat((process.env.WII_ARGS || '').split(' ').filter(Boolean)), dumpio: !!process.env.WII_DUMPIO });
const todo = []; for (let i = i0; i < i1; i++) if (!fs.existsSync(path.join(out, `${String(i).padStart(5, '0')}.jpg`)) || process.env.WII_FORCE) todo.push(i);
let done = 0; const t0 = Date.now();
let initChain = Promise.resolve();
async function worker(k) {
  const pg = await br.newPage(); await pg.setViewport({ width: spec.W, height: spec.H });
  pg.on('console', m => { if (m.type() === 'error' || process.env.WII_LOG) console.log(`[p${k}]`, m.text()); });
  pg.on('pageerror', e => console.log(`[p${k}] pageerror`, e.message));
  // contexts are made one page at a time, with retries: SwiftShader's GPU process sometimes refuses a context
  // that is created at the same moment as another one ("BindToCurrentSequence failed")
  const prev = initChain; let release; initChain = new Promise(r => (release = r)); await prev;
  try {
    for (let tryN = 0; ; tryN++) {
      try {
        await pg.goto(`http://127.0.0.1:${port}${HERE}/page.html`);
        await pg.waitForFunction('window.ready === true && typeof window.init === "function"', { timeout: 60000 });
        await pg.evaluate(d => window.init(d), dir); break;
      } catch (e) { if (tryN >= 4) throw e; console.log(`[p${k}] init retry ${tryN + 1}: ${String(e.message).slice(0, 80)}`); await new Promise(r => setTimeout(r, 1500)); }
    }
  } finally { release(); }
  while (todo.length) {
    const i = todo.shift();
    const url = await pg.evaluate(i => window.frame(i), i);
    fs.writeFileSync(path.join(out, `${String(i).padStart(5, '0')}.jpg`), Buffer.from(url.split(',')[1], 'base64'));
    if (++done % 60 === 0) console.log(`frame ${done}/${i1 - i0}  ${((Date.now() - t0) / 1000 / done).toFixed(3)} s/frame`);
  }
}
const tStart = Date.now();
await Promise.all([...Array(W).keys()].map(worker));
const sec = (Date.now() - tStart) / 1000;
console.log(`WII_DONE frames=${done} wall=${sec.toFixed(1)}s per_frame=${done ? (sec / done).toFixed(3) : 0}`);
await br.close(); srv.close();
