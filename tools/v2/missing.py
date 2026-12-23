import pickle,json,numpy as np,sys
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
r=Path(sys.argv[1])
old=set(json.loads(Path('map/list.json').read_text()))
alln=sorted(json.loads(Path('map/extended.json').read_text()))
reg=set(np.load(r/'data.npz')['names'])
mm=pickle.load(open('joint.pkl','rb'))|pickle.load(open('supp.pkl','rb'))
for k in ('9845','9846','9847','9848'):
 subset=[s for s in alln if s.startswith(k)]
 def t(s):return round(int(s[5:])/1000,2)
 gaps=[];start=None
 for i,s in enumerate(subset+['end']):
  if s not in reg and s!='end':
   if start==None:start=i
  elif start!=None:
   gaps.append((t(subset[start]),t(subset[i-1]),i-start,sum(a in old for a in subset[start:i])))
   start=None
 print(k,len(set(subset)&reg),len(set(subset)&old&reg),gaps)
 cross=[]
 for (a,b),(ij,F) in mm.items():
  if a[:4]!=k or b[:4]!=k or (a in reg)==(b in reg):continue
  cross.append((t(a),t(b),len(ij)))
 print('transitions',sorted(cross,key=lambda x:-x[2])[:8])
print('original still registered',len(reg&old),'added',len(reg-old))
