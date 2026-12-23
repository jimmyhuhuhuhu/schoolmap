import numpy as np,os,sys,json,csv
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
folder=Path(sys.argv[1])
data=np.load(folder/'data.npz')
pos=data['pos'].copy();g=data['g'];t=data['tt'];tracks=data['tracks'];names=data['names']
L,W=36.75,11.46
refs=np.array([[0,0],[L,0],[L,W],[0,W]])
# Mid-sections, avoiding the rounded corner turns. A to B on the 9848 first straight.
windows=[[(59,82),(47,52),(16,41),(2,8)],
         [(60,83),(43,50),(15,35),(2,8)],
         [(3,29),(35,42),(49,76),(83,89)],
         [(2,28),(35,41),(48,75),(82,89)]]
def fit(Q,weight):
 w=weight.copy()
 for i in range(6):
  z=np.average(Q,axis=0,weights=w);delta=Q-z
  n=np.linalg.eigh((delta.T*w)@delta)[1][:,0]
  err=abs(delta@n);w=weight*np.minimum(1,.075/(err+1e-9))
 return np.r_[n,-n@z]
def corners(lines):
 return np.array([np.linalg.solve(lines[[a-1,a],:2],-lines[[a-1,a],2]) for a in range(4)])
def sides(P):return np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=1)
def degrees(P):
 u=P-np.roll(P,1,axis=0);u=u/np.linalg.norm(u,axis=1)[:,None]
 return np.rad2deg(np.arccos(np.clip(-np.sum(u*np.roll(u,-1,axis=0),axis=1),-1,1)))
lines=[];used=[];individual=[[] for _ in range(4)]
for j in range(4):
 points=[];weights=[];which=[]
 for i in range(4):
  a,b=windows[i][j];ids=np.where((g==i)&(t>=a)&(t<=b))[0]
  if len(ids)<4 or np.ptp(t[ids])<(b-a)*.52:continue
  Q=pos[ids,:2]; w=np.minimum(1,np.gradient(t[ids]));w/=w.sum()
  line=fit(Q,w);individual[i].append(line)
  if np.ptp(Q,axis=0)[j%2]<.8*np.ptp(Q,axis=0)[1-j%2]:continue
  points.extend(Q);weights.extend(w);which.append(i)
 if not len(points):raise ValueError('missing edge '+str(j))
 lines.append(fit(np.array(points),np.array(weights)));used.append(which)
P=corners(np.array(lines))
u=P[1]-P[0];scale=L/np.linalg.norm(u);u/=np.linalg.norm(u)
B=np.array([[u[0],-u[1],0],[u[1],u[0],0],[0,0,1]])
center=np.r_[P[0],np.median(pos[:,2])]
def xf(Q):return ((Q-center)@B)*scale
xy=(P-P[0])@B[:2,:2]*scale
poses=xf(pos);cloud=xf(data['pts']);dirs=data['dirs']@B
unit=data['B']@B
translation=(-data['center']@unit-center@B)*scale
lengths=sides(xy);angles=degrees(xy)
results=dict(scale=scale,R=unit.T.tolist(),translation=translation.tolist(),corners=xy.tolist(),edge_lengths=lengths.tolist(),angles=angles.tolist(),contributors=used,windows=windows,individual={})
print('Scale',scale,'corner estimates',xy.round(3),'length',lengths.round(3),'angles',angles.round(2),'contributors',used)
for i,ln in enumerate(individual):
 ids=np.flatnonzero(g==i);q=poses[ids];ts=t[ids]
 if len(q)<2: continue
 d=np.linalg.norm(np.diff(q,axis=0),axis=1);delta=np.diff(ts);speed=d/delta
 weak=tracks[ids[:-1],ids[1:]]<5
 print('clip',9845+i,'max speed',round(max(speed),2),'median',round(np.median(speed),2),'gap',round(np.linalg.norm(q[0]-q[-1]),2),'range',q.min(0).round(2),q.max(0).round(2))
 print('weak/fast links',[(round(float(ts[k]),2),round(float(ts[k+1]),2),round(float(d[k]),1)) for k in np.where((speed>2.5)|weak|(delta>1.55))[0]])
 if len(ln)==4:
  C=corners(np.array(ln));V=(C-P[0])@B[:2,:2]*scale
  results['individual'][str(9845+i)]=V.tolist()
  print(' individual',sides(V).round(2),degrees(V).round(2))
np.savez(folder/'metric.npz',pos=poses,pts=cloud,dirs=dirs,corners=xy)
(folder/'scale.json').write_text(json.dumps(results,indent=2))
with open(folder/'trajectory.csv','w',encoding='utf-8-sig',newline='') as f:
 out=csv.writer(f);out.writerow(['clip','time_s','x_est_m','y_est_m','z_rel_est_m','view_x','view_y','view_z','shared_with_previous'])
 for j,key in enumerate(names):
  out.writerow([key[:4],t[j],*np.round(poses[j],5),*np.round(dirs[j],6),tracks[j-1,j] if j>0 and g[j-1]==g[j] else ''])
