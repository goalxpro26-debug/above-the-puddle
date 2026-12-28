// Above the Puddle (Game 39) - full-level autoplay sweep (GamePix build).
// Usage (from project root): node verify/sweep_levels.js
// Fresh profile: PLAY starts L1, the A-key bot must win every
// level at the exact generator score with 3 stars and the mission
// met, NEXT LEVEL chains to L12. Writes verify/sweep_results.json.
const { chromium } = require('/home/hatch/workspace/tools/pw-shot/node_modules/playwright-core');
const fs = require('fs');
const path = require('path');
const http = require('http');

const OUT = __dirname;
const PROJ = path.join(OUT, '..');
const W = 1136, H = 640;
const PORT = 8940;
const XY = { titlePlay: [400, 268], winNext: [568, 198] };

const PROOF = JSON.parse(fs.readFileSync(
  path.join(PROJ, 'tools', 'levels_proof.json'), 'utf8'));
const DEFS = {};
PROOF.levels.forEach((l) => { DEFS[l.level] = { bot: l.optimal.score,
  alt: l.optimal.alt, fabric: l.optimal.fabric_left }; });

function findBundleDir() {
  const base = path.join(PROJ, 'dist', 'html5');
  const candidates = [path.join(base, 'Above the Puddle'), base];
  try {
    fs.readdirSync(base).forEach((d) => candidates.push(path.join(base, d)));
  } catch (e) { /* not built */ }
  for (const c of candidates) {
    if (fs.existsSync(path.join(c, 'index.html'))) return c;
  }
  return null;
}
const MIME = { '.html': 'text/html', '.js': 'text/javascript',
  '.wasm': 'application/wasm', '.css': 'text/css', '.png': 'image/png',
  '.json': 'application/json', '.txt': 'text/plain' };
function serveBundle(dir) {
  const server = http.createServer((req, res) => {
    let rel = decodeURIComponent(req.url.split('?')[0]);
    if (rel === '/') rel = '/index.html';
    const full = path.join(dir, rel);
    if (!full.startsWith(dir) || !fs.existsSync(full) ||
        fs.statSync(full).isDirectory()) {
      res.writeHead(404); res.end('not found'); return;
    }
    res.writeHead(200, { 'Content-Type':
      MIME[path.extname(full)] || 'application/octet-stream' });
    fs.createReadStream(full).pipe(res);
  });
  return new Promise((resolve) => {
    server.listen(PORT, '127.0.0.1', () => resolve(server));
  });
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function state(page) {
  const title = await page.title();
  const m = {};
  title.split('|').forEach((part) => {
    const kv = part.split('=');
    if (kv.length === 2) m[kv[0]] = kv[1];
  });
  m._title = title;
  return m;
}
async function waitState(page, pred, timeoutMs) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    const s = await state(page);
    if (pred(s)) return s;
    await sleep(150);
  }
  return await state(page);
}
async function clickHold(page, xy, pred, timeoutMs) {
  await page.mouse.move(xy[0], H - xy[1]);
  await page.mouse.down();
  const t0 = Date.now();
  let s = await state(page);
  while (Date.now() - t0 < (timeoutMs || 12000)) {
    s = await state(page);
    if (pred(s)) break;
    await sleep(200);
  }
  await page.mouse.up();
  await sleep(400);
  return await state(page);
}
async function clickExpect(page, xy, pred, timeoutMs) {
  for (let attempt = 0; attempt < 3; attempt++) {
    const s = await clickHold(page, xy, pred, timeoutMs || 15000);
    if (pred(s)) return s;
  }
  return await state(page);
}
async function refocus(page, click) {
  await page.evaluate(() => {
    const c = document.getElementById('canvas') ||
      document.querySelector('canvas');
    if (c) { c.setAttribute('tabindex', '0'); c.focus(); }
  }).catch(() => {});
  if (click === false) return;
  await page.mouse.move(700, H - 616);
  await page.mouse.down();
  await sleep(600);
  await page.mouse.up();
  await sleep(300);
}
async function setBot(page, on) {
  for (let attempt = 0; attempt < 16; attempt++) {
    const cur = await state(page);
    if (cur.auto === (on ? '1' : '0')) return cur;
    await refocus(page, attempt % 2 === 0);
    await page.keyboard.down('a');
    await sleep(600);
    await page.keyboard.up('a');
    await sleep(300);
    const s = await waitState(page, (x) => x.auto === (on ? '1' : '0'), 8000);
    if (s.auto === (on ? '1' : '0')) return s;
  }
  return await state(page);
}
const num = (s, k) => parseInt(s[k] || '0');

