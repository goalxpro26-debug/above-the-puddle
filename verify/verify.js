// Above the Puddle (Game 39) - headless verification with Playwright.
// Usage (from project root): node verify/verify.js
// Auto-serves dist/html5 on http://localhost:8939 via redirect.html.
// State in document.title: ATP|screen=|level=|sel=|assign=|cut=|sewn=|
// fabric=|alt=|time=|mission=|mok=|score=|stars=|reason=|unlocked=|
// endless=|wave=|fails=|paused=|muted=|auto=|dbg=
// GUI point (x,y) in 1136x640 (y up) clicked at page (x, 640-y).
const { chromium } = require('/home/hatch/workspace/tools/pw-shot/node_modules/playwright-core');
const fs = require('fs');
const path = require('path');
const http = require('http');
const zlib = require('zlib');

const OUT = __dirname;
const PROJ = path.join(OUT, '..');
const W = 1136, H = 640;
const PORT = 8939;

const XY = {
  titlePlay: [400, 268], titleLevels: [255, 178],
  titleEndless: [545, 178], titleHowto: [400, 106],
  titleMute: [1030, 600], howtoClose: [568, 78],
  levelsBack: [568, 70],
  hudMute: [918, 616], hudPause: [982, 616], hudMenu: [1062, 616],
  send: [962, 46], undo: [640, 46], reset: [762, 46],
  cut1: [862, 118], cut2: [940, 118], cut3: [1018, 118], sew: [1092, 118],
  pauseResume: [568, 400], pauseMenu: [568, 140],
  winNext: [568, 198], winReplay: [568, 116], winMenu: [568, 38],
  winMenuFinal: [568, 116],
  losePrimary: [568, 276], loseMenu: [568, 190],
  runoverNewRun: [568, 264], runoverMenu: [568, 178],
};
const levelXY = (n) => [218 + ((n - 1) % 4) * 240,
                        460 - Math.floor((n - 1) / 4) * 150];
const cardXY = (gi) => [[905, 1045][(gi - 1) % 2],
                        [452, 248][Math.floor((gi - 1) / 2)]];
const personXY = (pi) => [[115, 325, 535, 745][pi - 1], 355];

const PROOF = JSON.parse(fs.readFileSync(
  path.join(PROJ, 'tools', 'levels_proof.json'), 'utf8'));
const L1 = PROOF.levels[0], L12 = PROOF.levels[11], E1 = PROOF.endless[0];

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
async function shot(page, name, strict) {
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      return await page.screenshot({ path: path.join(OUT, name), timeout: 120000 });
    } catch (e) {
      console.log('SHOT RETRY ' + name + ': ' + e.message.split('\n')[0]);
      await sleep(3000);
    }
  }
  if (strict) throw new Error('screenshot failed: ' + name);
  console.log('SHOT FAILED (non-fatal): ' + name);
  return null;
}

const results = [];
function check(name, ok, detail) {
  results.push({ name, ok: !!ok, detail: detail || '' });
  console.log((ok ? 'PASS' : 'FAIL') + '  ' + name +
    (detail ? '  [' + detail + ']' : ''));
}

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
async function waitState(page, pred, timeoutMs, quiet) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    const s = await state(page);
    if (pred(s)) return s;
    await sleep(120);
  }
  const s = await state(page);
  if (!quiet) console.log('WAIT TIMEOUT last state: ' + s._title);
  return s;
}
// Hold the mouse down until the predicate holds (or timeout):
// Defold polls input per frame and headless fps can drop below 1
// under VM load, so a fixed hold can fall between frames.
async function clickHold(page, xy, pred, timeoutMs) {
  await page.mouse.move(xy[0], H - xy[1]);
  await page.mouse.down();
  const t0 = Date.now();
  let s = await state(page);
  while (Date.now() - t0 < (timeoutMs || 10000)) {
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
    const s = await clickHold(page, xy, pred, timeoutMs || 12000);
    if (pred(s)) return s;
  }
  return await state(page);
}
async function clickOnce(page, xy, pred, timeoutMs, guard) {
  let s = await clickHold(page, xy, pred, timeoutMs || 12000);
  if (!pred(s) && guard && guard(s)) {
    s = await clickHold(page, xy, pred, timeoutMs || 12000);
  }
  return s;
}
async function tapKey(page, key) {
  await page.keyboard.down(key);
  await sleep(350);
  await page.keyboard.up(key);
  await sleep(300);
}
async function refocus(page, click) {
  await page.evaluate(() => {
    const c = document.getElementById('canvas') ||
      document.querySelector('canvas');
    if (c) { c.setAttribute('tabindex', '0'); c.focus(); }
  }).catch(() => {});
  if (click === false) return;
  // Held click on a pick-free HUD area to restore input focus.
  await page.mouse.move(700, H - 616);
  await page.mouse.down();
  await sleep(600);
  await page.mouse.up();
  await sleep(300);
}
async function tapKeyExpect(page, key, pred, timeoutMs) {
  await refocus(page);
  await sleep(300);
  for (let attempt = 0; attempt < 10; attempt++) {
    await tapKey(page, key);
    const s = await waitState(page, pred, timeoutMs || 10000, true);
    if (pred(s)) return s;
  }
  return await state(page);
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
    const s = await waitState(page,
      (x) => x.auto === (on ? '1' : '0'), 8000, true);
    if (s.auto === (on ? '1' : '0')) return s;
  }
  return await state(page);
}
const num = (s, k) => parseInt(s[k] || '0');

