import os,pickle,json,sys,numpy as np
from pathlib import Path
from collections import Counter,defaultdict
os.chdir(Path(__file__).resolve().parent)
mm=pickle.load(open(sys.argv[1],'rb'))
names=sorted(json.loads(Path('map/list.json').read_text()))
def stamp(n):return float(n[5:])/1000
per=defaultdict(list)
for (a,b),(ij,F) in mm.items():
 per[a[:4],b[:4]].append((stamp(a),stamp(b),len(ij),F))
for pair,v in sorted(per.items()):
 print(pair, len(v),'strong',sum(1 for a,b,n,F in v if n>=40),'max',max(n for a,b,n,F in v))
 if pair[0]!=pair[1]:
  print(' best',[(round(a,1),round(b,1),n) for a,b,n,F in sorted(v,key=lambda r:-r[2])[:6]])
 else:
  ks=[k for k in names if k[:4]==pair[0]]
  print(' gaps',[(stamp(a),stamp(b)) for a,b in zip(ks,ks[1:]) if (a,b) not in mm])
  print(' loop',[(round(a,1),round(b,1),n) for a,b,n,F in v if b-a>60])
for group in [('9845','9846'),('9847','9848')]:
 Fs=[F for (a,b),(ij,F) in mm.items() if a[:4] in group and b[:4] in group and len(ij)>42]
 if len(Fs)<6:continue
 test=np.arange(320,901,10)
 K=np.array([[[f,0.,216],[0.,f,384],[0.,0.,1.]] for f in test])
 E=K[:,None].transpose(0,1,3,2)@np.array(Fs)[None]@K[:,None]
 s=np.linalg.svd(E,compute_uv=False)
 err=1-s[:,:,1]/s[:,:,0]
 sel=(err.min(0)<.02)&(np.ptp(err,axis=0)>.04)
 print('f check',group,len(Fs),sum(sel),test[np.argmin(np.median(err,axis=1))],np.percentile(test[err[:,sel].argmin(0)],[25,50,75]) if sel.any() else None)
