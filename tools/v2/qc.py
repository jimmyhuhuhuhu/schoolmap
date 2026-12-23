from pathlib import Path
import sys,os,time,subprocess,numpy as np,cv2 as c, itertools,json
from concurrent.futures import ThreadPoolExecutor
root=Path('work')
c.setNumThreads(1)
probe=sys.argv[1]
def sample(k):
 d=root/'keys'/str(k)
 while not (root/f'k{k}.mov').exists():time.sleep(1)
 raw=subprocess.check_output([probe,'-v','error','-select_streams','v:0','-show_entries','packet=pts_time,flags','-of','csv=p=0',str(root/f'k{k}.mov')],text=True)
 pts=sorted((float(r.split(',')[0]),'K' in r) for r in raw.splitlines() if r)
 files=[(t,d/('%04d.jpg'%(i+1))) for i,(t,key) in enumerate(pts) if key]
 print(k,len(pts),len(files),files[-1],flush=True)
 for j in range(180):
  if (d/('%04d.jpg'%len(pts))).is_file():break
  time.sleep(1)
 assert len(files)==len((root/f'{k}.txt').read_text().splitlines())
 def feature(pair):
  t,path=pair
  img=c.imread(str(path),0)
  assert img.shape==(768,432),img.shape
  key,desc=c.SIFT_create(nfeatures=600,contrastThreshold=0.025).detectAndCompute(img,None)
  if desc is None: return t,np.empty((0,2),np.float32),np.empty((0,128),np.float32)
  return t,np.float32([x.pt for x in key]),np.sqrt(desc/(desc.sum(1,keepdims=True)+1e-8))
 strip=np.hstack([c.resize(c.imread(str(files[ix][1])),(99,176),interpolation=c.INTER_AREA) for ix in np.linspace(0,len(files)-1,13,dtype=int)])
 c.imwrite(str(root/f'strip{k}.jpg'),strip)
 with ThreadPoolExecutor(3) as ex: data=list(ex.map(feature,files))
 return data
def match(pair):
 a,b=pair
 if min(len(a[1]),len(b[1]))<12:return 0
 m=c.FlannBasedMatcher(dict(algorithm=1,trees=2),dict(checks=26)).knnMatch(a[2],b[2],k=2)
 good={}
 for u,v in m:
  if u.distance<0.76*v.distance and (u.trainIdx not in good or u.distance<good[u.trainIdx].distance):good[u.trainIdx]=u
 if len(good)<10:return 0
 p=a[1][[u.queryIdx for u in good.values()]]
 q=b[1][list(good)]
 F,mask=c.findFundamentalMat(p,q,c.USAC_MAGSAC,1.5,0.999,800)
 if F is None:return 0
 ok=mask.ravel().astype(bool)
 if min(c.contourArea(c.convexHull(h[ok])) for h in (p,q)) < 432*768*.04:return 0
 return int(ok.sum())
samples={}
for k in [9848,9847,9846,9845]:
 data=sample(k)
 samples[k]=data
 with ThreadPoolExecutor(3) as ex: scores=list(ex.map(match,zip(data,data[1:])))
 print(k,'median keypoints',np.median([len(f[1]) for f in data]),'inliers median',np.median(scores),'pairs with 20+',sum(s>=20 for s in scores),'/',len(scores),'weak',[round(data[j][0],1) for j,s in enumerate(scores) if s<20],flush=True)
 (root/f'qc{k}.json').write_text(json.dumps([(t,len(x),s) for (t,x,_),s in zip(data,scores+[None])]))