function pngDistinctColors(buf) {
  if (!buf || buf.slice(0, 8).toString('hex') !== '89504e470d0a1a0a') return -1;
  let off = 8, width = 0, height = 0, bitDepth = 0, colorType = 6;
  const idat = [];
  while (off < buf.length) {
    const len = buf.readUInt32BE(off);
    const type = buf.slice(off + 4, off + 8).toString('ascii');
    const data = buf.slice(off + 8, off + 8 + len);
    if (type === 'IHDR') {
      width = data.readUInt32BE(0); height = data.readUInt32BE(4);
      bitDepth = data[8]; colorType = data[9];
    } else if (type === 'IDAT') idat.push(data);
    else if (type === 'IEND') break;
    off += 12 + len;
  }
  if (bitDepth !== 8 || (colorType !== 2 && colorType !== 6)) return -1;
  const bpp = colorType === 6 ? 4 : 3;
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = width * bpp;
  const colors = new Set();
  const prev = Buffer.alloc(stride);
  for (let y = 0; y < height; y++) {
    const rowStart = y * (stride + 1);
    const filter = raw[rowStart];
    const row = Buffer.alloc(stride);
    for (let i = 0; i < stride; i++) {
      const v = raw[rowStart + 1 + i];
      const a = i >= bpp ? row[i - bpp] : 0;
      const b = prev[i];
      const c = i >= bpp ? prev[i - bpp] : 0;
      let pred = 0;
      if (filter === 1) pred = a;
      else if (filter === 2) pred = b;
      else if (filter === 3) pred = (a + b) >> 1;
      else if (filter === 4) {
        const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b),
          pc = Math.abs(p - c);
        pred = (pa <= pb && pa <= pc) ? a : (pb <= pc ? b : c);
      }
      row[i] = (v + pred) & 0xff;
    }
    row.copy(prev);
    if (y % 4 !== 0) continue;
    for (let x = 0; x < width; x += 4) {
      const i = x * bpp;
      colors.add((row[i] >> 4) + ',' + (row[i + 1] >> 4) + ',' + (row[i + 2] >> 4));
    }
  }
  return colors.size;
}

