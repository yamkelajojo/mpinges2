const base = 'http://localhost:9333';
const targets = await (await fetch(`${base}/json/list`)).json();
const page = targets.find((t) => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0; const pending = new Map(); const events = [];
ws.addEventListener('message', (event) => { const msg = JSON.parse(event.data); if (msg.id && pending.has(msg.id)) { const {resolve,reject}=pending.get(msg.id); pending.delete(msg.id); msg.error?reject(new Error(msg.error.message)):resolve(msg.result); } else events.push(msg); });
await new Promise((res,rej)=>{ws.addEventListener('open',res,{once:true});ws.addEventListener('error',rej,{once:true});});
const send=(method,params={})=>new Promise((resolve,reject)=>{const msgId=++id;pending.set(msgId,{resolve,reject});ws.send(JSON.stringify({id:msgId,method,params}));});
const wait=(ms)=>new Promise(r=>setTimeout(r,ms));
const evaluate=async(expression)=>(await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true})).result.value;
await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
await send('Emulation.setDeviceMetricsOverride',{width:392,height:900,deviceScaleFactor:2,mobile:true,screenWidth:392,screenHeight:900});
await send('Page.navigate',{url:'http://localhost:5173/login'}); await wait(3000);
await evaluate(`fetch('/api/v1/auth/login', {method:'POST', headers:{'Content-Type':'application/json'}, credentials:'include', body: JSON.stringify({email:'seller@mpinge.test', password:'password'})}).then(r=>r.json()).then(d=>{ if(d.access_token) localStorage.setItem('mpinges_access_token', d.access_token); return d.user?.role; })`);
events.length = 0;
await send('Page.navigate',{url:'http://localhost:5173/admin'}); await wait(5000);
console.log('URL', await evaluate('location.href'));
console.log('HTML', (await evaluate('document.body.innerHTML.slice(0,500)')));
console.log('EVENTS');
for (const e of events) {
  if (e.method === 'Runtime.exceptionThrown') console.log('EXC', JSON.stringify(e.params.exceptionDetails).slice(0,1500));
  if (e.method === 'Log.entryAdded') console.log('LOG', e.params.entry.level, e.params.entry.text.slice(0,500));
  if (e.method === 'Runtime.consoleAPICalled') console.log('CONSOLE', e.params.type, e.params.args.map(a=>a.value||a.description).join(' ').slice(0,500));
}
ws.close();
