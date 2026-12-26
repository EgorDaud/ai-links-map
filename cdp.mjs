// Общая часть: Chrome без окна по протоколу DevTools, только локальные файлы.
import {spawn} from 'node:child_process';import {writeFileSync,mkdtempSync,rmSync} from 'node:fs';import {tmpdir} from 'node:os';import path from 'node:path';import {fileURLToPath,pathToFileURL} from 'node:url';
export const dir=path.dirname(fileURLToPath(import.meta.url));
// Путь к Chrome задаётся переменной CHROME_PATH, иначе берётся обычный для системы
const CHROME=process.env.CHROME_PATH||{win32:'C:/Program Files/Google/Chrome/Application/chrome.exe',darwin:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}[process.platform]||'google-chrome';
export const sleep=ms=>new Promise(r=>setTimeout(r,ms));
export const url=f=>pathToFileURL(path.join(dir,f)).href;
export async function chrome(port=9341){
  const prof=mkdtempSync(path.join(tmpdir(),'linksmap-'));
  const ch=spawn(CHROME,['--headless=new','--no-first-run','--disable-background-networking','--hide-scrollbars','--remote-debugging-port='+port,'--user-data-dir='+prof,'about:blank'],{stdio:'ignore'});
  let list;for(let i=0;i<50;i++){try{list=await(await fetch(`http://127.0.0.1:${port}/json`)).json();if(list.some(t=>t.type==='page'))break;}catch{}await sleep(200);}
  const ws=new WebSocket(list.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let id=0;const wait=new Map(),errs=[];
  ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id){wait.get(d.id)(d);wait.delete(d.id);}
    else if(d.method==='Runtime.exceptionThrown')errs.push(d.params.exceptionDetails.exception?.description||d.params.exceptionDetails.text);
    else if(d.method==='Runtime.consoleAPICalled'&&['error','warning'].includes(d.params.type))errs.push('консоль: '+d.params.args.map(a=>a.value||a.description).join(' '));
    else if(d.method==='Log.entryAdded'&&d.params.entry.level==='error')errs.push('журнал: '+d.params.entry.text);
    else if(d.method==='Network.requestWillBeSent'&&!/^(file|about|data|blob):/.test(d.params.request.url))errs.push('сеть: '+d.params.request.url);};
  const cmd=(method,params={})=>new Promise(r=>{wait.set(++id,r);ws.send(JSON.stringify({id,method,params}));});
  const ev=async x=>{const r=await cmd('Runtime.evaluate',{expression:x,returnByValue:true,awaitPromise:true});if(r.result?.exceptionDetails)errs.push('eval '+x.slice(0,120)+': '+r.result.exceptionDetails.exception?.description);return r.result?.result?.value;};
  for(const d of['Runtime','Page','Network','Log'])await cmd(d+'.enable');
  async function open(file,w,h,theme='light',{hash='',mobile=false,wait:ms=0}={}){
    await cmd('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile});
    await cmd('Emulation.setTouchEmulationEnabled',{enabled:mobile,maxTouchPoints:mobile?5:1});
    await cmd('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:theme}]});
    await cmd('Page.navigate',{url:'about:blank'});await cmd('Page.navigate',{url:url(file)+hash});
    for(let i=0;i<100;i++){if(await ev(`!!document.querySelector('.node')||(document.readyState==='complete'&&!!document.querySelector('.mx,.lt'))`))break;await sleep(50);}await sleep(ms||250);}
  async function shot(name,full){const r=await cmd('Page.captureScreenshot',{format:'png',captureBeyondViewport:!!full,...(full?{clip:{x:0,y:0,width:await ev('innerWidth'),height:await ev('document.documentElement.scrollHeight'),scale:1}}:{})});writeFileSync(path.join(dir,name+'.png'),Buffer.from(r.result.data,'base64'));}
  const click=q=>ev(`(()=>{const e=document.querySelector(${JSON.stringify(q)});if(!e)throw new Error('нет '+${JSON.stringify(q)});e.dispatchEvent(new MouseEvent('click',{bubbles:true}));})()`);
  const close=async()=>{ws.close();ch.kill();await sleep(400);try{rmSync(prof,{recursive:true,force:true});}catch{}};
  return{cmd,ev,open,shot,click,errs,close};
}
// наложения подписей и знаков, обрезка, линии сквозь чужие знаки, мелкий текст; узлы — только на карте: такой же знак бывает и в панели
export const geo=`(()=>{const R=e=>e.getBoundingClientRect(),over=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1,N=[...document.querySelectorAll('#net .node')],F=document.querySelector('.fr');
const B=N.map(n=>{const q=n.closest('.fr');return[...n.querySelectorAll('.body,.nm,.sh,.flag'),...(q?q.querySelectorAll('.tl,.ic'):[])].map(R).filter(b=>b.width);}),st=R(document.querySelector('#net')),out=b=>b.left<st.left-.5||b.right>st.right+.5||b.top<st.top-.5||b.bottom>st.bottom+.5;
const o=[];for(let i=0;i<N.length;i++)for(let j=i+1;j<N.length;j++)if(B[i].some(a=>B[j].some(b=>over(a,b))))o.push(N[i].id+'×'+N[j].id);
const cl=N.filter((n,i)=>B[i].some(out)).map(n=>n.id),Z=[...document.querySelectorAll('.zone text')].map(R).filter(b=>b.width),zt=N.filter((n,i)=>B[i].some(b=>Z.some(z=>over(b,z)))).map(n=>n.id),zz=Z.filter((a,i)=>Z.some((b,j)=>j>i&&over(a,b))||out(a)).length;
const thr=[],m=document.querySelector('#world').getScreenCTM();document.querySelectorAll('.edge,.th,.trunk').forEach(g=>{const p=g.querySelector('.ln');if(!p||g.style.display==='none')return;const L=p.getTotalLength(),pts=[];for(let t=0;t<=1;t+=.02){const q=p.getPointAtLength(L*t);pts.push([q.x+m.e,q.y+m.f]);}
if(pts.some(q=>q[0]<st.left||q[0]>st.right||q[1]<st.top||q[1]>st.bottom))thr.push('край '+(g.id||g.dataset.o||g.dataset.p));
N.forEach((n,i)=>{const e=n.querySelector('.body'),b=B[i][0],cx=(b.left+b.right)/2,cy=(b.top+b.bottom)/2,w=b.width/2-1,h=b.height/2-1;if(g.dataset.o===n.dataset.n||g.dataset.p&&g.dataset.p.split('|').includes(n.dataset.n))return;if(pts.slice(3,-3).some(q=>{const x=Math.abs(q[0]-cx),y=Math.abs(q[1]-cy);return e.tagName==='circle'?Math.hypot(x,y)<w:e.tagName==='path'?y<h&&x<w-y*.5:x<w&&y<h}))thr.push((g.id||g.dataset.o||g.dataset.p)+'→'+n.id);});});
const small=[...document.querySelectorAll('body *')].filter(e=>[...e.childNodes].some(t=>t.nodeType===3&&t.textContent.trim())&&e.getClientRects().length&&!e.closest('.sr,script,style')&&parseFloat(getComputedStyle(e).fontSize)<12).map(e=>e.className.baseVal||e.className||e.tagName);
return[o,cl,zt,zz,thr,[...new Set(small)],Math.max(0,document.documentElement.scrollWidth-innerWidth)]})()`,clean=[[],[],[],0,[],[],0];