(async () => {
  let server = null;
  let url = process.argv[2];
  if (!url) {
    const bundle = findBundleDir();
    if (!bundle) {
      console.error('No bundle under dist/html5 (build first)');
      process.exit(2);
    }
    server = await serveBundle(bundle);
    fs.writeFileSync(path.join(OUT, 'redirect.html'),
      '<!doctype html>\n<html><body><div>redirecting to the game...</div>\n' +
      '<script>location.href = \'http://localhost:' + PORT +
      '/index.html\';</script>\n</body></html>\n');
    url = 'file://' + path.join(OUT, 'redirect.html');
    console.log('serving', bundle, 'on http://localhost:' + PORT);
  }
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
  const logs = [];
  page.on('pageerror', (e) => {
    if (e.message.includes('browsingTopics')) { logs.push('IGNORED: ' + e.message); return; }
    errors.push('PAGEERROR: ' + e.message);
  });
  page.on('console', (m) => {
    const t = m.text();
    logs.push(m.type() + ': ' + t.slice(0, 300));
    if (t.includes('HeaderLift service response error')) return;
    if (t.includes('Cross-Origin-Opener-Policy header has been ignored')) return;
    if (t.includes('browsingTopics')) return;
    if (t.includes('Failed to load resource')) return;
    if (t.includes('PubMatic')) return;
    if (m.type() === 'error') errors.push('CONSOLE: ' + t.slice(0, 300));
  });
  page.on('requestfailed', (r) => {
    const u = r.url();
    let host = '';
    try { host = new URL(u).hostname; } catch (e) { host = u; }
    if (host !== 'localhost' && host !== '127.0.0.1') {
      logs.push('IGNORED-REQFAIL(ad): ' + u.slice(0, 160));
      return;
    }
    if (/favicon\.ico/.test(u)) { logs.push('IGNORED-REQFAIL(favicon)'); return; }
    errors.push('REQFAIL: ' + u.slice(0, 160) + ' ' +
      ((r.failure() || {}).errorText || ''));
  });

  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await sleep(9000);
  const titleShot = await shot(page, '01-title.png', true);
  let s = await waitState(page, (x) => x.screen === 'title', 30000, true);
  check('page loads, title state reported', s.screen === 'title', s._title);
  const distinct = pngDistinctColors(titleShot);
  check('canvas non-blank (title distinct colors)', distinct > 50,
    'distinct=' + distinct);
  check('proof parsed (12 levels + endless, L1/L12 optima)',
    PROOF.levels.length === 12 && PROOF.endless.length === 10 &&
    L1.optimal.score === 700 && L12.optimal.score === 675,
    'L1=' + L1.optimal.score + ' L12=' + L12.optimal.score);

  let sdk = null;
  const sdkT0 = Date.now();
  while (Date.now() - sdkT0 < 30000) {
    sdk = await page.evaluate(() => ({
      gdsdk: typeof window.gdsdk,
      gameId: window.GD_OPTIONS ? window.GD_OPTIONS.gameId : null,
      gdDefoldOnEvent: window.GD_DEFOLD ? typeof window.GD_DEFOLD.onEvent : null,
    }));
    if (sdk.gdsdk === 'object') break;
    await sleep(1000);
  }
  check('GD SDK present (window.gdsdk object)', sdk.gdsdk === 'object',
    JSON.stringify(sdk));
  check('GD_OPTIONS gameId is PLACEHOLDER', sdk.gameId === 'PLACEHOLDER',
    'gameId=' + sdk.gameId);
  check('GD_DEFOLD.onEvent present', sdk.gdDefoldOnEvent === 'function',
    JSON.stringify(sdk));
  let sdkReady = logs.some((l) => /SDK_READY/i.test(l));
  if (!sdkReady) {
    await sleep(5000);
    sdkReady = logs.some((l) => /SDK_READY/i.test(l));
  }
  check('SDK_READY in console logs', sdkReady,
    'logs=' + logs.filter((l) => /SDK|GD_/i.test(l)).slice(0, 3).join(' | '));

  s = await clickExpect(page, XY.titleHowto,
    (x) => x.screen === 'howto', 15000);
  await sleep(800);
  await shot(page, '02-howto.png');
  check('HOW TO opens overlay', s.screen === 'howto', s._title);
  s = await clickExpect(page, XY.howtoClose, (x) => x.screen === 'title');
  check('GOT IT closes howto', s.screen === 'title', s._title);

  // JS mirror of the manual-play state.
  const mir = { assign: [0, 0, 0, 0], cut: [0, 0, 0, 0], sewn: [0, 0, 0, 0],
    undo: [] };
  const snap = () => mir.undo.push(JSON.stringify(
    [mir.assign, mir.cut, mir.sewn]));
  const fabric = () => L1.def.fabric +
    mir.cut.reduce((a, b) => a + b, 0) - mir.sewn.reduce((a, b) => a + b, 0);
  const alt = () => mir.cut.filter((c) => c > 0).length +
    mir.sewn.reduce((a, b) => a + b, 0);
  const mirrorOk = (x) => x.assign === mir.assign.join(',') &&
    x.cut === mir.cut.join(',') && x.sewn === mir.sewn.join(',') &&
    num(x, 'fabric') === fabric() && num(x, 'alt') === alt();
  const mirrorStr = () => 'assign=' + mir.assign + ' cut=' + mir.cut +
    ' sewn=' + mir.sewn + ' fabric=' + fabric() + ' alt=' + alt();

  s = await clickExpect(page, XY.titlePlay,
    (x) => x.screen === 'play' && num(x, 'level') === 1 && x.endless === '0',
    30000);
  check('PLAY starts L1 (bare rack, fabric and bus match generator)',
    s.screen === 'play' && mirrorOk(s) &&
    num(s, 'time') > L1.def.time - 30, s._title);
  await sleep(3200);
  await shot(page, '03-play.png');

  s = await clickOnce(page, XY.send,
    (x) => x.dbg === 'refuse_unassigned', 15000);
  check('PHOTO with nobody dressed refuses',
    s.dbg === 'refuse_unassigned' && s.screen === 'play', s._title);
  s = await clickOnce(page, XY.cut1,
    (x) => x.dbg === 'refuse_noselect', 15000);
  check('CUT with no selection refuses', s.dbg === 'refuse_noselect',
    s._title);

  s = await clickOnce(page, cardXY(1), (x) => x.sel === '1', 15000);
  check('rack card tap selects garment 1', s.sel === '1', s._title);
  snap(); mir.assign[0] = 1;
  s = await clickOnce(page, personXY(1), (x) => mirrorOk(x), 15000);
  check('person tap dresses them (mirror)', mirrorOk(s),
    mirrorStr() + ' | ' + s._title);
  await shot(page, '04-dressed.png');
  await shot(page, '11-thumb-source.png');
  s = await clickOnce(page, cardXY(2), (x) => x.sel === '2', 15000);
  snap(); mir.assign[0] = 0; mir.assign[1] = 1;
  s = await clickOnce(page, personXY(1), (x) => mirrorOk(x), 15000);
  check('second garment swaps the wearer (mirror)', mirrorOk(s),
    mirrorStr() + ' | ' + s._title);
  snap(); mir.assign[1] = 0;
  s = await clickOnce(page, personXY(1), (x) => mirrorOk(x), 15000);
  check('tap wearer again takes garment back (mirror)', mirrorOk(s),
    mirrorStr() + ' | ' + s._title);

  // Cut garment 3 (len 10) by 2: fabric +2. Second cut refuses.
  s = await clickOnce(page, cardXY(3), (x) => x.sel === '3', 15000);
  snap(); mir.cut[2] = 2;
  s = await clickOnce(page, XY.cut2, (x) => mirrorOk(x), 15000);
  check('CUT -2 saves offcut as fabric (mirror)', mirrorOk(s),
    mirrorStr() + ' | ' + s._title);
  s = await clickOnce(page, XY.cut1,
    (x) => x.dbg === 'refuse_cutonce', 15000);
  check('second cut on same garment refuses (one cut only)',
    s.dbg === 'refuse_cutonce' && mirrorOk(s), s._title);
  snap(); mir.sewn[2] = 1;
  s = await clickOnce(page, XY.sew, (x) => mirrorOk(x), 15000);
  check('SEW +1 spends fabric, hem grows (mirror)', mirrorOk(s),
    mirrorStr() + ' | ' + s._title);
  const beforeUndo = JSON.parse(mir.undo.pop());
  [mir.assign, mir.cut, mir.sewn] = beforeUndo;
  s = await clickOnce(page, XY.undo, (x) => mirrorOk(x), 15000);
  check('UNDO reverts the sew (mirror)', mirrorOk(s),
    mirrorStr() + ' | ' + s._title);
  snap(); mir.assign = [0, 0, 0, 0]; mir.cut = [0, 0, 0, 0];
  mir.sewn = [0, 0, 0, 0];
  s = await clickOnce(page, XY.reset, (x) => mirrorOk(x), 15000);
  check('RESET clears garments and alterations (mirror)', mirrorOk(s),
    mirrorStr() + ' | ' + s._title);
  const beforeReset = JSON.parse(mir.undo.pop());
  [mir.assign, mir.cut, mir.sewn] = beforeReset;
  s = await tapKeyExpect(page, 'z', (x) => mirrorOk(x));
  check('Z undo restores pre-reset state (mirror)', mirrorOk(s),
    mirrorStr() + ' | ' + s._title);
  snap(); mir.assign = [0, 0, 0, 0]; mir.cut = [0, 0, 0, 0];
  mir.sewn = [0, 0, 0, 0];
  s = await clickOnce(page, XY.reset, (x) => mirrorOk(x), 15000);
  check('RESET again for a clean bot run (mirror)', mirrorOk(s), s._title);

  s = await tapKeyExpect(page, 'p', (x) => x.paused === '1');
  check('P pauses', s.paused === '1', s._title);
  await shot(page, '05-pause.png');
  s = await clickExpect(page, XY.pauseResume, (x) => x.paused === '0');
  check('RESUME unpauses', s.paused === '0' && s.screen === 'play', s._title);
  s = await tapKeyExpect(page, 'm', (x) => x.muted === '1');
  check('M mutes', s.muted === '1', s._title);
  s = await tapKeyExpect(page, 'm', (x) => x.muted === '0');
  check('M unmutes', s.muted === '0', s._title);
  s = await clickOnce(page, XY.hudPause, (x) => x.paused === '1', 15000);
  check('HUD pause button pauses', s.paused === '1', s._title);
  s = await clickExpect(page, XY.pauseResume, (x) => x.paused === '0');
  check('RESUME after HUD pause', s.paused === '0', s._title);
  s = await clickOnce(page, XY.hudMute, (x) => x.muted === '1', 15000);
  check('HUD mute button mutes', s.muted === '1', s._title);
  s = await clickOnce(page, XY.hudMute, (x) => x.muted === '0', 15000);
  check('HUD mute button unmutes', s.muted === '0', s._title);

  s = await setBot(page, true);
  check('A toggles autoplay on', s.auto === '1', s._title);
  s = await waitState(page, (x) => x.screen === 'win', 90000);
  check('autoplay wins L1 exact score, 3 stars, mission met',
    s.screen === 'win' && num(s, 'score') === L1.optimal.score &&
    num(s, 'stars') === 3 && s.mok === '1' &&
    num(s, 'alt') === L1.optimal.alt &&
    num(s, 'fabric') === L1.optimal.fabric_left, s._title);
  await sleep(900);
  await shot(page, '06-win.png');

  s = await clickExpect(page, XY.winNext,
    (x) => x.screen === 'play' && num(x, 'level') === 2, 20000);
  check('NEXT LEVEL starts L2, save unlocked it',
    s.screen === 'play' && num(s, 'level') === 2 &&
    num(s, 'unlocked') >= 2, s._title);
  s = await clickExpect(page, XY.hudMenu, (x) => x.screen === 'title', 15000);
  check('MENU returns to title', s.screen === 'title' &&
    num(s, 'unlocked') >= 2, s._title);

  s = await clickExpect(page, XY.titleLevels, (x) => x.screen === 'levels',
    15000);
  await sleep(600);
  await shot(page, '07-levels.png');
  check('LEVELS opens level select', s.screen === 'levels', s._title);
  s = await clickOnce(page, levelXY(12),
    (x) => x.dbg === 'refuse_locked:12', 15000);
  check('locked level tap refuses and stays',
    s.screen === 'levels' && s.dbg === 'refuse_locked:12', s._title);
  s = await clickExpect(page, levelXY(1),
    (x) => x.screen === 'play' && num(x, 'level') === 1, 20000);
  check('level select starts L1', s.screen === 'play' &&
    num(s, 'level') === 1, s._title);

  // Lose on the bus timer, TRY AGAIN keeps alterations, timer resets.
  s = await tapKeyExpect(page, 'f', (x) => x.screen === 'lose', 30000);
  check('bus timer expiry loses', s.screen === 'lose' &&
    s.reason === 'bus', s._title);
  await sleep(800);
  await shot(page, '08-lose.png');
  s = await clickExpect(page, XY.losePrimary,
    (x) => x.screen === 'play' && num(x, 'time') > L1.def.time - 30, 15000);
  check('TRY AGAIN returns to play with fresh timer',
    s.screen === 'play' && num(s, 'time') > L1.def.time - 30, s._title);
  s = await clickExpect(page, XY.hudMenu, (x) => x.screen === 'title', 15000);
  check('MENU from L1 to title', s.screen === 'title', s._title);

  s = await tapKeyExpect(page, 'u', (x) => num(x, 'unlocked') === 12);
  check('U unlocks all levels', num(s, 'unlocked') === 12, s._title);
  s = await clickExpect(page, XY.titleLevels, (x) => x.screen === 'levels',
    15000);
  s = await clickExpect(page, levelXY(12),
    (x) => x.screen === 'play' && num(x, 'level') === 12, 20000);
  check('level select starts L12 after U', s.screen === 'play' &&
    num(s, 'level') === 12, s._title);
  await sleep(3200);
  await shot(page, '09-l12.png');
  s = await setBot(page, true);
  s = await waitState(page, (x) => x.screen === 'win', 120000);
  check('autoplay wins L12 exact score, 3 stars, mission met',
    s.screen === 'win' && num(s, 'score') === L12.optimal.score &&
    num(s, 'stars') === 3 && s.mok === '1' &&
    num(s, 'alt') === L12.optimal.alt, s._title);
  s = await clickExpect(page, XY.winMenuFinal,
    (x) => x.screen === 'title', 15000);
  check('win MENU returns to title', s.screen === 'title', s._title);

  s = await clickExpect(page, XY.titleEndless,
    (x) => x.screen === 'play' && x.endless === '1' && num(x, 'wave') === 1,
    20000);
  check('ENDLESS starts wave 1', s.screen === 'play' && s.endless === '1' &&
    num(s, 'wave') === 1 && num(s, 'fails') === 0, s._title);
  await sleep(3200);
  await shot(page, '10-endless.png');
  s = await tapKeyExpect(page, 'p', (x) => x.paused === '1');
  check('P pauses in endless', s.paused === '1', s._title);
  s = await clickExpect(page, XY.pauseResume, (x) => x.paused === '0');
  check('RESUME in endless', s.paused === '0', s._title);
  s = await tapKeyExpect(page, 'm', (x) => x.muted === '1');
  check('M mutes in endless', s.muted === '1', s._title);
  s = await tapKeyExpect(page, 'm', (x) => x.muted === '0');
  check('M unmutes in endless', s.muted === '0', s._title);
  s = await setBot(page, true);
  s = await waitState(page, (x) => x.screen === 'win', 90000);
  check('autoplay wins endless wave 1 exact score, mission met',
    s.screen === 'win' && num(s, 'score') === E1.optimal.score &&
    s.mok === '1', s._title);
  s = await clickExpect(page, XY.winNext,
    (x) => x.screen === 'play' && num(x, 'wave') === 2, 20000);
  check('NEXT WAVE starts wave 2', s.screen === 'play' &&
    num(s, 'wave') === 2, s._title);

  for (let f = 1; f <= 3; f++) {
    s = await tapKeyExpect(page, 'f', (x) => x.screen === 'lose', 30000);
    check('endless fail ' + f + ' of 3 loses the wave',
      s.screen === 'lose' && num(s, 'fails') === f, s._title);
    if (f < 3) {
      s = await clickExpect(page, XY.losePrimary,
        (x) => x.screen === 'play' && num(x, 'wave') === 2 + f, 20000);
      check('NEXT WAVE after fail ' + f, s.screen === 'play' &&
        num(s, 'wave') === 2 + f, s._title);
    }
  }
  await sleep(800);
  await shot(page, '12-runover.png');
  s = await clickExpect(page, XY.runoverNewRun,
    (x) => x.screen === 'play' && x.endless === '1' &&
      num(x, 'wave') === 1 && num(x, 'fails') === 0, 20000);
  check('NEW RUN restarts endless at wave 1', s.screen === 'play' &&
    num(s, 'wave') === 1 && num(s, 'fails') === 0, s._title);
  s = await clickExpect(page, XY.hudMenu, (x) => x.screen === 'title', 15000);
  check('MENU from endless to title', s.screen === 'title', s._title);
  s = await tapKeyExpect(page, 'Enter', (x) => x.screen === 'play', 20000);
  check('Enter on title starts play', s.screen === 'play', s._title);

  check('no page/console errors beyond favicon and GD ad noise',
    errors.length === 0, errors.slice(0, 4).join(' | ') || 'clean');

  const passed = results.filter((r) => r.ok).length;
  console.log('VERIFY ' + passed + '/' + results.length + ' PASS');
  fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify({
    passed, total: results.length, results, errors,
    logs: logs.slice(-40),
  }, null, 2));
  await browser.close();
  if (server) server.close();
  process.exit(passed === results.length ? 0 : 1);
})().catch((e) => {
  console.error('VERIFY CRASH', e);
  process.exit(2);
});
