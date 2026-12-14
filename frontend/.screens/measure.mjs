const base = 'http://localhost:9333';
const targets = await (await fetch(`${base}/json/list`)).json();
const page = targets.find((t) => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0; const pending = new Map();
ws.addEventListener('message', (event) => { const msg = JSON.parse(event.data); if (msg.id && pending.has(msg.id)) { const {resolve,reject}=pending.get(msg.id); pending.delete(msg.id); msg.error?reject(new Error(msg.error.message)):resolve(msg.result); } });
await new Promise((res,rej)=>{ws.addEventListener('open',res,{once:true});ws.addEventListener('error',rej,{once:true});});
const send=(method,params={})=>new Promise((resolve,reject)=>{const msgId=++id;pending.set(msgId,{resolve,reject});ws.send(JSON.stringify({id:msgId,method,params}));});
const wait=(ms)=>new Promise(r=>setTimeout(r,ms));
const evaluate=async(expression)=>(await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true})).result.value;
await send('Page.enable'); await send('Runtime.enable');
await send('Emulation.setDeviceMetricsOverride',{width:392,height:900,deviceScaleFactor:2,mobile:true,screenWidth:392,screenHeight:900});
await send('Page.navigate',{url:'http://localhost:5173/login'}); await wait(3000);
await evaluate(`fetch('/api/v1/auth/login', {method:'POST', headers:{'Content-Type':'application/json'}, credentials:'include', body: JSON.stringify({email:'seller@mpinge.test', password:'password'})}).then(r=>r.json()).then(d=>{ if(d.access_token) localStorage.setItem('mpinges_access_token', d.access_token); return d.user?.role; })`);
await send('Page.navigate',{url:'http://localhost:5173/admin'}); await wait(4500);
// Browser-level viewport override (works even with a 438px min window).
const { windowId } = await send('Browser.getWindowForTarget');
for (const w of [392, 360, 320]) {
  await send('Emulation.setDeviceMetricsOverride',{width:w,height:900,deviceScaleFactor:2,mobile:true,screenWidth:w,screenHeight:900});
  await send('Emulation.setVisibleSize',{width:w,height:900}).catch(()=>{});
  await wait(700);
  console.log(w, await evaluate(`JSON.stringify((() => {
    const all = [...document.querySelectorAll('main *')];
    const bad = all.map((el) => {
      const r = el.getBoundingClientRect();
      return { tag: el.tagName, cls: String(el.className).slice(0,50), w: Math.round(r.width) };
    }).filter((x) => x.w > ${w}).sort((a,b) => b.w - a.w).slice(0, 8);
    const shell = document.querySelector('.mp-admin-shell');
    const cs = shell ? getComputedStyle(shell) : null;
    return { innerWidth, doc: document.documentElement.scrollWidth, bad,
      shellBox: shell?.getBoundingClientRect().width,
      shellCols: cs?.gridTemplateColumns, shellDisplay: cs?.display,
      media920: matchMedia('(max-width: 920px)').matches,
      shells: [...document.querySelectorAll('.mp-admin-shell')].length,
      shellParent: document.querySelector('.mp-admin-shell')?.parentElement?.className,
      pageEnterParents: [...document.querySelectorAll('.mp-page-enter')].map((el) => el.className + ' > ' + el.firstElementChild?.className),
      media980: matchMedia('(max-width: 980px)').matches,
      css: [...document.styleSheets].map((s) => { try { return [...s.cssRules].filter((r) => r.cssText && r.cssText.includes('mp-admin-shell')).map((r) => r.cssText.slice(0,200)); } catch { return []; } }).flat(),
    };
  })())`));
}
ws.close();
