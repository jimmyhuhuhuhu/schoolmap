import numpy as np,os,sys,pickle,json
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
from collections import defaultdict
def links(mm,ns):
 adj=defaultdict(dict)
 for (a,b),(ij,F) in mm.items():
  if len(ij)<(14 if a[:4]==b[:4] else 21):continue
  adj[a][b]=set(ij[:,0]);adj[b][a]=set(ij[:,1])
 for clip in sorted(set(n[:4] for n in ns)):
  names=[x for x in ns if x[:4]==clip]
  def t(x):return int(x[5:])/1000
  q=[]
  for i,a in enumerate(names):
   left=set();right=set()
   for b,u in adj[a].items():
    if b[:4]!=clip:continue
    dt=(t(b)-t(a)+40)%(t(names[-1])+.4)-40
    (left if dt<0 else right).update(u)
   q.append((round(t(a),1),len(left&right)))
  print(clip,'3-view<27:',[r for r in q if r[1]<27],flush=True)
if __name__=='__main__':links(pickle.load(open('joint.pkl','rb')),sorted(json.loads(Path('map/list.json').read_text())))
