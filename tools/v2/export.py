import pycolmap as pc, numpy as np,sys,shutil,os,json,csv,time,cv2 as cv
from pathlib import Path
from locate import Locator
os.chdir(Path(__file__).resolve().parent)
r=Path(sys.argv[2]);dst=r/'kit';dst.mkdir(exist_ok=True)
rec=pc.Reconstruction(sys.argv[1]);M=json.loads((r/'scale.json').read_text())
sim=pc.Sim3d(M['scale'],pc.Rotation3d(np.array(M['R'])),np.array(M['translation']))
rec.transform(sim)
sparse=dst/'sparse';sparse.mkdir(exist_ok=True)
rec.write(str(sparse));rec.export_PLY(str(dst/'corridor.ply'))
for fn in ['trajectory.csv','scale.json','stats.json']:shutil.copy(r/fn,dst/fn)
shutil.copy('map/extended.json',dst/'frames.json')
shutil.copy('locate.py',dst)
P=np.load(r/'metric.npz');D=np.load(r/'data.npz')
ims=sorted([rec.images[j] for j in rec.reg_image_ids()],key=lambda im:im.name)
assert np.max(abs(P['pos']-np.array([m.projection_center() for m in ims])))<1e-6
pid=D['pid'];xyz=P['pts']
assert np.max(abs(xyz[::20]-np.array([rec.points3D[int(j)].xyz for j in pid[::20]])))<1e-6
print('verified coordinates',rec.num_points3D(),len(ims),time.ctime())
by={im.image_id:[] for im in ims};sums=np.zeros((len(pid),128),np.float32)
for j,id in enumerate(pid):
 for e in rec.points3D[int(id)].track.elements:by[e.image_id].append((j,e.point2D_idx))
for im in ims:
 ij=np.array(by[im.image_id])
 if not len(ij):continue
 with np.load(Path('map')/(im.name[:-4]+'.npz')) as f:sums[ij[:,0]]+=f['d'][ij[:,1]]
den=np.linalg.norm(sums,axis=1)
mask=(den>0)&(D['obs']>=3)&(D['errors']<2.0)
desc=np.clip(np.rint(sums[mask]/den[mask,None]*512),0,255).astype(np.uint8)
np.savez_compressed(dst/'landmarks.npz',xyz=xyz[mask],pid=pid[mask],desc=desc,cameras=np.array([rec.cameras[i].params for i in [1,2]]))
print('index',len(desc),time.ctime())
cv.setNumThreads(2);cv.setRNGSeed(24)
loc=Locator(dst);tests={};frames=json.loads((dst/'frames.json').read_text())
for clip,indices in [('9845',[30,43,56,73]),('9846',[34,36,41,45]),('9847',[2,8,21,34])]:
 for i in indices:
  t=(i+.5)/2
  assert min(abs(t-z) for n,z in frames.items() if n.startswith(clip))>.36
  img=Path('half' if clip=='9847' else 'frames')/clip/('%04d.jpg'%(i+1))
  a=loc.locate(cv.imread(str(img),0),'4k30' if clip<'9847' else '1080p60')
  if a['accepted']:
   select=np.flatnonzero(D['g']==int(clip)-9845)
   tt=D['tt'][select];q=np.searchsorted(tt,t)
   if q>0 and q<len(tt) and tt[q]-tt[q-1]<1.6:
    e=(t-tt[q-1])/(tt[q]-tt[q-1]);pred=(1-e)*P['pos'][select[q-1]]+e*P['pos'][select[q]]
    a['vs_interpolation_m']=round(float(np.linalg.norm(np.array(a['xyz_est_m'])-pred)),3)
  tests[f'{clip}-{t}']=a
tests['blank']=loc.locate(np.full((768,432),127,np.uint8),'4k30')
(dst/'trials.json').write_text(json.dumps(tests,indent=2))
print('checks',[(k,v.get('inliers'),v.get('vs_interpolation_m')) for k,v in tests.items()])
print('accepted',sum(int(v['accepted']) for v in tests.values()),time.ctime())
