"""Export a sparse COLMAP model as a self-contained, interactive point inspector."""

import argparse
import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np
import pycolmap


TEMPLATE = Path(__file__).with_name("viewer.html")


def model_paths(folder):
    folder = Path(folder)
    sparse = folder / "sparse" if (folder / "sparse").is_dir() else folder
    if not any((sparse / name).is_file() for name in ("points3D.bin", "points3D.txt")):
        raise ValueError("找不到 COLMAP 三維點，請選擇已解壓的模型目錄或 sparse 目錄。")
    root = sparse.parent if sparse.name == "sparse" else folder
    return sparse, root / "aligned" / "display_points.npz"


def raw_points(model):
    if model.num_points3D() == 0:
        raise ValueError("此模型沒有三維特徵點。")
    raw = {"ids": [], "xyz": [], "rgb": [], "observations": [], "error": []}
    for point_id, point in sorted(model.points3D.items(), key=lambda item: item[0]):
        if not np.isfinite(point.xyz).all():
            raise ValueError(f"特徵點 {point_id} 的原始座標無效。")
        # point3D_id is uint64 in COLMAP. A decimal string preserves every bit in JS.
        raw["ids"].append(str(point_id))
        raw["xyz"].append(point.xyz.tolist())
        raw["rgb"].append(point.color.tolist())
        raw["observations"].append(point.track.length())
        error = point.error
        raw["error"].append(error if math.isfinite(error) and error >= 0 else None)
    return raw


def check_transform(fit_file, raw_xyz, aligned_xyz, legs):
    # fit_loop saves q = ((p - origin) @ basis) @ matrix + offset for each leg.
    fit = json.loads(fit_file.read_text(encoding="utf-8"))
    base = (raw_xyz - np.asarray(fit["origin"])) @ np.asarray(fit["basis"])
    transforms = {entry["leg"]: entry for entry in fit["transforms"]}
    for leg in np.unique(legs):
        entry = transforms.get(int(leg))
        if entry is None:
            raise ValueError(f"對齊設定缺少路段 {leg}。")
        selected = legs == leg
        expected = base[selected] @ np.asarray(entry["matrix"]) + np.asarray(entry["offset"])
        if not np.allclose(expected, aligned_xyz[selected], atol=1e-7, rtol=1e-6):
            raise ValueError("對齊座標與原始模型或轉換參數不符，請使用同一次建圖的檔案。")


def aligned_points(file, raw):
    if not file.is_file():
        return None
    with np.load(file, allow_pickle=False) as data:
        ids, xyz, legs = data["ids"], data["xyz"], data["leg"]
    if ids.ndim != 1 or ids.dtype.kind not in "iu" or len(np.unique(ids)) != len(ids):
        raise ValueError("對齊特徵點 ID 必須是不重複的一維整數。")
    if xyz.shape != (len(ids), 3) or xyz.dtype.kind not in "fiu" or not np.isfinite(xyz).all():
        raise ValueError("對齊點雲需要逐點提供有效的 X、Y、Z 座標。")
    if legs.shape != ids.shape or legs.dtype.kind not in "iu" or not np.isin(legs, [1, 2, 3, 4]).all():
        raise ValueError("每個對齊特徵點需要一個 1 至 4 的路段編號。")
    if not len(ids):
        return None
    order = np.argsort(ids)
    ids = [str(int(point_id)) for point_id in ids[order]]
    xyz, legs = xyz[order], legs[order]
    raw_index = {point_id: index for index, point_id in enumerate(raw["ids"])}
    if any(point_id not in raw_index for point_id in ids):
        raise ValueError("對齊點雲含有原始模型中找不到的 ID，請檢查模型版本。")
    fit_file = file.with_name("fit.json")
    if fit_file.is_file():
        source = np.asarray([raw["xyz"][raw_index[point_id]] for point_id in ids])
        check_transform(fit_file, source, xyz, legs)
    return {"ids": ids, "xyz": xyz.tolist(), "leg": legs.tolist()}


def export_viewer(model_folder, output):
    output = Path(output).resolve()
    if output.suffix.lower() != ".html" or output == TEMPLATE.resolve():
        raise ValueError("請將輸出存成獨立的 .html 檔案。")
    sparse, aligned_file = model_paths(model_folder)
    template = TEMPLATE.read_text(encoding="utf-8")
    for marker in ("__POINT_PAYLOAD__", "__VIEWER_CSS__", "__VIEWER_JS__"):
        if template.count(marker) != 1:
            raise ValueError(f"檢視器範本缺少或重複出現 {marker}。")
    raw = raw_points(pycolmap.Reconstruction(str(sparse)))
    aligned = aligned_points(aligned_file, raw)
    fit_file = aligned_file.with_name("fit.json")
    if aligned and fit_file.is_file():
        basis = np.asarray(json.loads(fit_file.read_text(encoding="utf-8"))["basis"], dtype=float)
        if (basis.shape == (3, 3) and np.allclose(basis.T @ basis, np.eye(3), atol=1e-7)
                and np.isclose(np.linalg.det(basis), 1.0)):
            raw["viewBasis"] = basis.tolist()
    payload = json.dumps({"raw": raw, "aligned": aligned}, separators=(",", ":"), allow_nan=False)
    page = (template.replace("__VIEWER_CSS__", TEMPLATE.with_name("viewer.css").read_text(encoding="utf-8"))
            .replace("__VIEWER_JS__", TEMPLATE.with_name("viewer.js").read_text(encoding="utf-8"))
            .replace("__POINT_PAYLOAD__", payload))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".tmp", delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        temp_path.write_text(page, encoding="utf-8")
        os.replace(temp_path, output)
    finally:
        temp_path.unlink(missing_ok=True)
    return len(raw["ids"]), len(aligned["ids"]) if aligned else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="已解壓的模型根目錄或 sparse 目錄")
    parser.add_argument("--out", type=Path, required=True, help="離線 HTML 輸出檔")
    args = parser.parse_args()
    try:
        raw_count, aligned_count = export_viewer(args.model, args.out)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        parser.exit(1, f"匯出失敗。{exc}\n")
    print(f"{args.out}　原始點 {raw_count:,}　對齊點 {aligned_count:,}")
