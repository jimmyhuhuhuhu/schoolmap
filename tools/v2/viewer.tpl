<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ZERO-BEACON｜走廊三維重建</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101b26;color:#edf3fa;font:15px/1.55 "Segoe UI","Microsoft JhengHei",sans-serif}main{max-width:1420px;margin:auto;padding:3vh 4vw}header,.tools,.row,.legend{display:flex;flex-wrap:wrap;gap:10px;align-items:center}header,.row{justify-content:space-between}.tag{font:600 12px monospace;letter-spacing:2px;color:#88d8d4}h1{font-size:clamp(22px,3vw,32px);margin:6px 0 12px}button,label{background:#192c3d;color:#e0ebf3;cursor:pointer;border-radius:6px;border:1px solid #345065;padding:7px 12px;font:inherit;font-size:14px;display:inline-flex;align-items:center;gap:7px}button:hover,button:focus-visible,label:hover{background:#2b4756}input{accent-color:#83dacc;margin:0}#stage{position:relative;border:1px solid #344658;border-radius:12px;overflow:hidden;margin:14px 0;background:#0b141f}canvas{display:block;width:100%;height:clamp(320px,54vh,760px);touch-action:none;cursor:grab}canvas:active{cursor:grabbing}.stats{display:flex;gap:24px;flex-wrap:wrap}.stats div{display:grid}.stats b{font:600 22px 'Segoe UI',sans-serif;font-variant-numeric:tabular-nums}.muted,.stats span,footer{font-size:13px;color:#abc0d0}#hint{position:absolute;top:8px;left:10px;max-width:96%;font:13px/1.4 monospace;white-space:pre-line;padding:6px 9px;color:#d9ecee;background:#101b26d9;border-radius:4px;pointer-events:none}.legend label{border-color:transparent}#legend input{accent-color:var(--c)}.sw{height:3px;width:19px;background:var(--c)}footer{border-top:1px solid #2c4052;margin-top:18px;padding:12px 0}.row{margin:10px 0}strong{font-weight:600;color:#f6f9ff}p{margin:.4em 0}
</style>
<main><header><div><div class="tag">ZERO-BEACON　/　V2</div><h1>環形走廊三維重建</h1></div><div class="stats" id="stats"></div></header>
<div class="row"><div class="tools"><button id="topview">俯視</button><button id="oblique">立體</button><button id="reset">重設視角</button><label><input type="checkbox" id="points" checked>特徵點</label><label><input type="checkbox" id="ref" checked>實測長寬參考框</label></div><span class="muted">拖曳旋轉　·　滾輪縮放　·　Shift 拖曳平移</span></div>
<div id="stage"><canvas id="scene" aria-label="四支影片的相機軌跡與三維特徵點"></canvas><div id="hint">移到軌跡上查看拍攝時間及估計座標</div></div>
<div class="row"><div class="legend" id="legend"></div><span class="muted">已定位影格 / 抽取影格</span></div>
<footer><p><strong>尺度檢查</strong>　<span id="measures"></span></p>
<p>虛線框依中心線實測長寬繪製。以四段直走軌跡擬合的交點估計轉角，僅用 AB 設定比例，保留原始形狀。Z 相對於拍攝鏡頭的中位高度。軌跡遇到缺幀或共視不足時斷開。</p>
<p>這是稀疏點雲。估計座標供檢視建圖形狀，實際定位精度需用獨立測點驗證。本檔可離線開啟。</p></footer></main>
<script>
const d=__DATA__, $=id=>document.getElementById(id), C=$('scene'), ctx=C.getContext('2d'),pal=['#58e4eb','#ffbb57','#c2a3ff','#8de881'], pts=d.cloud;
$('stats').innerHTML=[[d.n+' / '+d.total,'已定位影格'],[d.count.toLocaleString(),'三維特徵點'],[d.err.toFixed(2)+' px','平均重投影誤差']].map(a=>'<div><b>'+a[0]+'</b><span>'+a[1]+'</span></div>').join('');
$('measures').textContent='AB 校準為 36.75 m，BC、CD、DA 依序估為 '+d.edges.slice(1).map(x=>x.toFixed(2)+' m').join('、')+'。';
let cam,view,w,h,drag=null,hover=null,active=[true,true,true,true],last=[];
d.paths.forEach((p,k)=>{let l=document.createElement('label');l.style.setProperty('--c',pal[k]);l.innerHTML='<input type="checkbox" checked><span class="sw"></span>'+(9845+k)+'　'+p.length+' / '+d.totals[k];l.firstChild.onchange=e=>{active[k]=e.target.checked;hover=null;draw()};$('legend').appendChild(l)});
function home(a,e){cam={a,e,x:0,y:0,z:1};hover=null;draw()}
function size(){w=C.clientWidth;h=C.clientHeight;let r=Math.min(2,devicePixelRatio||1);C.width=w*r;C.height=h*r;ctx.setTransform(r,0,0,r,0,0);draw()}
function draw(){
if(!cam||!w)return;ctx.clearRect(0,0,w,h);
const c=Math.cos(cam.a),s=Math.sin(cam.a),v=Math.sin(cam.e),u=Math.cos(cam.e),z=Math.min(w/46,h/21)*cam.z;
function p(x,y,b=0){x-=18.375;y-=5.73;return [w/2+cam.x+z*(x*c-y*s),h/2+cam.y-z*((x*s+y*c)*v+b*u)]}
function line(a,b){ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke()}
ctx.strokeStyle='#192937';ctx.lineWidth=1;
for(let i=-10;i<=50;i+=5)line(p(i,-10),p(i,25));
for(let i=-10;i<=25;i+=5)line(p(-10,i),p(50,i));
if($('points').checked){let rad=Math.max(1.2,Math.min(3,z*.09));for(let i=0;i<pts.length;i+=4){let t=p(pts[i],pts[i+1],pts[i+2]);ctx.fillStyle=['#38596eb0','#6287a193','#a7b9cc9a','#e0e6ed80'][pts[i+3]];ctx.fillRect(t[0],t[1],rad,rad)}}
if($('ref').checked){let r=[[0,0],[36.75,0],[36.75,11.46],[0,11.46]].map(a=>p(...a));ctx.lineWidth=1.45;ctx.strokeStyle='#eff5ffdd';ctx.setLineDash([6,5]);for(let i=0;i<4;i++)line(r[i],r[(i+1)%4]);ctx.setLineDash([]);ctx.font='bold 14px Segoe UI';ctx.textAlign='center';r.forEach(([x,y],i)=>{let dx=x-w/2-cam.x,dy=y-h/2-cam.y;ctx.fillStyle='#f5faff';ctx.fillRect(x-3,y-3,6,6);ctx.fillText('ABCD'[i],x+Math.sign(dx)*13,y+Math.sign(dy)*17+4)})}
last=[];d.paths.forEach((path,k)=>{if(!active[k])return;let prev=null;ctx.strokeStyle=ctx.fillStyle=pal[k];ctx.lineWidth=2;for(let row of path){let a=p(...row.slice(0,3));if(prev&&row[4])line(prev,a);ctx.beginPath();ctx.arc(...a,2.3,0,7);ctx.fill();last.push([a,row,k]);prev=a}});
let text='移到軌跡上查看拍攝時間及估計座標';
if(hover){let near=null,dist=17;for(let q of last){let b=Math.hypot(q[0][0]-hover[0],q[0][1]-hover[1]);if(b<dist){dist=b;near=q}}if(near){let [a,r,k]=near;ctx.strokeStyle='#fff';ctx.lineWidth=2;ctx.beginPath();ctx.arc(...a,7,0,7);ctx.stroke();text='IMG_'+(9845+k)+'　'+r[3].toFixed(2)+' s\nXYZ ≈ '+r.slice(0,3).map(x=>x.toFixed(2)).join(' / ')+' m'}}
$('hint').textContent=text;
}
C.onpointerdown=e=>{C.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,c:{...cam},shift:e.shiftKey};hover=null};
C.onpointermove=e=>{if(drag){let dx=e.clientX-drag.x,dy=e.clientY-drag.y,b=drag.c;if(drag.shift){cam.x=b.x+dx;cam.y=b.y+dy}else{cam.a=b.a+dx*.006;cam.e=Math.max(-1.57,Math.min(Math.PI/2,b.e+dy*.007))}}else hover=[e.offsetX,e.offsetY];draw()};
C.onpointerup=C.onpointercancel=()=>drag=null;C.onpointerleave=()=>{hover=null;draw()};
C.onwheel=e=>{e.preventDefault();cam.z=Math.max(.3,Math.min(15,cam.z*Math.exp(-e.deltaY*.001)));draw()};
$('ref').onchange=$('points').onchange=draw;$('topview').onclick=$('reset').onclick=()=>home(0,Math.PI/2);$('oblique').onclick=()=>home(-.22,.71);
window.addEventListener('resize',size);size();home(0,Math.PI/2);
</script></html>
