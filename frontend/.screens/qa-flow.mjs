import fs from 'node:fs';

const scenario = process.argv[2] || 'shop';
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
await send('Emulation.setDeviceMetricsOverride', { width: 392, height: 900, deviceScaleFactor: 2, mobile: true, screenWidth: 392, screenHeight: 900 });

if (scenario === 'shop') {
  await send('Storage.clearDataForOrigin', { origin: 'http://localhost:5173', storageTypes: 'local_storage' });
  await navigate('http://localhost:5173/shop');
  await clickText('button', 'Show Filters');
  await wait(900);
  const info = await evaluate(`JSON.stringify((() => {
    const panel = document.querySelector('.mp-shop-layout aside, .mp-shop-layout > *:first-child');
    const grid = document.querySelector('.mp-product-grid');
    const r = (el) => el ? { left: Math.round(el.getBoundingClientRect().left), right: Math.round(el.getBoundingClientRect().right), top: Math.round(el.getBoundingClientRect().top), bottom: Math.round(el.getBoundingClientRect().bottom), width: Math.round(el.getBoundingClientRect().width) } : null;
    return { path: location.pathname, innerWidth: innerWidth, scrollWidth: document.documentElement.scrollWidth, panel: r(panel), grid: r(grid), text: document.body.innerText.slice(0, 300) };
  })())`);
  console.log('SHOP', info);
  await shot('shop-filters-open-mobile.png');
}

if (scenario === 'filter') {
  await navigate('http://localhost:5173/shop');
  const opened = await clickText('button', 'Filters');
  await wait(900);
  const picked = await evaluate(`(() => {
    const b = [...document.querySelectorAll('aside button')].find((n) => (n.textContent || '').includes('women'));
    if (!b) return { clicked: false, aside: !!document.querySelector('aside'), buttons: [...document.querySelectorAll('aside button')].map((n) => (n.textContent || '').trim()) };
    b.click();
    return { clicked: true, text: b.textContent.trim() };
  })()`);
  console.log('OPENED', opened, 'PICKED', JSON.stringify(picked));
  await wait(1200);
  const info = await evaluate(`JSON.stringify({ path: location.pathname + location.search, count: document.querySelectorAll('.mp-pcard').length, text: document.body.innerText.slice(0, 200) })`);
  const errors = events
    .filter((e) => e.method === 'Runtime.exceptionThrown' || (e.method === 'Log.entryAdded' && e.params.entry.level === 'error') || (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error'))
    .map((e) => e.params?.entry?.text || e.params?.exceptionDetails?.text || JSON.stringify(e.params?.args?.map((a) => a.value)).slice(0, 240))
    .slice(0, 10);
  console.log('FILTER', picked, info);
  console.log('ERRORS', JSON.stringify(errors));
  await shot('shop-filter-women-mobile.png');
}

if (scenario === 'menu') {
  await navigate('http://localhost:5173/');
  await evaluate(`document.querySelector('button[aria-label="Open menu"]')?.click()`);
  await wait(800);
  const info = await evaluate(`JSON.stringify((() => {
    const drawer = document.querySelector('.mp-drawer');
    const r = drawer ? drawer.getBoundingClientRect() : null;
    return { innerWidth, scrollWidth: document.documentElement.scrollWidth, drawer: !!drawer, rect: r ? { left: Math.round(r.left), top: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height) } : null, text: drawer ? drawer.innerText.slice(0, 300) : null };
  })())`);
  console.log('MENU', info);
  await shot('mobile-menu.png');
}

if (scenario === 'checkout') {
  await send('Network.clearBrowserCookies');
  await send('Storage.clearDataForOrigin', { origin: 'http://localhost:5173', storageTypes: 'local_storage' });
  await navigate('http://localhost:5173/product/naledi-bias-cut-silk-midi');
  const added = await clickText('button', 'Add to Bag');
  console.log('ADDED', added);
  await wait(2200);
  await shot('cart-drawer-mobile.png');
  await navigate('http://localhost:5173/login?next=/checkout');
  const loggedIn = await clickText('button', 'Orders, tracking');
  console.log('LOGIN_CLICK', loggedIn);
  await wait(5000);
  console.log('PATH', await evaluate('location.pathname + location.search'));
  await send('Emulation.setDeviceMetricsOverride', { width: 392, height: 900, deviceScaleFactor: 2, mobile: true, screenWidth: 392, screenHeight: 900 });
  await wait(600);
  const before = await evaluate(`JSON.stringify((() => {
    const visibleOverflow = (el) => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const o = getComputedStyle(p).overflowX;
        if (o === 'hidden' || o === 'clip' || o === 'auto' || o === 'scroll') return false;
      }
      return true;
    };
    const offenders = [...document.querySelectorAll('main *')].filter((el) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && visibleOverflow(el) && (r.right > innerWidth + 1 || r.left < -1 || r.width > innerWidth + 1);
    }).slice(0, 15).map((el) => { const r = el.getBoundingClientRect(); return { tag: el.tagName, cls: String(el.className).slice(0, 70), left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), text: (el.textContent||'').trim().slice(0, 50) }; });
    const wide = [...document.querySelectorAll('main *')].filter((el) => el.getBoundingClientRect().width > 380).map((el) => {
      const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
      return { tag: el.tagName, cls: String(el.className).slice(0, 80), width: Math.round(r.width), left: Math.round(r.left), right: Math.round(r.right), minW: cs.minWidth, widthCss: cs.width, display: cs.display, text: (el.textContent||'').trim().slice(0, 60) };
    }).slice(0, 30);
    return { path: location.pathname, innerWidth, scrollWidth: document.documentElement.scrollWidth, offenders, wide, buttons: [...document.querySelectorAll('button')].map(b => (b.textContent||'').trim()).filter(Boolean).slice(-8) };
  })())`);
  console.log('CHECKOUT_BEFORE', before);
  await shot('checkout-mobile.png');

  await send('Network.emulateNetworkConditions', { offline: false, latency: 5000, downloadThroughput: -1, uploadThroughput: -1 });
  const submitted = await clickText('button', 'Place Order');
  console.log('SUBMIT', submitted);
  await wait(900);
  const overlay = await evaluate(`JSON.stringify((() => {
    const el = document.querySelector('.mp-payment-overlay');
    const splash = document.querySelector('.mp-payment-splash');
    const rect = el ? el.getBoundingClientRect() : null;
    return { overlay: !!el, splash: !!splash, bodyOverflow: document.body.style.overflow, text: el ? el.innerText.slice(0, 260) : null, rect: rect ? { left: Math.round(rect.left), top: Math.round(rect.top), width: Math.round(rect.width), height: Math.round(rect.height) } : null, innerWidth, scrollWidth: document.documentElement.scrollWidth };
  })())`);
  console.log('OVERLAY', overlay);
  await shot('checkout-payment-overlay-mobile.png');
  await send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
}

ws.close();