// Local CONNECT forwarder 127.0.0.1:3129 -> egress proxy from env
// (Rice at Closing fix; Chrome cannot auth to the egress proxy).
function startProxyForwarder() {
  return new Promise((resolve) => {
    let u;
    try { u = new URL(process.env.https_proxy || process.env.HTTPS_PROXY || ''); }
    catch (e) { return resolve(null); }
    if (!u.hostname) return resolve(null);
    const net = require('net');
    const auth = 'Basic ' + Buffer.from(
      decodeURIComponent(u.username) + ':' +
      decodeURIComponent(u.password)).toString('base64');
    const srv = net.createServer((client) => {
      client.once('data', (buf) => {
        const head = buf.toString('latin1');
        const m = head.match(/^CONNECT ([^ ]+) HTTP/);
        const up = net.connect(parseInt(u.port || '3128'), u.hostname, () => {
          if (m) {
            up.write('CONNECT ' + m[1] + ' HTTP/1.1\r\nHost: ' + m[1] +
              '\r\nProxy-Authorization: ' + auth + '\r\n\r\n');
            let resp = Buffer.alloc(0);
            const onData = (d) => {
              resp = Buffer.concat([resp, d]);
              const idx = resp.indexOf('\r\n\r\n');
              if (idx < 0) return;
              up.removeListener('data', onData);
              if (/ 200 /.test(resp.slice(0, idx).toString())) {
                client.write('HTTP/1.1 200 Connection Established\r\n\r\n');
                const rest = resp.slice(idx + 4);
                if (rest.length) client.write(rest);
                up.pipe(client); client.pipe(up);
              } else { client.end('HTTP/1.1 502 Bad Gateway\r\n\r\n'); up.destroy(); }
            };
            up.on('data', onData);
          } else {
            const lines = head.split('\r\n');
            lines.splice(1, 0, 'Proxy-Authorization: ' + auth);
            up.write(Buffer.from(lines.join('\r\n'), 'latin1'));
            up.pipe(client); client.pipe(up);
          }
        });
        up.on('error', () => client.destroy());
      });
      client.on('error', () => {});
    });
    srv.on('error', () => resolve(null));
    srv.listen(3129, '127.0.0.1', () => resolve(srv));
  });
}



