const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('outputs/ZERO-BEACON-3D.html','utf8'),source=html.split('<script>')[1].split('</script>')[0];
const nodes={}, make=()=>({firstChild:{},style:{setProperty(){}},appendChild(){},clientWidth:1000,clientHeight:500,checked:true,getContext:()=>ctx,setPointerCapture(){}});
let calls=0;const ctx=new Proxy({},{get(o,k){return (...args)=>{calls++;assert((k==='fillText'?args.slice(1):args).flat().every(Number.isFinite),String(k))}}});
const context={document:{getElementById:id=>nodes[id]??=make(),createElement:make},window:{addEventListener(){}},devicePixelRatio:1};
vm.runInNewContext(source,context);
nodes.oblique.onclick();nodes.scene.onpointerdown({pointerId:0,clientX:2,clientY:100});nodes.scene.onpointermove({clientX:15,clientY:130});nodes.scene.onpointerup();nodes.scene.onwheel({preventDefault(){},deltaY:10});nodes.reset.onclick();nodes.points.checked=false;nodes.points.onchange();nodes.scene.onpointermove({offsetX:150,offsetY:150});assert(calls>1000);assert(!html.includes('__DATA__'));console.log('draw/rotate/zoom/reset/layer checks passed',calls,nodes.measures.textContent)
