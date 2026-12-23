import pycolmap as pc,numpy as np,os,json,sys,pickle,shutil,time
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
D=Path('map')
names=sorted(json.loads((D/'extended.json').read_text()))
source=max([a for a in (src/'models').iterdir() if (a/'images.bin').exists()],key=lambda d:pc.Reconstruction(str(d)).num_reg_images())
print('initial model',source,pc.Reconstruction(str(source)).num_reg_images(),flush=True)
dbpath=out/'features.db'
if not dbpath.exists():
 shutil.copyfile(src/'features.db',dbpath)
 with pc.Database.open(str(dbpath)) as db:
  ids={i.name[:-4]:i.image_id for i in db.read_all_images()}
  for n in names:
   if n in ids:continue
   j=1 if n[:4]<'9847' else 2
   im=pc.Image(name=n+'.jpg',camera_id=j)
   im.image_id=db.write_image(im)
   frame=pc.Frame(rig_id=j);frame.add_data_id(im.data_id)
   db.write_frame(frame)
   ids[n]=im.image_id
   with np.load(D/(n+'.npz')) as f:
    db.write_keypoints(im.image_id,f['xy']);db.write_descriptors(im.image_id,f['d'])
  print(db.num_images(),db.num_frames(),db.num_rigs())
  count=0
  for (a,b),(ij,F) in pickle.load(open('ordered.pkl','rb')).items():
   if a not in ids or b not in ids:continue
   geom=pc.TwoViewGeometry();geom.config=int(pc.TwoViewGeometryConfiguration.UNCALIBRATED)
   geom.F=F;geom.inlier_matches=ij
   db.write_matches(ids[a],ids[b],ij);db.write_two_view_geometry(ids[a],ids[b],geom);count+=1
  print('added',count,'pairs',time.ctime())
cfg=json.loads((src/'params.json').read_text())
cfg.update(min_num_matches=13, multiple_models=False,ba_local_max_num_iterations=12,ba_global_max_num_iterations=22,ba_global_function_tolerance=1e-5,ba_global_frames_ratio=1.7,ba_global_points_ratio=1.8,ba_global_max_refinements=2, snapshot_path=str((out/'snapshots').resolve()),snapshot_frames_freq=80)
cfg['mapper'].update(abs_pose_min_num_inliers=11,abs_pose_max_error=4.,abs_pose_min_inlier_ratio=.16,filter_max_reproj_error=2.6,max_reg_trials=4,ba_global_ignore_redundant_points3D=False)
cfg['triangulation']=dict(ignore_two_view_tracks=True,create_max_angle_error=2.,continue_max_angle_error=2.,merge_max_reproj_error=2.8,complete_max_reproj_error=2.8)
(out/'snapshots').mkdir(exist_ok=True)
(out/'models').mkdir(exist_ok=True)
(out/'params.json').write_text(json.dumps(cfg,indent=2))
opts=pc.IncrementalPipelineOptions(cfg)
models=pc.incremental_mapping(str(dbpath),str(D),str(out/'models'),opts,input_path=str(source))
for i,m in models.items():
 print(i,m.summary())
 if not (out/'models'/str(i)/'images.bin').exists():
  (out/'models'/str(i)).mkdir(exist_ok=True);m.write(str(out/'models'/str(i)))
print('finish',time.ctime())
