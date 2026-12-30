// Project measured corridor coordinates into a schematic plan. The rooms and garden are illustrations.
const C=[[0,0],[36.75,0],[35.97,11.52],[.25,11.78]];
let flat=false,showRoute=true,zoom=1;
function drawMap(result){
 const r=result?.ok?result:null;
 const pt=([x,y,z=0])=>flat?[96+14.1*x,264-13.5*y]:[172+x*12.75-y*9,278-x*3.5-y*7.4-z*8];
 let body='';
 function poly(q,fill,stroke='none',sw=1){
  body+='<polygon points="'+q.map(v=>pt(v).join(',')).join(' ')+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+sw+'" stroke-linejoin="round"/>'
 }
 function top(x,y,w,d,z,col,stroke='none',sw=1){poly([[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]],col,stroke,sw)}
 function block(x,y,w,d,z,h,fill,front='#c6d6ec',side='#a7bdda',edge='none'){
  if(!flat){
   poly([[x,y,z],[x+w,y,z],[x+w,y,z+h],[x,y,z+h]],front);
   poly([[x+w,y,z],[x+w,y+d,z],[x+w,y+d,z+h],[x+w,y,z+h]],side);
  }
  top(x,y,w,d,z+h,fill,edge,.85)
 }
 function line(a,b,c,w=1,other=''){
  const [x,y]=pt(a),[u,v]=pt(b);
  body+='<path d="M'+x+','+y+' L'+u+','+v+'" fill="none" stroke="'+c+'" stroke-width="'+w+'" stroke-linecap="round" '+other+'/>'
 }
 function ellipse(x,y,z,rx,ry,fill){
  const [cx,cy]=pt([x,y,z]);body+='<ellipse cx="'+cx+'" cy="'+cy+'" rx="'+rx+'" ry="'+ry+'" fill="'+fill+'"/>'
 }
 function tree(x,y,k=1){
  ellipse(x+.3,y,.04,11*k,5*k,'#85c6b9');
  if(!flat)line([x,y,0],[x,y,1.5*k],'#568d85',2.5);
  ellipse(x,y,1.9*k,9*k,(flat?9:12)*k,'#43b79b');ellipse(x-.15,y+.08,2.21*k,7.6*k,(flat?7:9)*k,'#71d2af');
  ellipse(x-.33,y+.19,2.62*k,4*k,4*k,'#9ce4bd')
 }
 body+='<g filter="url(#shadow)">';
 block(-4,-4,44.5,19.6,-2.3,2.1,'#dce7f6','#a2bbdb','#8aa7cf');
 block(-4,-4,44.5,19.6,-.32,.32,'#fdfefe','#deebf7','#bdcfe6');
 body+='</g>';
 if(!flat){
  for(let k=-3;k<40;k+=1.6)block(k,-4.02,1,.02,-1.9,1.14,'#f0f4fa','#7599c6');
  for(let k=-3;k<15;k+=1.6)block(40.5,k,.01,1,-1.9,1.14,'#f0f4fa','#6689b9','#678bbe');
 }
 top(-1.45,-1.42,39.6,14.55,.01,'#d5e6ff');
 block(1.81,1.73,32.15,8.14,.01,.22,'#abe3cf','#a9cfdb','#a6c7dd');
 top(2.45,2.3,30.8,7,.24,'#c8efda');
 for(let x of [6,18,30])top(x-1,1.75,2,8,.26,'#f5f7ef');
 top(2,5.18,31.7,1.42,.27,'#f5f7ef');
 for(let j of [3.2,7.7])for(let i of [9,21])block(i,j,5.5,.85,.25,.32,'#87d1af','#63bb97','#56ad90');
 for(let [x,y,k] of [[4,8,.85],[10,8,1],[13,8,.8],[15,8,1.05],[21,8,.85],[23,8,1],[28,8,.8],[32,7.9,1.05],[4,3.5,.65],[10,3.5,.85],[14,3.5,.72],[21,3.5,1],[25,3.5,.8],[28,3.5,1],[32,3.5,.6]])tree(x,y,k);
 function room(x,y,w,d,high){
  const h=flat?.1:high?2.05:1.12;
  block(x,y,w,d,.1,h,'#edf3fc','#cfddf0','#b0c6e3','#bed1e9');
  top(x+.26,y+.28,w-.52,d-.56,.15+h,'#fbfdff');
  if(!flat){
   for(let j=x+.44;j<x+w-1;j+=1.18)block(j,y-.012,.88,.02,.27,h*.67,'#fff','#95b9df');
   for(let j=y+.3;j<y+d-.8;j+=1.1)block(x+w,j,.01,.78,.28,h*.65,'#fff','#7199c7','#7fa6d1');
   block(x-.05,y-.05,w+.1,d+.1,h+.06,.17,'#ffffff','#edf3fc','#d1e0f2','#d9e5f4')
  }
 }
 for(let j=0;j<8;j++){
  room(-3.9+5.54*j,13.25,5.4,2.23,true);
  room(-3.9+5.54*j,-3.92,5.4,2.25,false)
 }
 for(let j=0;j<3;j++){room(-3.9,-1.4+4.9*j,2.35,4.74,true);room(38.25,-1.4+4.9*j,2.15,4.74,false)}
 for(let i of [0,1,2,3]){
  let a=C[i],b=C[(i+1)%4];
  line(a,b,'#fbfdff',7);
  if(showRoute)line(a,b,'#4587ff',3.2,'stroke-dasharray="5 6"')
 }
 for(let i=0;i<4;i++){
  let [x,y]=pt(C[i]),dx=(i===0||i===3?-1:1)*(flat?20:23),dy=(i<2?1:-1)*(flat?22:27);
  body+='<circle cx="'+x+'" cy="'+y+'" r="5" fill="#fff" stroke="#377af2" stroke-width="2.8"/><g transform="translate('+(x+dx)+' '+(y+dy)+')"><circle r="14" fill="#fff" stroke="#d0dff4"/><text text-anchor="middle" y="5" fill="#234671" font-size="15" font-weight="700">'+'ABCD'[i]+'</text></g>'
 }
 if(r){
  let [x,y]=pt([r.x,r.y]);body+='<g transform="translate('+x+' '+y+')"><circle r="19" fill="#ff7635" opacity=".23"/><circle r="6" stroke="white" stroke-width="2.5" fill="#ff6428"/><path d="M0 -6 C-5 -13 -16 -23 -16 -32 A16 16 0 1 1 16 -32 C16 -23 5 -13 0 -6" fill="#ff6428" stroke="#fff" stroke-width="2.5"/><circle cy="-32" r="5.5" fill="white"/></g>'
 }
 const svg=document.getElementById('floor');
 svg.setAttribute('viewBox',flat?'0 0 710 365':'-55 -70 800 472');
 svg.innerHTML='<defs><filter id="shadow" x="-30%" y="-50%" width="170%" height="220%"><feDropShadow dx="1" dy="15" stdDeviation="14" flood-color="#355e9c" flood-opacity=".25"/></filter></defs>'+body;
 const [x,y]=pt(r?[r.x,r.y]:[18,6]);
 const rect=svg.viewBox.baseVal;
 svg.style.transformOrigin=((x-rect.x)*100/rect.width)+'% '+((y-rect.y)*100/rect.height)+'%';
 svg.style.transform='scale('+zoom+')'
}
