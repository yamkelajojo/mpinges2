import fs from 'node:fs';

// Mobile overflow + error audit for the checkout page with the PEP PAXI
// store picker and the MapLibre 3D route map open.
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
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const msgId = ++id;
  pending.set(msgId, { resolve, reject });
  ws.send(JSON.stringify({ id: msgId, method, params }));
});
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const evaluate = async (expression) => {
  const out = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (out.exceptionDetails) throw new Error(out.exceptionDetails.text);
  return out.result.value;
};
const navigate = async (url) => {
  await send('Page.navigate', { url });
  await wait(4200);
};
const shot = async (name) => {
  const img = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  fs.writeFileSync(`C:\\Users\\Acer\\Documents\\Software\\2026\\mp_projects\\mp_example_two\\frontend\\.screens\\${name}`, Buffer.from(img.data, 'base64'));
};
const clickText = (selector, text) => evaluate(`(() => {
  const el = [...document.querySelectorAll(${JSON.stringify(selector)})].find((n) => (n.textContent || '').includes(${JSON.stringify(text)}));
  if (!el) return false;
  el.click();
  return true;
})()`);

await send('Page.enable');
await send('Runtime.enable');
await send('Network.enable');
await send('Network.setCacheDisabled', { cacheDisabled: true });
await send('Emulation.setDeviceMetricsOverride', { width: 392, height: 900, deviceScaleFactor: 2, mobile: true, screenWidth: 392, screenHeight: 900 });

// Fresh cart + guest checkout
await send('Network.clearBrowserCookies');
await send('Storage.clearDataForOrigin', { origin: 'http://localhost:5173', storageTypes: 'local_storage' });
await navigate('http://localhost:5173/product/naledi-bias-cut-silk-midi');
const added = await clickText('button', 'Add to Bag');
console.log('ADDED', added);
await wait(2200);

await navigate('http://localhost:5173/checkout');
console.log('PATH', await evaluate('location.pathname'));

// Switch delivery to PEP PAXI and wait for stores + map
const toggled = await clickText('button', 'Collect from PEP PAXI');
console.log('PEP_TOGGLE', toggled);
await wait(9000);

await evaluate(`(() => {
  const map = document.querySelector('.mp-route-map');
  if (map) map.scrollIntoView({ block: 'center' });
  return !!map;
})()`);
await wait(1500);

for (const width of [392, 360, 320]) {
  await send('Emulation.setDeviceMetricsOverride', { width, height: 900, deviceScaleFactor: 2, mobile: true, screenWidth: width, screenHeight: 900 });
  await wait(1200);
  const info = await evaluate(`JSON.stringify((() => {
    const visibleOverflow = (el) => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const o = getComputedStyle(p).overflowX;
        if (o === 'hidden' || o === 'clip' || o === 'auto' || o === 'scroll') return false;
      }
      return true;
    };
    const offenders = [...document.querySelectorAll('main *')].filter((el) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && visibleOverflow(el) && (r.right > ${width} + 1 || r.left < -1);
    }).slice(0, 10).map((el) => {
      const r = el.getBoundingClientRect();
      return { tag: el.tagName, cls: String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), text: (el.textContent || '').trim().slice(0, 40) };
    });
    const canvas = document.querySelector('.mp-route-map canvas');
    const mapEl = document.querySelector('.mp-route-map');
    const mr = mapEl ? mapEl.getBoundingClientRect() : null;
    return {
      innerWidth,
      scrollWidth: document.documentElement.scrollWidth,
      offenders,
      map: mr ? { width: Math.round(mr.width), height: Math.round(mr.height) } : null,
      canvas: canvas ? { width: canvas.width, height: canvas.height } : null,
      storeItems: document.querySelectorAll('.mp-pep-store-item').length,
      storeCards: [...document.querySelectorAll('.mp-pep-store-item')].slice(0, 3).map((el) => (el.textContent || '').trim().slice(0, 40)),
      navButton: [...document.querySelectorAll('button')].map((b) => (b.textContent || '').trim()).filter((t) => t.includes('GPS') || t.includes('Navigat')).slice(0, 3),
    };
  })())`);
  console.log(`W${width}`, info);
  await shot(`checkout-pep-${width}.png`);
}

const errors = events
  .filter((e) => e.method === 'Runtime.exceptionThrown' || (e.method === 'Log.entryAdded' && e.params.entry.level === 'error') || (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error'))
  .map((e) => {
    if (e.params?.exceptionDetails) {
      const d = e.params.exceptionDetails;
      return `exception: ${d.exception?.description || d.text}`;
    }
    if (e.params?.entry) return `log: ${e.params.entry.text}`;
    return `console: ${(e.params?.args || []).map((a) => a.description || a.value || (a.preview ? JSON.stringify(a.preview) : a.type)).join(' ')}`;
  })
  .slice(0, 12);
console.log('ERRORS', JSON.stringify(errors, null, 1));

ws.close();
