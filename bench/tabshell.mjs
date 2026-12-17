import { chromium } from 'playwright';
const browser=await chromium.launch({args:['--enable-unsafe-swiftshader']});
const page=await browser.newPage();
page.on('console',m=>{ if(['warning','error'].includes(m.type())) console.log(m.text().slice(0,200)) });
page.on('pageerror',e=>console.log(e.message));
try {
await page.goto('http://127.0.0.1:18631/');
await page.waitForFunction(()=>window.tabshell?.term);
await page.setInputFiles('#nextcmd-file','out/nextcmd-int8.onnx');
await page.waitForFunction(()=>/Ready|Could not/.test(document.querySelector('#nextcmd-status').textContent));
console.log(await page.locator('#nextcmd-status').textContent());
console.log(await page.evaluate(async()=>{
const {term}=window.tabshell;
const ghost=term.element.querySelector('.xterm-screen > span');
term.focus();
const write=s=>new Promise(r=>term.write(s,r));
let times=[];
for(let i=0;i<105;i++){
  await write('\r\x1b[2K\x1b]7777;next;0;app;main\x07$ ');
  const p=['git stat','cargo tes','kubectl get p','docker imag','npm run b'][i%5];
  const start=performance.now();
  for (const ch of p) term.input(ch,true);
  await write(p);
  await new Promise((resolve,reject)=>{
    const poll=()=>{if(ghost.textContent)resolve();else if(performance.now()-start>2500)reject(Error('timed out '+p+' '+document.activeElement.tagName+' '+term.buffer.active.cursorX));else requestAnimationFrame(poll)};
    requestAnimationFrame(poll);
  });
  if(i>=5)times.push(performance.now()-start);
}
times.sort((a,b)=>a-b);
return [times.length,times[49],times[94],ghost.textContent]
}));
await page.keyboard.press('ArrowRight');
console.log('accepted',await page.locator('.xterm-screen > span').textContent());
}finally{await browser.close()}
