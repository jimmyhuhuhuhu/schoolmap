"""Render registered cameras and sparse geometry projected onto a camera-estimated horizontal plane."""
import os
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.lines import Line2D
from matplotlib import patheffects
import numpy as np
import pandas as pd
import pycolmap
from school_qc import annotate, view_transform


def locate_result(path):
    # Accept a mapping result or the enclosing run directory.
    locations = [path, path / "result", path / "map", path / "model", path / "mapping"]
    locations.extend(sorted(path.glob("*/result")))
    for parent in locations:
        if (parent / "sparse" / "images.bin").is_file() and (parent / "registration.csv").is_file():
            return parent
    raise FileNotFoundError(f"Cannot find sparse/images.bin and registration.csv under {path}")


def direction_marks(ax, route, color, route_span):
    # Only draw arrows within consecutive registered frames.
    lines = np.linalg.norm(np.diff(route, axis=0), axis=1)
    good = np.flatnonzero(np.isfinite(lines) & (lines > route_span * .002))
    if not len(good):
        return
    chosen = []
    fractions = (.22, .55, .82) if len(route) >= 40 else (.55,)
    for fraction in fractions:
        index = good[np.argmin(abs(good - fraction * (len(route)-1)))]
        if index in chosen or any(np.linalg.norm(route[index] - route[j]) < .06 * route_span for j in chosen):
            continue
        chosen.append(index)
        # Use a short marker in display points so nearby samples still show travel direction.
        a, b = route[index:index + 2]
        annotation = ax.annotate("", xy=b, xytext=a, arrowprops={
            "arrowstyle": "-|>", "color": color, "linewidth": 1.7,
            "shrinkA": 0, "shrinkB": 0, "mutation_scale": 13,
        }, zorder=7)
        annotation.arrow_patch.set_path_effects([patheffects.Stroke(linewidth=3.2, foreground="white"), patheffects.Normal()])


def draw_plan(run_dir, output):
    root = locate_result(Path(run_dir))
    model = pycolmap.Reconstruction(str(root / "sparse"))
    table = annotate(model, pd.read_csv(root / "registration.csv", encoding="utf-8-sig"))
    centers = {model.images[i].name: model.images[i].projection_center() for i in model.reg_image_ids()}
    origin, basis = view_transform(model)
    basis = basis[:, :2]
    camera_xy = (np.stack(list(centers.values())) - origin) @ basis
    lo, hi = camera_xy.min(axis=0), camera_xy.max(axis=0)
    route_span = float(max((hi - lo).max(), 1e-3))
    lower, upper = lo - .09 * route_span, hi + .09 * route_span

    font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "msjh.ttc"
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()
    else:
        plt.rcParams["font.family"] = ["Noto Sans CJK TC", "Noto Sans CJK JP", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(10, 6.1))
    fig.subplots_adjust(left=.085, right=.68, top=.80, bottom=.18)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#f7f8fa")

    xyz = [p.xyz for p in model.points3D.values() if len(p.track.elements) >= 3 and p.error <= 4]
    if xyz:
        xy = (np.asarray(xyz) - origin) @ basis
        xy = xy[np.all(np.isfinite(xy) & (xy >= lower) & (xy <= upper), axis=1)]
        if len(xy) > 40000:
            xy = xy[np.random.default_rng(42).choice(len(xy), 40000, replace=False)]
        ax.scatter(xy[:, 0], xy[:, 1], color="#657585", alpha=.23, s=1.1, linewidths=0, zorder=2)

    for clip, label, color, style, width, y in (
        ("cw", "A", "#bd5d1e", "-", 2.8, .775),
        ("ccw", "B", "#12639e", (0, (4, 2)), 2.15, .605),
    ):
        part = table[table["clip"] == clip].sort_values("time_s")
        if part.empty:
            continue
        valid = part[part["segment"].ne("")]
        runs = valid[~valid["isolated"]]
        for _, segment in runs.groupby("segment", sort=False):
            xyz = np.stack([centers[name] for name in segment["image"]])
            route = (xyz - origin) @ basis
            ax.plot(*route.T, color="white", linewidth=width + 2, alpha=.82, zorder=3)
            ax.plot(*route.T, color=color, linewidth=width, linestyle=style, alpha=.96, zorder=4)
            ax.scatter(*route.T, color=color, s=6, zorder=5, alpha=.93, linewidths=0)
            direction_marks(ax, route, color, route_span)
        isolated = valid[valid["isolated"]]
        for row in isolated.itertuples():
            x, v = (centers[row.image] - origin) @ basis
            ax.scatter(x, v, color="white", marker="x", s=76, linewidths=4.3, zorder=8)
            ax.scatter(x, v, color=color, marker="x", s=65, linewidths=2.2, zorder=9)
            if table["isolated"].sum() <= 5:
                align = "left" if x < .5 * (lower[0] + upper[0]) else "right"
                dx = 7 if align == "left" else -7
                dy = 12 if label == "A" else -12
                ax.annotate(f"{label}  {row.time_s:.1f} s", (x, v), xytext=(dx, dy),
                            textcoords="offset points", ha=align, va="center", color=color,
                            fontsize=8, zorder=10, bbox=dict(fc="white", ec="none", alpha=.9, pad=1.8))

        fig.add_artist(Line2D([.715, .76], [y+.008, y+.008], color=color, linestyle=style,
                              linewidth=width, transform=fig.transFigure))
        fig.text(.774, y, f"影片 {label}", color=color, fontsize=12, weight="bold")
        fig.text(.715, y-.055, f"已註冊 {len(valid)} / {len(part)} 張", color="#162f47", fontsize=11)
        fig.text(.715, y-.102, f"{runs['segment'].nunique()} 段連續路徑　{len(isolated)} 個孤立點",
                 color="#425368", fontsize=9)
    ax.set_xlim(lower[0], upper[0])
    ax.set_ylim(lower[1], upper[1])
    ax.set_aspect("equal", adjustable="box")
    ax.grid(color="#e2e6ea", linewidth=.6, zorder=0)
    ax.tick_params(colors="#526172", labelsize=8, width=.6)
    ax.set_xlabel("長軸方向（模型相對單位）", fontsize=9, color="#425368")
    ax.set_ylabel("橫向（模型相對單位）", fontsize=9, color="#425368")
    for spine in ax.spines.values():
        spine.set_color("#c8cfd5")
    fig.text(.085, .92, "走廊重建｜兩圈拍攝路徑", fontsize=18, color="#172e45", weight="bold")
    fig.text(.085, .862, "依相機朝上方向估計水平面，將相機位置和特徵點投影至平面。", fontsize=10, color="#526172")
    fig.text(.715, .414, "如何讀圖", fontsize=11, color="#172e45", weight="bold")
    fig.text(.715, .36, "灰點為重建特徵。箭頭依拍攝順序\n指向下一張，× 標示孤立位置。", va="top",
             fontsize=9, linespacing=1.65, color="#425368")
    fig.text(.715, .24, "線段中斷處的相機位置可能錯接。\n兩條路徑仍可能有相對偏移。", va="top",
             fontsize=9, linespacing=1.65, color="#425368")
    fig.text(.085, .052, "連線條件　相鄰影格均已註冊、共用至少 10 個 3D 點，且估計速度未超過該影片中位數的 5 倍。",
             fontsize=9, color="#526172")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return root


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: school_plan.py <run-or-result-directory> <output.png>")
    print(draw_plan(*sys.argv[1:]))
