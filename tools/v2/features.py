from pathlib import Path
import numpy as np,cv2 as c,sys,json,os,time,shutil
from concurrent.futures import ThreadPoolExecutor
os.chdir(Path(__file__).resolve().parent)
c.setNumThreads(1)
D=Path('map');D.mkdir(exist_ok=True)
files=[]
for k in range(9845,9849):
 a=sorted((Path('keys')/str(k)).glob('*.jpg'))
 times=[i[0] for i in json.loads(Path(f'qc{k}.json').read_text())]
 pairs=list(zip(times,[a[0]]+a[1+len(a)-len(times):]))
 assert len(pairs)==len(times)
 if k==9845:
  pairs+=[((i+.5)/2,img) for i,img in enumerate(sorted(Path('frames/9845').glob('*.jpg'))) if 7<i/2<15 or 43<i/2<47 or i/2>83]
 for folder,start in {9845:[('dense45',52.9)],9848:[('dense',41.75)]}.get(k,[]):
  pairs.extend([(start+(i+.5)/4,img) for i,img in enumerate(sorted(Path(folder).glob('*.jpg')))])
 for folder in Path('.').glob('extra_'+str(k)+'_*'):
  start=float(folder.name.split('_')[-1])
  pairs.extend([(start+(i+.5)/4,img) for i,img in enumerate(sorted(folder.glob('*.jpg')))])
 prev=-1
 for t,img in sorted(pairs):
  if t-prev<.14:continue
  prev=t
  files.append((f'{k}/{round(t*1000):06d}',img,t))
def features(q):
 key,img,t=q
 fn=D/(key+'.jpg');fn.parent.mkdir(parents=True,exist_ok=True)
 if fn.with_suffix('.npz').exists():return
 if img.parent.parent.name=='frames':
  im=c.resize(c.imread(str(img)),(432,768),interpolation=c.INTER_AREA);c.imwrite(str(fn),im,[1,95])
 else:shutil.copyfile(img,fn)
 g=c.imread(str(fn),0)
 assert g.shape==(768,432)
 kp,ds=c.SIFT_create(nfeatures=1350,contrastThreshold=.018,edgeThreshold=12).detectAndCompute(g,None)
 loc=np.float32([p.pt for p in kp])+.5
 rs=np.sqrt(ds/(ds.sum(1,keepdims=True)+1e-9))
 np.savez(fn.with_suffix('.npz'),xy=loc,d=np.uint8(np.minimum(255,rs*512+.5)),s=np.float32([p.size for p in kp]))
if __name__=='__main__':
 print(len(files),flush=True)
 with ThreadPoolExecutor(4) as pool:
  for i,_ in enumerate(pool.map(features,files)):
   if i%40==0: print(i,time.ctime(),flush=True)
 (D/'list.json').write_text(json.dumps({key:t for key,img,t in files}))
 print('done')
