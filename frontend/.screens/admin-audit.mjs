const width = Number(process.argv[2] || 392);
const base = 'http://localhost:9333';
const targets = await (await fetch(`${base}/json/list`)).json();
const page = targets.find((t) => t.type === 'page');
if (!page) throw new Error('No page target');
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0;
const pending = new Map();
ws.addEventListener('message', (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message));
    else resolve(msg.result);
  }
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
const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result.value;
await send('Page.enable');
await send('Runtime.enable');
await send('Emulation.setDeviceMetricsOverride', { width, height: 900, deviceScaleFactor: 2, mobile: true, screenWidth: width, screenHeight: 900 });
await send('Page.navigate', { url: 'http://localhost:5173/login' });
await wait(3500);
await evaluate(`fetch('/api/v1/auth/login', {method:'POST', headers:{'Content-Type':'application/json'}, credentials:'include', body: JSON.stringify({email:'seller@mpinge.test', password:'password'})}).then(r=>r.json()).then(d=>{ localStorage.setItem('mpinges_access_token', d.access_token); return d.user.role; })`);
const paths = ['/admin', '/admin/orders', '/admin/delivery', '/admin/chat', '/admin/disputes', '/admin/catalog', '/admin/payouts', '/admin/settings', '/admin/staff'];
for (const path of paths) {
  await send('Page.navigate', { url: `http://localhost:5173${path}` });
  await wait(3800);
  const info = await evaluate(`JSON.stringify((() => {
    const visibleOverflow = (el) => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const o = getComputedStyle(p).overflowX;
        if (o === 'hidden' || o === 'clip' || o === 'auto' || o === 'scroll') return false;
      }
      return true;
    };
    const offenders = [...(document.querySelector('.mp-admin-main') || document.body).querySelectorAll('*')].filter((el) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && visibleOverflow(el) && r.right > ${width + 1};
    }).slice(0, 8).map((el) => {
      const r = el.getBoundingClientRect();
      return { tag: el.tagName, cls: String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), text: (el.textContent || '').trim().slice(0, 40) };
    });
    return { path: location.pathname + location.search, title: ((document.querySelector('.mp-admin-main') || document.body).querySelector('h1')?.textContent || document.querySelector('.mp-admin-main')?.textContent || '').trim().slice(0, 60), innerWidth, scrollWidth: document.documentElement.scrollWidth, offenders };
  })())`);
  console.log(info);
}
ws.close();
