import os,sys,json,math,numpy as np
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
os.chdir(Path(__file__).resolve().parent)
base=Path(sys.argv[1]);dest=Path('../outputs');dest.mkdir(exist_ok=True)
data=np.load(base/'data.npz');metric=np.load(base/'metric.npz')
p=metric['pos'];cloud=metric['pts'];ts=data['tt'];g=data['g'];names=data['names'];tracks=data['tracks']
S=json.loads((base/'stats.json').read_text());M=json.loads((base/'scale.json').read_text())
totals=[i['total'] for i in S['clips'].values()]
mask=(data['obs']>=3)&(data['errors']<2)&(abs(cloud[:,0]-18.375)<22.5)&(abs(cloud[:,1]-5.73)<9.5)&(abs(cloud[:,2])<3.7)
points=np.round(cloud[mask],3);brightness=np.clip((data['color'][mask].mean(1)//64).astype(int),0,3)
a=dict(n=len(ts),total=sum(totals),totals=totals,err=S['mean_error_px'],count=len(cloud),edges=M['edge_lengths'],paths=[],cloud=[])
for x,b in zip(points,brightness):a['cloud']+=x.tolist()+[int(b)]
for i in range(4):
 path=[]
 for j in np.where(g==i)[0]:
  islinked=len(path)>0 and ts[j]-ts[j-1]<1.55 and tracks[j,j-1]>=5
  path.append([*p[j].round(3).tolist(),float(ts[j]),int(islinked)])
 a['paths'].append(path)
(dest/'ZERO-BEACON-3D.html').write_text(Path('viewer.tpl').read_text(encoding='utf8').replace('__DATA__',json.dumps(a,separators=(',',':'),allow_nan=False)),encoding='utf8')
print('in view',len(points),len(ts),totals)
# Exact XY chart. The reference box uses the measured centerline dimensions.
K=2;im=Image.new('RGB',(1560*K,960*K),'#f5f7f9');draw=ImageDraw.Draw(im)
def font(size,bold=False):return ImageFont.truetype('C:/Windows/Fonts/msjh'+('bd' if bold else '')+'.ttc',size*K)
def text(x,y,msg,sz=20,ink='#16334b',bold=False,anchor='lm'):
 draw.text((K*x,K*y),msg,fill=ink,font=font(sz,bold),anchor=anchor)
def line(pts,ink,width=1):draw.line([(int(x*K),int(y*K)) for x,y in pts],fill=ink,width=int(width*K))
def xy(x,y,*args):return (780+(x-18.375)*32,453-(y-5.73)*32)
def dot(x,y,r,color):draw.ellipse(((x-r)*K,(y-r)*K,(x+r)*K,(y+r)*K),fill=color)
text(66,50,'ZERO-BEACON    /    02     •     校園室內定位',20,'#17665f',True)
text(66,104,'走廊四圈相機軌跡',40,bold=True)
text(1490,60,f"{len(ts)} / {sum(totals)} 張影格已定位",25,bold=True,anchor='rm')
text(1490,104,f"{len(cloud):,} 個三維特徵點    ·    平均重投影誤差 {S['mean_error_px']:.2f} px",21,'#476677',anchor='rm')
draw.rounded_rectangle((60*K,150*K,1500*K,746*K),radius=16*K,fill='white',outline='#dfe6eb',width=2*K)
for x in range(0,41,5):line([xy(x,-2.4),xy(x,14)],'#e8edf0')
for y in range(0,14,5):line([xy(-3,y),xy(40,y)],'#e8edf0')
for row in points:
 X,Y=xy(*row)
 if 70<X<1490 and 160<Y<735:dot(X,Y,.95,'#c4d0d9')
for x,y,x2,y2 in [(0,0,36.75,0),(36.75,0,36.75,11.46),(0,11.46,36.75,11.46),(0,0,0,11.46)]:
 u=np.array(xy(x,y));v=np.array(xy(x2,y2));n=int(np.linalg.norm(u-v)/18)
 for j in range(n):line([u+(v-u)*j/n,u+(v-u)*(j+.59)/n],'#364857',2.6)
colors=['#0067ae','#ce511b','#723bac','#008469']
for i,path in enumerate(a['paths']):
 for j,row in enumerate(path):
  if row[4]:line([xy(*path[j-1]),xy(*row)],colors[i],2.3)
  dot(*xy(*row),3.2,colors[i])
 x=82+i*292
 line([(x,791),(x+42,791)],colors[i],4);dot(x+21,791,5,colors[i])
 text(x+54,791,f'{9845+i}   {len(path)} / {totals[i]}',21,bold=True)
for i in range(3):line([(1255+i*17,791),(1265+i*17,791)],'#364857',2.5)
text(1317,791,'實測參考框',21,bold=True)
for label,x,y in [('A',0,0),('B',36.75,0),('C',36.75,11.46),('D',0,11.46)]:
 X,Y=xy(x,y);text(X+(-28 if x==0 else 28),Y+(-31 if y else 31),label,24,bold=True,anchor='mm')
for label,x,y in [('AB　36.75 m（校準）',780,681),('CD　%.2f m'%a['edges'][2],780,221),('DA\n%.2f m'%a['edges'][3],123,450),('BC\n%.2f m'%a['edges'][1],1437,450)]:
 if '\n' in label:
  u,v=label.split('\n');text(x,y-17,u,21,bold=True,anchor='mm');text(x,y+14,v,21,bold=True,anchor='mm')
 else:text(x,y,label,22,bold=True,anchor='mm')
line([(700,431),(860,431)],'#415b6d',3)
for x in (700,860):line([(x,424),(x,438)],'#415b6d',3)
text(780,462,'5 m',19,anchor='mm')
text(66,857,'以直走段擬合的交點估計轉角，僅用 AB 設定比例。實測長邊 36.75 m、短邊 11.46 m。',23,bold=True)
text(66,904,'彩線為手機軌跡，灰點為篩選後的三維特徵點。缺幀或共視不足處斷開。邊長差異包含行走偏移，不能當作定位誤差。',21,'#476677')
im.resize((1560,960),Image.Resampling.LANCZOS).save(dest/'ZERO-BEACON-Plan.png')
im.resize((936,576),Image.Resampling.LANCZOS).save(base/'small.png')
