from pathlib import Path
import pycolmap as pc, numpy as np, json, sys, os, itertools, collections,csv
os.chdir(Path(__file__).resolve().parent)
def inspect(path,target=None,verbose=0):
 rec=pc.Reconstruction(str(path))
 names=sorted(json.loads(Path('map/extended.json' if 'run2' in str(path) or 'run3' in str(path) else 'map/list.json').read_text()))
 ims=sorted([rec.images[k] for k in rec.reg_image_ids()],key=lambda m:m.name)
 clips=['9845','9846','9847','9848']
 keys=[im.name[:-4] for im in ims];idk={im.image_id:i for i,im in enumerate(ims)}
 tt=np.array([int(n[5:])/1000 for n in keys])
 group=np.array([clips.index(n[:4]) for n in keys])
 P=np.array([m.projection_center() for m in ims]);R=np.array([m.cam_from_world().rotation.matrix() for m in ims])
 up=np.median(-R[:,1],axis=0);up/=np.linalg.norm(up)
 center=np.median(P,axis=0)
 planar=P-center;planar-=np.outer(planar@up,up)
 x=np.linalg.eigh(planar.T@planar)[1][:,-1]
 if (P[-1]-P[0])@x<0:x=-x
 B=np.array([x,np.cross(up,x),up]).T
 pos=(P-center)@B;dirs=R[:,2]@B
 yaw=np.rad2deg(np.arctan2(dirs[:,1],dirs[:,0]))
 tracks=np.zeros((len(ims),len(ims)),int)
 shared=np.zeros((4,4),int);pts=[];colors=[];obs=[];pids=[];ers=[]
 for pid,pt in rec.points3D.items():
  ids=[idk[o.image_id] for o in pt.track.elements]
  if len(ids)<2:continue
  g=list(set(group[ids]))
  for a in g:
   for b in g:shared[a,b]+=1
  for a,b in itertools.combinations(ids,2):tracks[a,b]+=1;tracks[b,a]+=1
  pts.append(pt.xyz);colors.append(pt.color);obs.append(len(ids));pids.append(pid);ers.append(pt.error)
 pts=(np.array(pts)-center)@B
 stats={'images':len(ims),'points':rec.num_points3D(),'mean_error_px':round(rec.compute_mean_reprojection_error(),4),'common':shared.tolist(),'cameras':{k:c.params.tolist() for k,c in rec.cameras.items()},'clips':{}}
 print(str(path),stats,flush=True)
 print('span',np.ptp(pos,axis=0).round(3),'height sd',pos[:,2].std().round(3))
 for k,clip in enumerate(clips):
  ids=np.where(group==k)[0];q=pos[ids,:];t=tt[ids]
  stat={'total':sum(a.startswith(clip) for a in names),'registered':len(ids)}
  stats['clips'][clip]=stat
  if len(ids)<2:continue
  d=np.linalg.norm(np.diff(q,axis=0),axis=1);dt=np.diff(t)
  links=tracks[ids[:-1],ids[1:]]
  stat.update(first_s=t[0],last_s=t[-1],distance=float(d.sum()),end_gap=float(np.linalg.norm(q[0]-q[-1])),weak_links=int((links<5).sum()),end_shared=int(tracks[ids[0],ids[-1]]),max_gap_s=round(max(dt),3))
  print(clip,stat,'span',np.ptp(q,axis=0).round(3),'median speed',round(np.median(d/dt),4))
  if verbose:
   print('gaps',[(round(t[i],1),round(t[i+1],1),int(links[i])) for i in np.where((links<5)|(dt>1.5))[0]])
   print('t x y z yaw')
   for i in ids[::verbose]:print('%5.1f %7.2f %7.2f %6.2f %5.0f'%(tt[i],*pos[i],yaw[i]))
 if target:
  target.mkdir(exist_ok=True,parents=True)
  (target/'stats.json').write_text(json.dumps(stats,indent=2))
  np.savez(target/'data.npz',pos=pos,dirs=dirs,tt=tt,g=group,pts=pts,color=colors,obs=obs,pid=pids,errors=ers,tracks=tracks,B=B,center=center,names=keys)
 return stats
if __name__=='__main__':
 path=Path(sys.argv[1])
 if path.name=='snapshots':path=sorted(p for p in path.iterdir() if (p/'points3D.bin').exists())[-1]
 inspect(path,Path(sys.argv[2]) if len(sys.argv)>2 else None,int(sys.argv[3]) if len(sys.argv)>3 else 0)
