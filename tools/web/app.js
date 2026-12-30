const $=id=>document.getElementById(id),mobile=matchMedia('(pointer:coarse)').matches||/android|iphone|ipad/i.test(navigator.userAgent);
let current=null,records=[],busy=false,worker,token=0,activeStream=null,limit;
const icons={wait:'~target~',ok:'~ok~',warn:'~warn~',busy:'~spinner~'};
const sections=['AB · 座椅與器材走廊','BC · 樓梯與壁畫區','CD · 吊燈走廊','DA · IB 展示走廊'];
const why={few:'可配對的特徵太少。請把門框、海報或轉角拍進來。',geometry:'配對點無法確認同一個位置。請沿走廊斜拍，保留遠近景物。',weak:'有效配對太少或太集中。請退後幾步，多拍一些周圍環境。',outside:'估計位置超出走廊範圍，請確認在教學大樓二樓。'};
function show(type,title,msg,details=false){
 $('info').className='info '+type;$('infoIcon').innerHTML=icons[type];$('infoIcon').classList.toggle('spin',type==='busy');
 $('state').textContent=title;$('message').textContent=msg;$('more').hidden=!details
}
// Use a single worker. Transfer pixels and the descriptor index without network requests.
function start(){
 const code=$('algorithm').textContent+`
 onmessage=e=>{
 const d=e.data;
 if(d.buffer){init(d.buffer);postMessage({ready:true});return}
 try{
 const pts=sift(d.img,d.w,d.h);postMessage({stage:'matching'});
 const m=match(pts);postMessage({stage:'geometry'});
 let best=locate(m,d.w,d.h,d.f);
 let focal=d.f;
 if(!d.mm){
 for(let f of [.39,.67,.88].map(v=>v*Math.max(d.w,d.h))){
 const r=locate(m,d.w,d.h,f);
 if(r.ok&&(!best.ok||r.inliers>best.inliers)){best=r;focal=f}
 }
 }
 postMessage({result:{...best,features:pts.length,focal}})
 }catch(err){postMessage({error:true})}
 }`;
 const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
 worker=new Worker(url);URL.revokeObjectURL(url);
 worker.onerror=()=>{end();$('ready').textContent='引擎無法啟動';show('warn','定位引擎無法啟動','請用 Safari 或 Chrome 開啟完整網頁。')};
 worker.onmessage=({data:d})=>{
 if(d.ready){$('ready').textContent='地圖已就緒';return}
 if(!busy)return;
 if(d.stage){$('tag').textContent=d.stage==='matching'?'比對三維地標…':'驗證位置…';return}
 if(d.error){end();show('warn','無法完成分析','請換一張照片再試。');return}
 Object.assign(current,d.result,{ms:Math.round(performance.now()-current.ts),time:new Date().toLocaleTimeString('zh-TW',{hour12:false})});
 end();records.unshift(current);records.length=Math.min(30,records.length);historyList();display(current);
 if(innerWidth<851)$('viewer').scrollIntoView({block:'center',behavior:'smooth'})
 };
 const s=atob($('database').textContent.trim()),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);
 worker.postMessage({buffer:u.buffer},[u.buffer])
}
function end(){
 busy=false;clearTimeout(limit);$('camera').disabled=$('choose').disabled=false;$('preview').classList.remove('scanning')
}
function reset(){
 token++;if(busy){worker.terminate();start()}end();current=null;$('preview').hidden=true;$('shot').removeAttribute('src');$('drop').classList.remove('loaded');zoom=1;drawMap();show('wait','等待定位','選擇照片後，定位結果會顯示在地圖上。')
}
function display(r){
 current=r;zoom=1;drawMap(r);$('shot').src=r.src;$('preview').hidden=false;$('drop').classList.add('loaded');$('tag').textContent=(r.ms/1000).toFixed(2)+' 秒　·　'+r.inliers+' 個內點';
 if(r.ok)show('ok',sections[r.edge],'X '+r.x.toFixed(2)+' m　 Y '+r.y.toFixed(2)+' m'+(r.ratio<.34||r.coverage<.07?'　接近門檻，建議複拍':''),true);
 else show('warn','未定位，請重拍',why[r.reason],true)
}
// Read FocalLengthIn35mmFilm from the TIFF EXIF IFD when available.
function focal(bytes){
 const u=new Uint8Array(bytes),d=new DataView(bytes);
 for(let p=0;p<u.length-12;p++){
  const key=d.getUint32(p),le=key===0x49492a00;
  if(!le&&key!==0x4d4d002a)continue;
  try{
   const u16=o=>d.getUint16(p+o,le),u32=o=>d.getUint32(p+o,le);
   function field(start,id){
    const count=Math.min(u16(start),512);
    for(let i=0;i<count;i++){
     const q=start+2+i*12;if(u16(q)===id)return u16(q+2)===3?u16(q+8):u32(q+8)
    }
   }
   const a=field(u32(4),34665),mm=a&&field(a,41989);
   if(mm>=8&&mm<=180)return mm
  }catch{}
 }
 return 0
}
async function load(file){
 if(busy||!file)return;reset();const n=token;
 if(file.size>35*1024*1024){show('warn','照片超過 35 MB','請選擇較小的照片。');return}
 const url=URL.createObjectURL(file);busy=true;$('camera').disabled=$('choose').disabled=true;
 show('busy','分析照片中','正在讀取照片與鏡頭資訊…');
 try{
  const source=new Image();source.src=url;await source.decode();const mm=focal(await file.slice(0,512*1024).arrayBuffer());
  if(n!==token)return;
  const W=source.naturalWidth,H=source.naturalHeight,scale=768/Math.max(W,H),w=Math.round(W*scale),h=Math.round(H*scale);
  if(Math.min(W,H)<100||Math.min(w,h)<160)throw Error('small');
  const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});ctx.imageSmoothingQuality='high';ctx.drawImage(source,0,0,w,h);
  const rgba=ctx.getImageData(0,0,w,h).data,img=new Uint8Array(w*h);
  for(let j=0;j<img.length;j++){const i=j*4;img[j]=Math.round(.299*rgba[i]+.587*rgba[i+1]+.114*rgba[i+2])}
  const f=(mm||24)*(Math.max(w,h)/Math.min(w,h)>1.6?768/36:Math.hypot(w,h)/Math.hypot(36,24));
  current={src:canvas.toDataURL('image/jpeg',.89),name:file.name,mm,ts:performance.now()};
  $('shot').src=current.src;$('drop').classList.add('loaded');$('preview').hidden=false;$('preview').classList.add('scanning');
  $('tag').textContent='擷取特徵…';show('busy','正在定位','正在和二樓走廊的 32,111 個地標比對。');
  worker.postMessage({img,w,h,mm,f},[img.buffer]);limit=setTimeout(()=>{reset();show('warn','分析逾時','請重新選擇照片。')},60000);
 }catch(e){
  if(n!==token)return;end();show('warn','無法使用這張照片',e.message==='small'?'畫面太小或過窄，請使用完整照片。':'瀏覽器無法讀取這個格式。HEIC 可用 iPhone 的 Safari 開啟，或改用 JPG。')
 }finally{URL.revokeObjectURL(url)}
}
function historyList(){
 $('actions').hidden=!records.length;$('count').textContent=records.length;$('records').innerHTML=records.length?'':'<div class="empty">~history~還沒有測試紀錄</div>';
 for(const r of records){
  const b=document.createElement('button');b.className='record';b.innerHTML='<img alt=""><span class="recordName"><b></b><small></small></span><span></span>';
  b.firstChild.src=r.src;b.querySelector('b').textContent=r.name;b.querySelector('small').textContent=r.time+'　·　'+r.inliers+' 個內點';
  b.lastChild.textContent=r.ok?sections[r.edge].slice(0,2)+' 走廊':'未定位';if(!r.ok)b.lastChild.className='bad';
  b.onclick=()=>{if(!busy){display(r);$('viewer').scrollIntoView({block:'center',behavior:'smooth'})}};$('records').appendChild(b)
 }
}
$('more').onclick=async()=>{
 const r=current;if(!r||busy)return;
 const a=new Image();a.src=r.src;await a.decode();const canvas=document.createElement('canvas');canvas.width=a.width;canvas.height=a.height;
 const c=canvas.getContext('2d');c.drawImage(a,0,0);c.fillStyle='#64ffb0';c.strokeStyle='#0c6955';c.lineWidth=1.5;
 for(let [x,y] of r.points||[]){c.beginPath();c.arc(x*a.width,y*a.height,4,0,Math.PI*2);c.fill();c.stroke()}
 $('annotated').src=canvas.toDataURL('image/jpeg',.91);
 const stats=[['結果',r.ok?sections[r.edge]:'未定位'],['等效焦距',r.mm?r.mm+' mm（EXIF）':'未提供，採估計值'],['特徵點',r.features],['初步配對',r.matches],['幾何內點',r.inliers],['內點占比',r.matches?(100*r.inliers/r.matches).toFixed(2)+'%':'—'],['覆蓋率',r.coverage!=null?(100*r.coverage).toFixed(2)+'%':'—']];
 if(r.ok)stats.push(['重投影誤差中位數',r.err.toFixed(2)+' px'],['X / Y 座標',r.x.toFixed(2)+' / '+r.y.toFixed(2)+' m']);
 $('metrics').innerHTML=stats.map(([a,b])=>'<div class="row"><dt>'+a+'</dt><dd>'+b+'</dd></div>').join('');$('details').showModal()
};
$('help').onclick=()=>$('guide').showModal();document.querySelectorAll('.close').forEach(b=>b.onclick=()=>b.closest('dialog').close());
$('choose').onclick=()=>$('input').click();
$('drop').onclick=()=>{if(!busy)$('input').click()};$('drop').onkeydown=e=>{if(e.target===$('drop')&&['Enter',' '].includes(e.key)){e.preventDefault();$('drop').click()}};
$('clear').onclick=e=>{e.stopPropagation();reset()};
for(let id of ['capture','input'])$(id).onchange=e=>{const f=e.target.files[0];e.target.value='';load(f)};
for(let name of ['dragover','dragleave','drop'])$('drop').addEventListener(name,e=>{e.preventDefault();$('drop').classList.toggle('over',name==='dragover');if(name==='drop')load(e.dataTransfer.files[0])});
if(mobile)$('dropTitle').textContent='拍照或從相簿選取';
$('camera').onclick=async()=>{
 if(mobile||!navigator.mediaDevices?.getUserMedia){$('capture').click();return}
 try{
 activeStream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1920}},audio:false});
 $('live').srcObject=activeStream;$('webcam').showModal()
 }catch{reset();show('warn','無法使用相機','請確認相機權限，或按「上傳照片」選取檔案。')}
};
function stop(){activeStream?.getTracks().forEach(t=>t.stop());activeStream=null;$('live').srcObject=null}
$('webcam').onclose=stop;window.addEventListener('pagehide',stop);
$('snap').onclick=()=>{let a=$('live');if(!a.videoWidth)return;const c=document.createElement('canvas');c.width=a.videoWidth;c.height=a.videoHeight;c.getContext('2d').drawImage(a,0,0);$('webcam').close();c.toBlob(b=>{if(b)load(new File([b],'相機拍攝.jpg',{type:b.type}))},'image/jpeg',.95)};
$('wipe').onclick=()=>{if(!busy&&confirm('清除本頁所有照片與測試紀錄？')){records=[];historyList();reset()}};
$('csv').onclick=()=>{
 const rows=[['時間','檔名','結果','X (m)','Y (m)','配對','內點','覆蓋率 (%)','處理時間 (ms)','原因'],...records.map(r=>[r.time,r.name,r.ok?sections[r.edge]:'未定位',r.x?.toFixed(3),r.y?.toFixed(3),r.matches,r.inliers,r.coverage==null?'':(r.coverage*100).toFixed(2),r.ms,why[r.reason]||''])];
 const url=URL.createObjectURL(new Blob(['\ufeff'+rows.map(a=>a.map((v,i)=>'"'+String(v??'').replace(/"/g,'""').replace(/^\s*[=+@-]/,s=>i===1?"'"+s:s)+'"').join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));let a=document.createElement('a');a.href=url;a.download='ZERO-BEACON.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000)
};
for(let id of ['two','three'])$(id).onclick=()=>{flat=id==='two';for(let b of ['two','three']){$(b).classList.toggle('on',id===b);$(b).setAttribute('aria-pressed',id===b)}drawMap(current)};
$('plus').onclick=()=>{zoom=Math.min(2.4,zoom+.2);drawMap(current)};$('minus').onclick=()=>{zoom=Math.max(.75,zoom-.2);drawMap(current)};
$('expand').onclick=()=>{zoom=1;$('viewer').classList.toggle('big');drawMap(current)};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('viewer').classList.contains('big')&&!document.querySelector('dialog[open]'))$('expand').click()});
historyList();drawMap();start();
