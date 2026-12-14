import fs from 'node:fs';

const [url = 'http://localhost:5173/', out = 'shot.png', widthArg = '392', heightArg = '900', scrollArg = '0'] = process.argv.slice(2);
const scrollY = Number(scrollArg);
const width = Number(widthArg);
const height = Number(heightArg);

const base = 'http://localhost:9333';
const targets = await (await fetch(`${base}/json/list`)).json();
const page = targets.find((t) => t.type === 'page');
if (!page) throw new Error('No page target');

const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0;
const pending = new Map();
const events = [];
ws.addEventListener('message', (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message));
    else resolve(msg.result);
    return;
  }
  events.push(msg);
});
await new Promise((resolve, reject) => {
  ws.addEventListener('open', resolve, { once: true });
  ws.addEventListener('error', reject, { once: true });
});
const send = (method, params = {}) =>
  new Promise((resolve, reject) => {
    const msgId = ++id;
    pending.set(msgId, { resolve, reject });
    ws.send(JSON.stringify({ id: msgId, method, params }));
  });

await send('Page.enable');
await send('Runtime.enable');
await send('Log.enable');
await send('Emulation.setDeviceMetricsOverride', {
  width,
  height,
  deviceScaleFactor: 2,
  mobile: width < 700,
  screenWidth: width,
  screenHeight: height,
});

await send('Page.navigate', { url });
await new Promise((r) => setTimeout(r, 4000));
if (scrollY) {
  await send('Runtime.evaluate', { expression: `window.scrollTo(0, ${scrollY})` });
  await new Promise((r) => setTimeout(r, 1200));
}

const info = await send('Runtime.evaluate', {
  expression: `JSON.stringify({
    path: location.pathname + location.search,
    innerWidth: window.innerWidth,
    scrollY: window.scrollY,
    scrollWidth: document.documentElement.scrollWidth,
    text: document.body.innerText.slice(0, 220),
    main: (() => {
      const el = document.querySelector('main .mp-page-enter');
      if (!el) return null;
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return { opacity: cs.opacity, animation: cs.animationName, filter: cs.filter, height: Math.round(r.height), children: el.children.length };
    })(),
    rootChildren: document.getElementById('root')?.children.length,
  })`,
  returnByValue: true,
});
console.log('INFO', info.result.value);

const errors = events
  .filter((e) => e.method === 'Runtime.exceptionThrown' || (e.method === 'Log.entryAdded' && e.params.entry.level === 'error') || (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error'))
  .map((e) => e.params?.entry?.text || e.params?.exceptionDetails?.text || JSON.stringify(e.params?.args?.map((a) => a.value)).slice(0, 300))
  .slice(0, 10);
console.log('ERRORS', JSON.stringify(errors));

const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
fs.writeFileSync(
  `C:\\Users\\Acer\\Documents\\Software\\2026\\mp_projects\\mp_example_two\\frontend\\.screens\\${out}`,
  Buffer.from(shot.data, 'base64'),
);
ws.close();
