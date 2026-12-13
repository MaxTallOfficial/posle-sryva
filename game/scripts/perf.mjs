// Замер кадра в headless Chrome на настоящем GPU (CDP, без пакетов).
//   npx vite --port 5198 --strictPort        (дев-сервер: замеру нужны window.scene и отладочные кнопки)
//   node scripts/perf.mjs <метка> [--probe] [--fixed] [--only=pc|phone] [--out=папка] [--url=…]
// Пишет <out>/<метка>.json и снимки <метка>-<устройство>-<сцена>.png.
// Телефон — эмуляция: окно 844×390 DPR 3, касания, CPU ×4. GPU остаётся настольным, поэтому его цифры там — только для сравнения.
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const argv = process.argv.slice(2);
const opt = (k, d) => argv.find((a) => a.startsWith(`--${k}=`))?.slice(k.length + 3) ?? d;
const label = argv.find((a) => !a.startsWith('--')) ?? 'run';
const probe = argv.includes('--probe');
const fixed = argv.includes('--fixed'); // «Графика» выбрана явно: авто-понижение разрешения выключено
const evalFile = opt('eval'); // разовое выражение в странице после замера (разбор сцены)
const only = opt('only');
const out = resolve(opt('out', '.shots/perf'));
const url = opt('url', 'http://localhost:5198/?shot');
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const DEVICES = {
  pc: { width: 1920, height: 1080, deviceScaleFactor: 2, mobile: false, cpu: 1 },
  phone: { width: 844, height: 390, deviceScaleFactor: 3, mobile: true, cpu: 4 },
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
mkdirSync(out, { recursive: true });

// ---------- в странице: полдень по часам игры, счётчик вызовов и треугольников ----------
const boot = `(() => {
  const real = Date.now.bind(Date), t0 = real(), noon = Date.UTC(2026, 11, 1, 0, 30);
  Date.now = () => noon + (real() - t0);
  // index.html на телефоне прячет игру в повёрнутый фрейм (проверка в inline-скрипте head); для замера фрейм не нужен
  const mm = window.matchMedia.bind(window);
  window.matchMedia = (q) => (document.currentScript && !document.currentScript.src && q === '(pointer: coarse)' ? { matches: false } : mm(q));
  // правки файлов во время замера не должны перезагружать страницу: канал HMR Vite не открываем
  const WS = window.WebSocket;
  window.WebSocket = function (u, p) { return String(p).includes('vite') ? { addEventListener() {}, removeEventListener() {}, send() {}, close() {}, readyState: 0 } : new WS(u, p); };
  const s = (window.__gl = { draws: 0, tris: 0, gl: null });
  const P = WebGL2RenderingContext.prototype;
  for (const [name, at, inst] of [['drawElements', 1, -1], ['drawArrays', 2, -1], ['drawElementsInstanced', 1, 4], ['drawArraysInstanced', 2, 3]]) {
    const f = P[name];
    P[name] = function (...a) {
      s.gl = this; s.draws++; s.tris += (a[at] / 3) * (inst < 0 ? 1 : a[inst]);
      return f.apply(this, a);
    };
  }
})();`;

/** n кадров игрового цикла: интервал, CPU внутри scene.render, GPU (таймер-запрос), вызовы, треугольники, активные сетки.
    sync — после кадра ждём GPU чтением точки: время «CPU + GPU» без очереди */
const measure = `window.__measure = async (n, sync) => {
  const scene = window.scene, engine = scene.getEngine(), s = window.__gl, gl = s.gl;
  const ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
  const maxFPS = engine.maxFPS; engine.maxFPS = undefined;
  const orig = scene.render, rows = [], pending = [], gpu = [], px = new Uint8Array(4);
  let last = 0, warm = 30;
  await new Promise((done, fail) => {
    setTimeout(() => fail(new Error('замер не закончился: кадров ' + rows.length)), 90_000);
    scene.render = function (...a) {
      const q = ext && !sync && warm <= 0 ? gl.createQuery() : null;
      if (q) gl.beginQuery(ext.TIME_ELAPSED_EXT, q);
      s.draws = 0; s.tris = 0;
      const t = performance.now();
      orig.apply(this, a);
      const cpu = performance.now() - t;
      let total = null;
      if (sync) { gl.bindFramebuffer(gl.FRAMEBUFFER, null); engine._currentFramebuffer = null; gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); total = performance.now() - t; }
      if (q) { gl.endQuery(ext.TIME_ELAPSED_EXT); pending.push(q); }
      while (pending.length && gl.getQueryParameter(pending[0], gl.QUERY_RESULT_AVAILABLE)) {
        const x = pending.shift();
        if (!gl.getParameter(ext.GPU_DISJOINT_EXT)) gpu.push(gl.getQueryParameter(x, gl.QUERY_RESULT) / 1e6);
        gl.deleteQuery(x);
      }
      if (warm-- <= 0) rows.push({ dt: t - last, cpu, total, draws: s.draws, tris: s.tris, meshes: scene.getActiveMeshes().length });
      last = t;
      if (rows.length >= n) { scene.render = orig; done(); }
    };
  });
  engine.maxFPS = maxFPS;
  const med = (a) => a.length ? [...a].sort((x, y) => x - y)[a.length >> 1] : null;
  const r = (v, k = 100) => v === null ? null : Math.round(v * k) / k;
  const col = (k) => med(rows.map((x) => x[k]));
  return { fps: r(1000 / col('dt'), 10), cpuMs: r(col('cpu')), gpuMs: r(med(gpu)), syncMs: sync ? r(col('total')) : null,
    draws: col('draws'), trisK: r(col('tris') / 1000, 10), meshes: col('meshes'), size: engine.getRenderWidth() + 'x' + engine.getRenderHeight() };
}`;

/** что выключить, чтобы увидеть цену части кадра; каждый пункт возвращает «вернуть как было» */
const probes = {
  shadows: `const l = scene.lights.find((x) => x.name === 'sun'); l.shadowEnabled = false; return () => { l.shadowEnabled = true; };`,
  glow: `const g = scene.effectLayers[0]; g.isEnabled = false; return () => { g.isEnabled = true; };`,
  outlineIds: `const a = scene.customRenderTargets, i = a.findIndex((t) => t.name === 'outlineIds'), t = a.splice(i, 1)[0]; return () => a.push(t);`,
  outlinePost: `const c = scene.activeCamera, p = c._postProcesses.find((x) => x && x.name === 'toonOutline'); c.detachPostProcess(p); return () => c.attachPostProcess(p);`,
  tiny: `const e = scene.getEngine(), k = e.getHardwareScalingLevel(); e.setHardwareScalingLevel(k * 8); return () => e.setHardwareScalingLevel(k);`,
  halfRes: `const e = scene.getEngine(), k = e.getHardwareScalingLevel(); e.setHardwareScalingLevel(k * 2); return () => e.setHardwareScalingLevel(k);`,
};

async function run(device) {
  const d = DEVICES[device];
  const dir = mkdtempSync(join(tmpdir(), 'perf-chrome-'));
  const chrome = spawn(CHROME, ['--headless=new', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist',
    '--disable-gpu-vsync', '--disable-frame-rate-limit', '--mute-audio', '--no-first-run', '--hide-scrollbars',
    '--remote-debugging-port=0', `--user-data-dir=${dir}`, 'about:blank'], { stdio: 'ignore' });
  try {
    let port;
    for (let i = 0; i < 100 && !port; i++) {
      await sleep(100);
      try { port = readFileSync(join(dir, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { /* ещё не поднялся */ }
    }
    const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    const ws = new WebSocket(list.find((t) => t.type === 'page').webSocketDebuggerUrl);
    await new Promise((r, e) => { ws.onopen = r; ws.onerror = e; });
    let id = 0;
    const wait = new Map(), errors = [], pending = new Map();
    ws.onmessage = (m) => {
      const x = JSON.parse(m.data);
      if (x.id) { wait.get(x.id)?.(x); wait.delete(x.id); }
      else if (x.method === 'Network.requestWillBeSent') pending.set(x.params.requestId, x.params.request.url.slice(0, 120));
      else if (x.method === 'Network.loadingFinished') pending.delete(x.params.requestId);
      else if (x.method === 'Network.loadingFailed') { errors.push(pending.get(x.params.requestId) + ' ' + x.params.errorText); pending.delete(x.params.requestId); }
      else if (x.method === 'Runtime.exceptionThrown') errors.push(x.params.exceptionDetails.exception?.description ?? x.params.exceptionDetails.text);
      else if (x.method === 'Runtime.consoleAPICalled' && x.params.type === 'error') errors.push(x.params.args.map((a) => a.value ?? a.description).join(' '));
    };
    const send = (method, params = {}) => new Promise((res, rej) => {
      wait.set(++id, (x) => (x.error ? rej(new Error(method + ': ' + x.error.message)) : res(x.result)));
      ws.send(JSON.stringify({ id, method, params }));
    });
    const js = async (expression) => {
      const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
      return r.result.value;
    };
    const until = async (expr, ms = 180_000) => {
      for (const end = performance.now() + ms; performance.now() < end; await sleep(250)) if (await js(expr)) return;
      const state = await js(`JSON.stringify([location.href, document.body?.className, document.getElementById('status')?.textContent, !!window.scene, !!window.__gl?.gl, performance.getEntriesByType('resource').length, performance.getEntriesByType('resource').filter((r) => !r.responseEnd).map((r) => r.name)])`).catch((e) => e.message);
      throw new Error(`не дождались: ${expr}\n${state}\nждут: ${[...pending.values()].slice(0, 8).join(' ')}\n${errors.join('\n')}`);
    };
    await send('Runtime.enable');
    await send('Network.enable');
    await send('Page.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: d.width, height: d.height, deviceScaleFactor: d.deviceScaleFactor, mobile: d.mobile, screenOrientation: { type: 'landscapePrimary', angle: 90 } });
    if (d.mobile) await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
    await send('Page.addScriptToEvaluateOnNewDocument', { source: boot });
    if (fixed) await send('Page.addScriptToEvaluateOnNewDocument', { source: `localStorage.setItem('prefs.v1', '{"quality":"${d.mobile ? 'mid' : 'high'}"}')` });
    await send('Page.navigate', { url });
    // свежий дев-сервер пересобирает зависимости и ждёт перезагрузки (канал HMR закрыт) — перезагружаем сами
    for (let i = 0; ; i++) {
      try { await until(`document.body?.classList.contains('ready') && !!window.scene`, 60_000); break; }
      catch (e) { if (i >= 2) throw e; await send('Page.reload'); }
    }
    await js(`document.getElementById('tutorialEnd').click(); document.getElementById('rich').click(); 1`);
    await sleep(3000);
    await js(measure);
    const gpu = await js(`(() => { const g = window.__gl.gl, x = g.getExtension('WEBGL_debug_renderer_info'); return g.getParameter(x.UNMASKED_RENDERER_WEBGL); })()`);
    if (/swiftshader|llvmpipe|software/i.test(gpu)) throw new Error('headless рисует без GPU: ' + gpu);
    await send('Emulation.setCPUThrottlingRate', { rate: d.cpu });
    const result = { gpu, coarse: await js(`matchMedia('(pointer: coarse)').matches`), scenes: {} };
    const shot = async (name) => {
      const s = await send('Page.captureScreenshot', { format: 'png' });
      writeFileSync(join(out, `${label}-${device}-${name}.png`), Buffer.from(s.data, 'base64'));
    };
    for (const name of ['yard', 'sortie']) {
      if (name === 'sortie') {
        await js(`window.sortie().enter()`);
        await sleep(3000);
      }
      const row = await js(`__measure(240)`);
      row.syncMs = (await js(`__measure(90, true)`)).syncMs;
      console.error(device, name, JSON.stringify(row));
      await shot(name);
      if (probe) {
        row.without = {};
        for (const [k, body] of Object.entries(probes)) {
          await js(`(() => { const scene = window.scene; window.__undo = (() => { ${body} })(); })()`);
          const p = await js(`__measure(50, true)`);
          await js(`window.__undo(); 1`);
          row.without[k] = p;
          console.error(device, name, 'без', k, JSON.stringify(p));
        }
      }
      if (evalFile) console.error(device, name, await js(readFileSync(evalFile, 'utf8')));
      result.scenes[name] = row;
    }
    result.errors = [...new Set(errors)].slice(0, 10);
    ws.close();
    return result;
  } finally {
    chrome.kill();
    await sleep(500);
    rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  }
}

const all = {};
for (const device of Object.keys(DEVICES)) if (!only || only === device) all[device] = await run(device);
writeFileSync(join(out, `${label}.json`), JSON.stringify(all, null, 1));
for (const [dev, r] of Object.entries(all)) {
  console.log(dev, r.gpu, 'coarse=' + r.coarse, r.errors.length ? 'ошибки: ' + r.errors.join(' | ').slice(0, 600) : '');
  for (const [s, v] of Object.entries(r.scenes)) {
    const { without, ...base } = v;
    console.log(' ', s, JSON.stringify(base));
    for (const [k, p] of Object.entries(without ?? {})) console.log('    без', k, `cpu=${p.cpuMs} sync=${p.syncMs} draws=${p.draws} tris=${p.trisK}`);
  }
}