(async () => {
  await startProxyForwarder();
  const bundle = findBundleDir();
  if (!bundle) {
    console.error('No bundle under dist/html5 (build first)');
    process.exit(2);
  }
  const server = await serveBundle(bundle);
  fs.writeFileSync(path.join(OUT, 'redirect-sweep.html'),
    '<!doctype html>\n<html><body><script>location.href = ' +
    '\'http://localhost:' + PORT + '/index.html\';</script></body></html>\n');
  const browser = await chromium.launch({
    executablePath: '/opt/meta-chromium/chrome',
    args: ['--no-sandbox', '--disable-dev-shm-usage',
      '--allow-file-access-from-files',
      '--use-gl=angle', '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
      '--hatch-webgl-allowed-domains-file=' + path.join(OUT, 'webgl-policy-all.txt'),
      '--hatch-webgl-allowed-domains-sha256=8097045f0459c96c4cdc76e3a1af4e0f43f640b4b59c43d6db35e3641c0264c6',
      '--autoplay-policy=no-user-gesture-required',
      '--disable-features=LocalNetworkAccessChecks,BlockInsecurePrivateNetworkRequests,local-network-access-check',
      '--proxy-server=http://127.0.0.1:3129',
      '--proxy-bypass-list=localhost,127.0.0.1',
      '--single-process',
      '--js-flags=--max-old-space-size=1024',
      '--ignore-certificate-errors'],
  });
  const page = await browser.newPage({
    viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => {
    if (!e.message.includes('browsingTopics')) {
      errors.push('PAGEERROR: ' + e.message);
    }
  });
  page.on('console', (m) => {
    const t = m.text();
    if (t.includes('HeaderLift service response error')) return;
    if (t.includes('Cross-Origin-Opener-Policy header has been ignored')) return;
    if (t.includes('browsingTopics')) return;
    if (t.includes('Failed to load resource')) return;
    if (t.includes('PubMatic')) return;
    if (t.includes('frame-ancestors')) return;
    if (m.type() === 'error') errors.push('CONSOLE: ' + t.slice(0, 300));
  });
  page.on('requestfailed', (r) => {
    const u = r.url();
    let host = '';
    try { host = new URL(u).hostname; } catch (e) { host = u; }
    if (host !== 'localhost' && host !== '127.0.0.1') return;
    if (/favicon\.ico/.test(u)) return;
    errors.push('REQFAIL: ' + u.slice(0, 160));
  });

  await page.goto('file://' + path.join(OUT, 'redirect-sweep.html'),
    { waitUntil: 'load', timeout: 120000 });
  await sleep(9000);
  let s = await waitState(page, (x) => x.screen === 'title', 30000);
  s = await clickExpect(page, XY.titlePlay,
    (x) => x.screen === 'play' && num(x, 'level') === 1, 30000);

  const rows = [];
  for (let lvl = 1; lvl <= 12; lvl++) {
    s = await setBot(page, true);
    s = await waitState(page, (x) => x.screen === 'win', 150000);
    const ok = s.screen === 'win' && num(s, 'level') === lvl &&
      num(s, 'score') === DEFS[lvl].bot && num(s, 'stars') === 3 &&
      s.mok === '1' && num(s, 'alt') === DEFS[lvl].alt &&
      num(s, 'fabric') === DEFS[lvl].fabric;
    rows.push({ level: lvl, ok, score: num(s, 'score'),
      expected: DEFS[lvl].bot, alt: num(s, 'alt'),
      fabric: num(s, 'fabric'), stars: num(s, 'stars'),
      mok: s.mok, title: s._title });
    console.log((ok ? 'PASS' : 'FAIL') + '  L' + lvl +
      ' score=' + num(s, 'score') + '/' + DEFS[lvl].bot +
      ' alt=' + num(s, 'alt') + ' fabric=' + num(s, 'fabric') +
      ' stars=' + num(s, 'stars') + ' mission=' + s.mok);
    if (!ok) break;
    if (lvl < 12) {
      s = await clickExpect(page, XY.winNext,
        (x) => x.screen === 'play' && num(x, 'level') === lvl + 1, 20000);
      if (!(s.screen === 'play' && num(s, 'level') === lvl + 1)) {
        console.log('FAIL  NEXT LEVEL to L' + (lvl + 1) + ' [' + s._title + ']');
        rows.push({ level: lvl + 1, ok: false, title: s._title });
        break;
      }
    }
  }
  const realErrors = errors.filter((e) =>
    !/favicon/i.test(e) &&
    !/gamepix|doubleclick|googlesyndication|pubmatic|improvedigital|headerlift|frame-ancestors|imasdk/i
      .test(e));
  const passed = rows.filter((r) => r.ok).length;
  console.log('SWEEP ' + passed + '/12 PASS errors=' + realErrors.length);
  fs.writeFileSync(path.join(OUT, 'sweep_results.json'), JSON.stringify({
    passed, total: 12, rows, errors: realErrors,
  }, null, 2));
  await browser.close();
  server.close();
  process.exit(passed === 12 && realErrors.length === 0 ? 0 : 1);
})().catch((e) => {
  console.error('SWEEP CRASH', e);
  process.exit(2);
});
