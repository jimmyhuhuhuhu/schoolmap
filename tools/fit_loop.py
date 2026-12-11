"""Segment-wise similarity alignment for a rectangular route. The SfM model is read-only."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
import pycolmap
from school_qc import view_transform, annotate


def fit_loop(root, config, out):
    model = pycolmap.Reconstruction(str(root / "sparse"))
    table = annotate(model, pd.read_csv(root / "registration.csv"))
    origin, basis = view_transform(model)
    samples = table[table["clip"].eq(config["clip"])].sort_values("time_s").copy()
    samples.index = np.arange(1, len(samples)+1)
    indexes = {r.image: i for i, r in samples.iterrows() if r.registered and not r.isolated}
    by_id = {i: indexes[model.images[i].name] for i in model.reg_image_ids()
             if model.images[i].name in indexes}
    xyz = {j: (model.images[i].projection_center()-origin) @ basis for i, j in by_id.items()}
    runs = config["legs"]
    if len(runs) != 4 or any(a >= b or a not in xyz or b not in xyz for a,b in runs):
        raise ValueError("Four valid pairs of registered, supported corner frames are required.")
    lengths = [float(np.linalg.norm(xyz[b][:2]-xyz[a][:2])) for a,b in runs]
    width, depth = np.mean(lengths[::2]), np.mean(lengths[1::2])
    if min(lengths) < 1e-8:
        raise ValueError("Degenerate leg.")
    corners = np.array([[0.,0.],[width,0.],[width,depth],[0.,depth],[0.,0.]])
    transforms = []
    for k,(a,b) in enumerate(runs):
        u = xyz[b][:2]-xyz[a][:2]
        v = corners[k+1]-corners[k]
        angle = np.arctan2(v[1],v[0])-np.arctan2(u[1],u[0])
        scale = np.linalg.norm(v)/np.linalg.norm(u)
        c,s = np.cos(angle),np.sin(angle)
        matrix = scale*np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
        zref = np.median([xyz[j][2] for j in range(a,b+1) if j in xyz])
        offset = np.r_[corners[k],0.] - np.r_[xyz[a][:2],zref] @ matrix
        transforms.append(dict(leg=k+1, first=a, last=b, raw_span=lengths[k],
            raw_heading_deg=float(np.degrees(np.arctan2(u[1],u[0]))),
            scale=float(scale), matrix=matrix.tolist(), offset=offset.tolist()))
    def aligned(k, p):
        t = transforms[k]
        return p @ np.asarray(t["matrix"]) + t["offset"]
    positions=[]
    for k,(a,b) in enumerate(runs):
        for j in range(a,b+1):
            if j not in xyz:
                continue
            p = aligned(k,xyz[j])
            row = samples.loc[j]
            positions.append(dict(leg=k+1, frame=j, time_s=row.time_s, image=row.image,
                x=p[0], y=p[1], z=p[2], link_prev=bool(j>a and row.link_prev and j-1 in xyz)))
    cameras=pd.DataFrame(positions)
    cloud=[]
    for pid,point in model.points3D.items():
        if point.error>3 or len(point.track.elements)<3:
            continue
        obs = {by_id[t.image_id] for t in point.track.elements if t.image_id in by_id}
        if len(obs)<2:
            continue
        votes=[sum(a<=j<=b for j in obs) for a,b in runs]
        best=max(votes)
        if best<2 or votes.count(best)!=1:
            continue
        k=votes.index(best)
        q=aligned(k,(point.xyz-origin) @ basis)
        # Remove remote scenery from the corridor preview only. The raw model keeps every point.
        u=corners[k+1]-corners[k]
        closest=corners[k] + u*np.clip((q[:2]-corners[k]) @ u/(u@u),0.,1.)
        if np.linalg.norm(q[:2]-closest)>.48*depth or abs(q[2])>.45*depth:
            continue
        cloud.append((pid,k+1,*q,*point.color))
    data=pd.DataFrame(cloud,columns=["id","leg","x","y","z","r","g","b"])
    if len(data)==0 or len(data.leg.unique())!=4:
        raise ValueError("Insufficient support for four local point sets.")
    report=dict(method="Piecewise similarity from manually identified corner frames. Not global bundle adjustment.",
        units="relative", clip=config["clip"], origin=origin.tolist(), basis=basis.tolist(),
        length=float(width), width=float(depth), ratio=float(width/depth), transforms=transforms,
        distinct_cameras=int(cameras.image.nunique()), displayed_points=int(len(data)),
        scale_note="No metric measurements. A closed rectangle is a constraint, not a test outcome.")
    for k,(a,b) in enumerate(runs):
        assert np.allclose(aligned(k,xyz[a])[:2],corners[k])
        assert np.allclose(aligned(k,xyz[b])[:2],corners[k+1])
    out.mkdir(parents=True,exist_ok=True)
    cameras.to_csv(out/"cameras.csv",index=False)
    (out/"fit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    np.savez_compressed(out/"display_points.npz",xyz=data[["x","y","z"]].to_numpy(),
        rgb=data[["r","g","b"]].to_numpy(dtype=np.uint8),leg=data.leg.to_numpy(),ids=data.id.to_numpy())
    with (out/"corridor-aligned.ply").open("wb") as f:
        f.write(("ply\nformat binary_little_endian 1.0\ncomment RECTANGULAR PRIOR - SEGMENT ALIGNMENT - NOT METRIC\n"
                 f"element vertex {len(data)}\nproperty float x\nproperty float y\nproperty float z\n"
                 "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n").encode("ascii"))
        f.write(data[["x","y","z","r","g","b"]].to_records(index=False,
                column_dtypes={**dict.fromkeys("xyz","<f4"),**dict.fromkeys("rgb","u1")}).tobytes())
    print(json.dumps({k:v for k,v in report.items() if k not in ("basis","origin","transforms")}))
    print([(t['leg'],round(t['raw_span'],3),round(t['raw_heading_deg'],1),round(t['scale'],3)) for t in transforms])
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("model",type=Path)
    cli.add_argument("corners",type=Path)
    cli.add_argument("--out",type=Path,default=Path("aligned"))
    args=cli.parse_args()
    fit_loop(args.model,json.loads(args.corners.read_text(encoding="utf-8")),args.out)
