"""Continuity checks for registered video cameras in a COLMAP reconstruction."""
from collections import Counter

import numpy as np


def view_transform(model):
    """Return origin and orthonormal x, y, up columns. Apply as (xyz - origin) @ basis."""
    cameras = [model.images[i] for i in sorted(model.reg_image_ids())]
    if not cameras:
        raise ValueError("Cannot estimate horizontal axes without registered cameras.")
    centers = np.stack([image.projection_center() for image in cameras])
    # The second world-to-camera rotation row is the image-down axis in world coordinates.
    ups = np.stack([-image.cam_from_world().rotation.matrix()[1] for image in cameras])
    up = np.median(ups, axis=0)
    if np.linalg.norm(up) < 1e-9:
        up = ups[0].copy()
    up /= np.linalg.norm(up)
    agree = ups @ up > np.cos(np.deg2rad(40))
    if np.any(agree):
        up = np.mean(ups[agree], axis=0)
        up /= np.linalg.norm(up)
    origin = np.median(centers, axis=0)
    centered = centers - origin
    flat = centered - np.outer(centered @ up, up)
    _, _, vt = np.linalg.svd(flat, full_matrices=False)
    x = vt[0] - (vt[0] @ up) * up
    if np.linalg.norm(x) < 1e-9:
        x = np.cross(up, np.eye(3)[np.argmin(np.abs(up))])
    x /= np.linalg.norm(x)
    if x[np.argmax(np.abs(x))] < 0:
        x = -x
    return origin, np.column_stack([x, np.cross(up, x), up])


def annotate(model, registration):
    """Preserve the input order. Each link refers to the previous sampled frame in its clip."""
    result = registration.copy()
    names = result["image"].to_numpy()
    times = result["time_s"].to_numpy(dtype=float)
    centers = {model.images[i].name: model.images[i].projection_center() for i in model.reg_image_ids()}
    registered = np.array([name in centers for name in names], dtype=bool)
    if "registered" in result:
        registered &= result["registered"].fillna(False).astype(bool).to_numpy()
    id_to_name = {i: model.images[i].name for i in model.reg_image_ids()}
    tracks = {name: set() for name in centers}
    for pid, point in model.points3D.items():
        for obs in point.track.elements:
            tracks[id_to_name[obs.image_id]].add(pid)

    size = len(result)
    shared = np.zeros(size, dtype=int)
    speed = np.full(size, np.nan)
    links = np.zeros(size, dtype=bool)
    segments = np.full(size, "", dtype=object)
    reasons = np.full(size, "unregistered", dtype=object)
    for clip, indices in result.groupby("clip", sort=False, observed=True).indices.items():
        order = indices[np.argsort(times[indices], kind="stable")]
        if registered[order[0]]:
            reasons[order[0]] = "start"
        for prev, pos in zip(order, order[1:]):
            if not registered[pos]:
                continue
            if not registered[prev]:
                reasons[pos] = "after_gap"
                continue
            first, second = names[prev], names[pos]
            shared[pos] = len(tracks[first] & tracks[second])
            dt = times[pos] - times[prev]
            if not np.isfinite(dt) or dt <= 0:
                reasons[pos] = "invalid_time"
                continue
            speed[pos] = np.linalg.norm(centers[second] - centers[first]) / dt
        finite = np.isfinite(speed[order])
        threshold = 5 * np.median(speed[order[finite]]) if finite.any() else 0.0
        prefix = {"cw": "A", "ccw": "B"}.get(clip, str(clip))
        count = 0
        for pos in order:
            if not registered[pos]:
                continue
            if np.isfinite(speed[pos]):
                thin = shared[pos] < 10
                jump = speed[pos] > threshold
                links[pos] = not (thin or jump)
                if thin and jump:
                    reasons[pos] = "low_overlap_and_speed_jump"
                elif thin:
                    reasons[pos] = "low_overlap"
                elif jump:
                    reasons[pos] = "speed_jump"
                else:
                    reasons[pos] = "linked"
            if not links[pos]:
                count += 1
            segments[pos] = f"{prefix}{count}"

    lengths = Counter(segments[registered])
    result["shared_prev"] = shared
    result["link_prev"] = links
    result["segment"] = segments
    result["reason"] = reasons
    result["isolated"] = np.array([bool(s) and lengths[s] == 1 for s in segments], dtype=bool)
    return result
