import os,sys,json,pathlib,pickle,time,collections
from pathlib import Path
import numpy as np,pycolmap as pc
os.chdir(Path(__file__).resolve().parent)
D=Path('map')
test='--test' in sys.argv
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
dbpath=out/'features.db'
names=sorted(json.loads((D/'list.json').read_text()))
if test:names=names[:4]
if not dbpath.exists():
 with pc.Database.open(str(dbpath)) as db:
  ids={};rigs={}
  for j in (1,2):
   cam=pc.Camera.create(j,pc.CameraModelId.SIMPLE_RADIAL,float(os.environ.get('FL',330 if j==1 else 350)),432,768)
   cam.has_prior_focal_length=True
   db.write_camera(cam,True)
   rig=pc.Rig();rig.add_ref_sensor(cam.sensor_id)
   rigs[j]=db.write_rig(rig)
  for n in names:
   j=1 if n[:4]<'9847' else 2
   im=pc.Image(name=n+'.jpg',camera_id=j)
   im.image_id=db.write_image(im)
   frame=pc.Frame(rig_id=rigs[j]);frame.add_data_id(im.data_id)
   db.write_frame(frame)
   ids[n]=im.image_id
   with np.load(D/(n+'.npz')) as f:
    db.write_keypoints(im.image_id,f['xy']);db.write_descriptors(im.image_id,f['d'])
  print('db',db.num_images(),db.num_frames(),db.num_rigs())
  mm=pickle.load(open(sys.argv[2],'rb')) if not test else {(names[0],names[1]):(np.uint32([[i,i] for i in range(20)]),np.eye(3))}
  count=0
  for (a,b),(ij,F) in mm.items():
   if a not in ids or b not in ids:continue
   if len(ij)<(14 if a[:4]==b[:4] else 21):continue
   geom=pc.TwoViewGeometry()
   geom.config=int(pc.TwoViewGeometryConfiguration.UNCALIBRATED)
   geom.F=F;geom.inlier_matches=ij
   db.write_matches(ids[a],ids[b],ij);db.write_two_view_geometry(ids[a],ids[b],geom);count+=1
  print('verified pairs',count,time.ctime())
if test:sys.exit()
cfg=dict(min_num_matches=14,min_model_size=8,num_threads=4,random_seed=54,multiple_models=True,max_num_models=8,
          ba_refine_extra_params=True,ba_refine_focal_length=True,ba_refine_principal_point=False,
          ba_local_max_num_iterations=9,ba_local_max_refinements=1,ba_local_function_tolerance=1e-4,
          ba_global_max_num_iterations=16,ba_global_max_refinements=1,ba_global_function_tolerance=1e-4,
          ba_global_frames_ratio=1.45,ba_global_points_ratio=1.55,ba_min_num_residuals_for_cpu_multi_threading=10000,
          min_focal_length_ratio=.31,max_focal_length_ratio=.85,max_extra_param=.22,
          mapper=dict(init_min_num_inliers=55,init_min_tri_angle=5.,abs_pose_min_num_inliers=17,abs_pose_min_inlier_ratio=.19,abs_pose_max_error=5.,ba_local_num_images=5,filter_max_reproj_error=2.8,ba_global_ignore_redundant_points3D=True),
          snapshot_path=str((out/'snapshots').resolve()),snapshot_frames_freq=60)
(out/'snapshots').mkdir(exist_ok=True)
(out/'models').mkdir(exist_ok=True)
(out/'params.json').write_text(json.dumps(cfg,indent=2))
opts=pc.IncrementalPipelineOptions(cfg)
print('starting',time.ctime())
models=pc.incremental_mapping(str(dbpath),str(D),str(out/'models'),opts)
for i,m in models.items():print(i,m.summary(),[x.params.tolist() for x in m.cameras.values()])
print('finish',time.ctime())
