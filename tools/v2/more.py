from pathlib import Path
import os,time,json,pickle
os.chdir(Path(__file__).resolve().parent)
import features as feat
from concurrent.futures import ThreadPoolExecutor
D=Path('map')
original=json.loads((D/'list.json').read_text())
added={}
def add(k,t,path):
 if min(abs(z-t) for n,z in {**original,**added}.items() if n[:4]==k)<.17:return
 key=f'{k}/{round(t*1000):06d}'
 feat.features((key,path,t));added[key]=t
for k,bounds in [('9845',[(0,14),(39,54),(57,84)]),('9846',[(0,10),(12,16)])]:
 for i,img in enumerate(sorted((Path('frames')/k).glob('*.jpg'))):
  t=(i+.5)/2
  if any(a<t<b for a,b in bounds):add(k,t,img)
for folder in sorted(Path('.').glob('fill_*')):
 _,k,t0=folder.name.split('_')
 for i,img in enumerate(sorted(folder.glob('*.jpg'))[:-1]):
  add(k,float(t0)+(i+.5)/3,img)
allnames=dict(sorted((original|added).items()))
print('new frames',len(added),time.ctime(),flush=True)
(D/'extended.json').write_text(json.dumps(allnames))
s=Path('pairs.py').read_text().replace('list.json','extended.json')
exec(s.split('def retrieve')[0])
pairs={(a,b) for a,b in pairs if names[a] in added or names[b] in added}
if Path('supp.pkl').exists():
 previous=pickle.load(open('supp.pkl','rb'))
 cached={(names[a],names[b]):previous[names[a],names[b]] for a,b in pairs if (names[a],names[b]) in previous}
 pairs={(a,b) for a,b in pairs if (names[a],names[b]) not in cached}
else:cached={}
exec(s[s.index("print('candidates'"):s.index("with open('matches.pkl'")].replace('ThreadPoolExecutor(4)','ThreadPoolExecutor(3)'))
cached.update(allm)
pickle.dump(cached,open('ordered.pkl','wb'))
print('total new pairs',len(cached),time.ctime())
