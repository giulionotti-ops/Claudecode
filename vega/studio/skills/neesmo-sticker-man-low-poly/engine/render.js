// node render.js <width> <outdir> [t1,t2,...]  (no times = full 30fps sequence)
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const w=+process.argv[2],out=process.argv[3],ts=process.argv[4];fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch();const p=await b.newPage({viewport:{width:w,height:Math.round(w*16/9)}});
await p.goto('file://'+__dirname+'/'+(process.env.SCENE||'scene.html'));await p.evaluate(()=>document.fonts.ready);
await p.evaluate(()=>{frame(0)});await p.waitForTimeout(300);
const end=await p.evaluate(()=>TM.end);
const list=ts?ts.split(',').map(Number):[...Array(Math.ceil(end*30)).keys()].map(i=>i/30);
for(let i=0;i<list.length;i++){await p.evaluate(t=>frame(t),list[i]);await p.screenshot({path:`${out}/f${String(i).padStart(4,'0')}.png`});}
await b.close();console.log('frames',list.length);})();
