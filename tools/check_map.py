"""Validate a COLMAP map and export continuity diagnostics without source imagery."""
import argparse
from pathlib import Path

import pandas as pd
import pycolmap
from school_plan import draw_plan, locate_result
from school_qc import annotate


def report(folder, out):
    root = locate_result(folder)
    model = pycolmap.Reconstruction(str(root / "sparse"))
    frames = pd.read_csv(root / "registration.csv", encoding="utf-8-sig")
    if frames["image"].duplicated().any() or not pd.api.types.is_bool_dtype(frames["registered"]):
        raise ValueError("Expected one row per image and boolean registration flags.")
    if set(frames.loc[frames.registered, "image"]) != {model.images[i].name for i in model.reg_image_ids()}:
        raise ValueError("Registration table does not match the COLMAP model.")
    table = annotate(model, frames)
    table["video"] = table["clip"].map({"cw": "A", "ccw": "B"})
    if table["video"].isna().any():
        raise ValueError("Expected clips cw and ccw.")
    table.sort_values(["video", "time_s"], inplace=True)
    table["frame"] = table.groupby("video").cumcount() + 1
    columns = ["video", "frame", "time_s", "registered", "shared_prev", "link_prev",
               "segment", "reason", "isolated"]
    out.mkdir(parents=True, exist_ok=True)
    table[columns].to_csv(out / "continuity.csv", index=False)
    draw_plan(root, out / "plan.png")
    print(table.groupby("video")[["registered", "link_prev", "isolated"]].sum())
    print("3D points", model.num_points3D())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("--out", type=Path, default=Path("review"))
    args = parser.parse_args()
    report(args.model, args.out)
