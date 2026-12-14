const [url = 'http://localhost:5173/product/naledi-bias-cut-silk-midi'] = process.argv.slice(2);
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
await send('Page.enable');
await send('Runtime.enable');
await send('Log.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 392, height: 900, deviceScaleFactor: 2, mobile: true, screenWidth: 392, screenHeight: 900 });
await send('Page.navigate', { url });
await new Promise((r) => setTimeout(r, 5000));
const expr = `(() => {
  const all = [...document.querySelectorAll('body *')];
  const info = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {
      tag: el.tagName,
      cls: String(el.className).slice(0, 70),
      id: el.id,
      left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top),
      width: Math.round(r.width), height: Math.round(r.height),
      scrollW: el.scrollWidth,
      minW: cs.minWidth, widthCss: cs.width, display: cs.display,
      grid: cs.gridTemplateColumns, flex: cs.flexDirection + '|' + cs.flexWrap,
      overflow: cs.overflowX,
    };
  };
  const visibleOverflow = (el) => {
    for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const o = getComputedStyle(p).overflowX;
      if (o === 'hidden' || o === 'clip' || o === 'auto' || o === 'scroll') return false;
    }
    return true;
  };
  const offenders = all.filter((el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && visibleOverflow(el) && (r.right > 392 + 1 || r.left < -1 || r.width > 392 + 1);
  }).slice(0, 25).map(info);
  const sel = ['.mp-container', '.mp-pdp', '.mp-pdp-gallery', '.mp-pdp-thumbs', '.mp-pdp-thumb', '.mp-pdp-main', '.mp-product-grid', 'main', '.mp-pdp > :last-child'].map((s) => {
    const el = document.querySelector(s);
    return el ? [s, info(el)] : [s, null];
  });
  return JSON.stringify({ innerWidth: window.innerWidth, docW: document.documentElement.scrollWidth, bodyW: document.body.scrollWidth, offenders, sel }, null, 2);
})()`;
const out = await send('Runtime.evaluate', { expression: expr, returnByValue: true });
console.log(out.result.value);
ws.close();
