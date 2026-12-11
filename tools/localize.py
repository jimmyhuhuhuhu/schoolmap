"""Local SIFT/absolute pose check for one map and the same camera mode used to build it."""
from collections import defaultdict
from pathlib import Path
from time import perf_counter
import argparse
import json

import cv2
import numpy as np
import pycolmap as pc


def make_bank(model, database, dest):
    """Index the native COLMAP SIFT observations of reliable 3D landmarks."""
    by_image = defaultdict(list)
    for pid, point in sorted(model.points3D.items()):
        obs = sorted((s.image_id, s.point2D_idx) for s in point.track.elements)
        if len(obs) < 3 or not np.isfinite(point.xyz).all() or point.error > 3:
            continue
        for j in np.linspace(0, len(obs)-1, min(3, len(obs)), dtype=int):
            image_id, idx = obs[j]
            by_image[image_id].append((idx, pid))
    features, ids = [], []
    with pc.Database.open(str(database)) as db:
        for i, pairs in sorted(by_image.items()):
            if db.read_image(i).name != model.images[i].name:
                raise ValueError("Model and feature database do not match.")
            indices, pids = np.asarray(pairs, dtype=np.int64).T
            features.append(db.read_descriptors(i)[indices])
            ids.extend(pids)
    if len(ids) < 30:
        raise ValueError("Too few landmark observations.")
    np.savez_compressed(dest, descriptors=np.vstack(features), landmark_ids=np.asarray(ids))


class Localizer:
    def __init__(self, model, bank):
        self.model = model
        self.cameras = {}
        self.sources = {}
        for i in model.reg_image_ids():
            im = model.images[i]
            self.cameras[im.name.split("/")[0]] = model.cameras[im.camera_id]
        with np.load(bank, allow_pickle=False) as data:
            self.ids = data["landmark_ids"]
            desc = data["descriptors"].astype(np.float32) / 512.
        if len(self.ids) != len(desc) or not set(self.ids).issubset(model.points3D.keys()):
            raise ValueError("Use the landmark index supplied with this reconstruction.")
        cv2.setNumThreads(2)
        cv2.setRNGSeed(73)
        self.matcher = cv2.FlannBasedMatcher(dict(algorithm=1, trees=4), dict(checks=64))
        self.matcher.add([desc])
        self.matcher.train()
        self.sift = pc.Sift(pc.FeatureExtractionOptions(dict(num_threads=2, max_image_size=1280,
                          sift=dict(max_num_features=2800))), pc.Device.cpu)

    def locate(self, path, clip):
        start = perf_counter()
        camera = self.cameras[clip]
        report = dict(accepted=False, matches=0, inliers=0, inlier_ratio=0., hull_fraction=0.,
                      x=None, y=None, z=None)
        def finish(reason):
            return {**report, "reason": reason, "seconds": round(perf_counter()-start, 4)}
        raw = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if raw is None:
            return finish("invalid_image")
        height, width = raw.shape
        if abs(width / height - camera.width / camera.height) > .005:
            return finish("aspect_mismatch")
        w = min(width, 1280)
        h = round(height * w / width)
        small = cv2.resize(raw, (w,h), interpolation=cv2.INTER_AREA)
        xy, features = self.sift.extract(small)
        if len(features) < 24:
            return finish("too_few_features")
        pairs = {}
        for group in self.matcher.knnMatch(np.ascontiguousarray(features), k=5):
            if len(group) < 2:
                continue
            best = group[0]
            pid = int(self.ids[best.trainIdx])
            other = next((m for m in group[1:] if self.ids[m.trainIdx] != pid), None)
            if other is None or best.distance >= .82 * other.distance:
                continue
            if pid not in pairs or best.distance < pairs[pid].distance:
                pairs[pid] = best
        report["matches"] = len(pairs)
        if len(pairs) < 24:
            return finish("too_few_matches")
        uv = xy[[m.queryIdx for m in pairs.values()], :2].astype(np.float64)
        uv *= [camera.width/w, camera.height/h]
        xyz = np.stack([self.model.points3D[pid].xyz for pid in pairs])
        pose = pc.estimate_and_refine_absolute_pose(uv, xyz, camera,
            estimation_options=dict(ransac=dict(max_error=6., min_inlier_ratio=.1,
                                                  max_num_trials=5000, random_seed=19)))
        if pose is None:
            return finish("no_pose")
        mask = np.asarray(pose["inlier_mask"], bool)
        n = int(mask.sum())
        area = cv2.contourArea(cv2.convexHull(uv[mask].astype(np.float32))) if n >= 3 else 0.
        fraction = area / (camera.width*camera.height)
        report.update(inliers=n, inlier_ratio=round(float(mask.mean()),4), hull_fraction=round(fraction,4))
        if n < 24 or mask.mean() < .20 or fraction < .035:
            return finish("weak_geometry")
        center = pose["cam_from_world"].inverse().translation
        if not np.isfinite(center).all():
            return finish("invalid_pose")
        report.update(accepted=True, x=float(center[0]), y=float(center[1]), z=float(center[2]))
        return finish("accepted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="Directory containing sparse/ and landmarks.npz")
    parser.add_argument("image", type=Path, help="Photo in the same lens mode and aspect ratio as the chosen video")
    parser.add_argument("--camera", choices=["A", "B"], required=True)
    parser.add_argument("--build-from", type=Path, help="Optionally prepare landmarks.npz from original COLMAP database")
    args = parser.parse_args()
    rec = pc.Reconstruction(str(args.model / "sparse"))
    bank = args.model / "landmarks.npz"
    if args.build_from:
        make_bank(rec, args.build_from, bank)
    localizer = Localizer(rec, bank)
    print(json.dumps(localizer.locate(args.image, {"A":"cw", "B":"ccw"}[args.camera]), indent=2))
