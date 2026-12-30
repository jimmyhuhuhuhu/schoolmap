// No school photos or third-party packages required. Run with Node 20+.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const html = fs.readFileSync(path.resolve(__dirname, '../../docs/index.html'), 'utf8');
const scripts = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);
assert.equal(scripts.length, 3);
const [db, algorithm, ui] = scripts;
new vm.Script(ui);
new vm.Script(algorithm);
assert(!html.includes('__DB__') && !html.includes('file:///'));
const map = Uint8Array.from(Buffer.from(db, 'base64'));
assert.equal(new DataView(map.buffer).getUint32(4,true), 32111);
const engine = vm.runInNewContext(algorithm + '\n;({init,run,locate,match})',{Math,Float32Array,Float64Array,Number,Infinity});
engine.init(map.buffer);
const flat = new Uint8Array(128*192).fill(124);
assert(!engine.run(flat,128,192,410).ok);
const tiles = flat.map((_,i) => ((i%128>>5) ^ (Math.floor(i/128)>>5)) & 1 ? 240 : 12);
assert(!engine.run(tiles,128,192,410).ok);
function testPose(center, narrow=false) {
  const points = [];
  for(let i=0;i<54;i++){
    const u=(i%9-4)*(narrow?3:38),v=(Math.floor(i/9)-2.5)*(narrow?3:65);
    const z=3+(i*37%13)*.21;
    points.push({x:216+u,y:384+v,X:[center+z*u/410,z*v/410,z]});
  }
  for(let i=0;i<15;i++)points.push({x:i*12,y:120,X:[i,20,8]});
  return engine.locate(points,432,768,410);
}
const r=testPose(17.5);
assert(r.ok && r.inliers>=54 && Math.abs(r.x-17.5)<.01 && Math.abs(r.y)<.01);
assert.equal(testPose(17.5,true).reason,'weak');
assert.equal(testPose(60).reason,'outside');
assert(!engine.locate([],432,768,410).ok);
console.log('PASS: embedded map, syntax, blank, repetitive pattern, pose, concentrated, outside, empty.');
