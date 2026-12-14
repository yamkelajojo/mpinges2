import fs from 'node:fs';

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
  width: 392,
  height: 900,
  deviceScaleFactor: 2,
  mobile: true,
  screenWidth: 392,
  screenHeight: 900,
});

const loaded = new Promise((resolve) => {
  const check = setInterval(() => {
    if (events.some((e) => e.method === 'Page.loadEventFired')) {
      clearInterval(check);
      resolve();
    }
  }, 100);
  setTimeout(() => {
    clearInterval(check);
    resolve();
  }, 15000);
});

await send('Page.navigate', { url: 'http://localhost:5173/' });
await loaded;
await new Promise((r) => setTimeout(r, 3500));

const metrics = await send('Runtime.evaluate', {
  expression: `JSON.stringify({
    innerWidth: window.innerWidth,
    innerHeight: window.innerHeight,
    scrollWidth: document.documentElement.scrollWidth,
    bodyScrollWidth: document.body.scrollWidth,
    dpr: window.devicePixelRatio,
    overflowing: [...document.querySelectorAll('body *')]
      .filter((el) => {
        const r = el.getBoundingClientRect();
        return r.right > window.innerWidth + 1 && r.width > 0;
      })
      .slice(0, 12)
      .map((el) => ({
        tag: el.tagName,
        cls: String(el.className).slice(0, 80),
        right: Math.round(el.getBoundingClientRect().right),
        width: Math.round(el.getBoundingClientRect().width),
      })),
  })`,
  returnByValue: true,
});
console.log('METRICS', metrics.result.value);

const errors = events
  .filter((e) => e.method === 'Runtime.exceptionThrown' || (e.method === 'Log.entryAdded' && e.params.entry.level === 'error'))
  .map((e) => e.params?.entry?.text || e.params?.exceptionDetails?.text)
  .slice(0, 10);
console.log('ERRORS', JSON.stringify(errors));

const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
fs.writeFileSync(
  'C:\\Users\\Acer\\Documents\\Software\\2026\\mp_projects\\mp_example_two\\frontend\\.screens\\home-mobile-cdp.png',
  Buffer.from(shot.data, 'base64'),
);

ws.close();
