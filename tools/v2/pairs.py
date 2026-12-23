from pathlib import Path
import numpy as np,cv2 as c,sys,json,os,time,itertools,collections,pickle
from concurrent.futures import ThreadPoolExecutor
os.chdir(Path(__file__).resolve().parent)
c.setNumThreads(1);c.setRNGSeed(208)
D=Path('map')
names=list(json.loads((D/'list.json').read_text()))
clips=sorted(set(x[:4] for x in names))
groups=[[i for i,k in enumerate(names) if k.startswith(cp)] for cp in clips]
print('loaded',list(map(len,groups)),time.ctime(),flush=True)
X=[];Dsc=[];sub=[]
for n in names:
 with np.load(D/(n+'.npz')) as f:
  X.append(f['xy']);d=np.float32(f['d']); Dsc.append(d)
  sub.append(d[np.linspace(0,len(d)-1,min(len(d),230),dtype=int)])
pairs=set()
for ids in groups:
 for j,i in enumerate(ids):
  for off in range(1,5):
   pairs.add(tuple(sorted((i,ids[(j+off)%len(ids)]))))
def retrieve(ab):
 a,b=ab
 idx=c.FlannBasedMatcher(dict(algorithm=1,trees=3),dict(checks=42));idx.add([sub[i] for i in b]);idx.train()
 result=set()
 for i in a:
  votes=np.zeros(len(b))
  for row in idx.knnMatch(sub[i],k=3):
   for r,m in enumerate(row):
    votes[m.imgIdx]+=1/((1+r)*(m.distance+25)**3)
  for j in votes.argsort()[-3:]:
   result.add(tuple(sorted((i,b[j]))))
 return result
with ThreadPoolExecutor(4) as pool:
 for r in pool.map(retrieve,itertools.permutations(groups,2)):pairs.update(r)
print('candidates',len(pairs),time.ctime(),flush=True)
by=collections.defaultdict(list)
for a,b in sorted(pairs):by[b].append(a)
def compute(t):
 b,src=t
 idx=c.FlannBasedMatcher(dict(algorithm=1,trees=2),dict(checks=22));idx.add([Dsc[b]]);idx.train()
 matches={}
 for a in src:
  same=names[a][:4]==names[b][:4]
  unique={}
  for m,n in idx.knnMatch(Dsc[a],k=2):
   if m.distance < (.795 if same else .78)*n.distance and (m.trainIdx not in unique or unique[m.trainIdx].distance>m.distance):unique[m.trainIdx]=m
  if len(unique)<14:continue
  ij=np.array([(m.queryIdx,m.trainIdx) for m in unique.values()],np.uint32)
  p=X[a][ij[:,0]];q=X[b][ij[:,1]]
  F,mask=c.findFundamentalMat(p,q,c.USAC_MAGSAC,1.6,.999,1000)
  if F is None: continue
  ok=mask.ravel().astype(bool)
  if ok.sum()<(13 if same else 18) or ok.mean()<(.31 if same else .40):continue
  if min(c.contourArea(c.convexHull(h[ok])) for h in (p,q)) < 432*768*(.022 if same else .04):continue
  matches[names[a],names[b]]=(ij[ok],F)
 return matches
allm={}
with ThreadPoolExecutor(4) as pool:
 for i,r in enumerate(pool.map(compute,by.items())):
  allm.update(r)
  if i%40==0:print(i,len(allm),time.ctime(),flush=True)
with open('matches.pkl','wb') as f:pickle.dump(allm,f)
print(collections.Counter((a[:4],b[:4]) for a,b in allm),time.ctime())
