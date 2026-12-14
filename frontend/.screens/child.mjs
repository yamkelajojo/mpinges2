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
await send('Emulation.setDeviceMetricsOverride',{width:320,height:900,deviceScaleFactor:2,mobile:true,screenWidth:320,screenHeight:900});
await send('Page.navigate',{url:'http://localhost:5173/login'}); await wait(3000);
await evaluate(`fetch('/api/v1/auth/login', {method:'POST', headers:{'Content-Type':'application/json'}, credentials:'include', body: JSON.stringify({email:'seller@mpinge.test', password:'password'})}).then(r=>r.json()).then(d=>{ if(d.access_token) localStorage.setItem('mpinges_access_token', d.access_token); return d.user?.role; })`);
await send('Page.navigate',{url:'http://localhost:5173/admin'}); await wait(5000);
console.log(await evaluate(`JSON.stringify((() => {
  const shell = document.querySelector('.mp-admin-shell');
  const href = [...document.styleSheets].flatMap((ss) => { try { return [...ss.cssRules]; } catch { return []; } }).find((r) => r.cssText && r.cssText.includes('.mp-admin-shell'));
  const matches = href ? [...href.cssRules].map((r) => ({ text: r.cssText.slice(0,120), matches: matchMedia(r.conditionText || '').matches })) : [];
  return {
    innerWidth,
    clientWidth: document.documentElement.clientWidth,
    shellW: shell.getBoundingClientRect().width,
    shellCS: { display: getComputedStyle(shell).display, cols: getComputedStyle(shell).gridTemplateColumns, minWidth: getComputedStyle(shell).minWidth },
    children: [...shell.children].map((c) => ({ cls: c.className, w: c.getBoundingClientRect().width, minW: getComputedStyle(c).minWidth })),
    rules: matches,
    media: { m920: matchMedia('(max-width: 920px)').matches, m980: matchMedia('(max-width: 980px)').matches },
  };
})())`));
ws.close();
