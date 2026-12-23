"""Localize one upright 9:16 video frame from the same camera mode as the map."""
from pathlib import Path
import argparse, json
import cv2 as cv
import numpy as np

class Locator:
    def __init__(self, folder):
        db=np.load(Path(folder)/'landmarks.npz',allow_pickle=False)
        self.X=db['xyz']
        self.cameras=db['cameras']
        self.index=cv.FlannBasedMatcher(dict(algorithm=1,trees=5),dict(checks=80))
        self.index.add([np.float32(db['desc'])])
        self.index.train()

    def locate(self,img,mode):
        if img is None or abs(img.shape[1]/img.shape[0]-432/768)>.002:
            raise ValueError('Expected upright 9:16 frame from the same lens and recording mode.')
        gray=cv.resize(img,(432,768),interpolation=cv.INTER_AREA)
        if gray.ndim==3: gray=cv.cvtColor(gray,cv.COLOR_BGR2GRAY)
        key,d=cv.SIFT_create(nfeatures=1800,contrastThreshold=.018,edgeThreshold=12).detectAndCompute(gray,None)
        if d is None:return dict(accepted=False,reason='no features')
        d=np.sqrt(d/(d.sum(axis=1,keepdims=True)+1e-9))*512
        keep={}
        for a,b in self.index.knnMatch(d,k=2):
            if a.distance<.78*b.distance and (a.trainIdx not in keep or keep[a.trainIdx].distance>a.distance):
                keep[a.trainIdx]=a
        if len(keep)<18:return dict(accepted=False,reason='too few matches',matches=len(keep))
        xy=np.float64([key[a.queryIdx].pt for a in keep.values()])+.5
        xyz=np.float64(self.X[list(keep)])
        f,cx,cy,k=self.cameras[0 if mode=='4k30' else 1]
        K=np.array([[f,0,cx],[0,f,cy],[0,0,1.]])
        dist=np.array([k,0.,0.,0.,0.])
        ok,r,t,ins=cv.solvePnPRansac(xyz,xy,K,dist,iterationsCount=2000,reprojectionError=3.,confidence=.999,flags=cv.SOLVEPNP_EPNP)
        if not ok or ins is None or len(ins)<18:return dict(accepted=False,reason='insufficient geometric support',matches=len(keep))
        ids=ins.ravel()
        r,t=cv.solvePnPRefineLM(xyz[ids],xy[ids],K,dist,r,t)
        projected=cv.projectPoints(xyz,r,t,K,dist)[0].reshape(-1,2)
        err=np.linalg.norm(projected-xy,axis=1)
        R=cv.Rodrigues(r)[0]
        good=(err<3)&((xyz@R.T+t.ravel())[:,2]>0)
        area=cv.contourArea(cv.convexHull(np.float32(xy[good])))/(432*768) if good.sum()>=3 else 0
        result=dict(accepted=bool(good.sum()>=18 and good.mean()>=.30 and area>=.05),matches=len(keep),inliers=int(good.sum()),coverage=round(area,3))
        if result['accepted']:
            result.update(xyz_est_m=(-R.T@t).ravel().round(4).tolist(),median_reproj_px=round(float(np.median(err[good])),3))
        else: result['reason']='weak or concentrated support'
        return result

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('image',type=Path)
    parser.add_argument('--mode',required=True,choices=['4k30','1080p60'])
    args=parser.parse_args()
    cv.setRNGSeed(24)
    img=cv.imdecode(np.fromfile(args.image,dtype=np.uint8),cv.IMREAD_GRAYSCALE)
    print(json.dumps(Locator(Path(__file__).resolve().parent).locate(img,args.mode),indent=2))
