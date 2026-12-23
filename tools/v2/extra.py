from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
s=Path('pairs.py').read_text()
exec(s.split('def retrieve')[0])
base=set()
for cp in clips:
 k=int(cp)
 a=sorted((Path('keys')/cp).glob('*.jpg'))
 times=[i[0] for i in json.loads(Path(f'qc{k}.json').read_text())]
 base.update(f'{k}/{round(t*1000):06d}' for t in times)
base.update(k for k in names if k[:4]=='9845' or (k[:4]=='9848' and int(k[5:])<78000))
pairs={(a,b) for a,b in pairs if names[a] not in base or names[b] not in base}
exec(s[s.index("print('candidates'"):s.index("with open('matches.pkl'")].replace("ThreadPoolExecutor(4)","ThreadPoolExecutor(2)"))
with open('extra.pkl','wb') as f:pickle.dump(allm,f)
print('new pairs',len(allm),time.ctime())
while not Path('matches.pkl').exists():time.sleep(2)
time.sleep(2)
allm.update(pickle.load(open('matches.pkl','rb')))
with open('joint.pkl','wb') as f:pickle.dump(allm,f)
print('total pairs',len(allm),time.ctime())
