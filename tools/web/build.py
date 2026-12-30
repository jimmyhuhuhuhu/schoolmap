"""Build a self-contained web page from the published V2 landmarks."""
from base64 import b64encode
from io import BytesIO
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def make_index():
    cv.setRNGSeed(24)
    cv.setNumThreads(3)
    with ZipFile(ROOT / "records/v2/ZERO-BEACON-V2-Map.zip") as archive:
        with np.load(BytesIO(archive.read("landmarks.npz")), allow_pickle=False) as data:
            xyz = data["xyz"]
            desc = data["desc"].astype("float32")
    if desc.shape != (len(xyz), 128) or not np.isfinite(xyz).all():
        raise ValueError("Unexpected landmark format")
    tree, ids, centers = [None], [], [np.zeros(128)]

    def grow(node, indices):
        if len(indices) <= 45:
            tree[node] = [len(ids), -len(indices)]
            ids.extend(indices)
            return
        k = min(12, max(3, len(indices) // 20))
        _, labels, values = cv.kmeans(desc[indices], k, None, (3, 10, 0.2), 1, cv.KMEANS_PP_CENTERS)
        first = len(tree)
        tree[node] = [first, k]
        tree.extend([None] * k)
        centers.extend(values)
        for j in range(k):
            grow(first + j, indices[labels.ravel() == j])

    grow(0, np.arange(len(desc)))
    assert len(ids) == len(desc)
    output = BytesIO()
    output.write(struct.pack("<II", len(tree), len(ids)))
    for array, dtype in [(tree, "<i4"), (np.rint(centers), "u1"),
                         (xyz[ids], "<f4"), (desc[ids], "u1")]:
        output.write(np.asarray(array, dtype=dtype).tobytes())
    return output.getvalue()


def build():
    html = (HERE / "view.html").read_text(encoding="utf8")
    icons = json.loads((HERE / "icons.json").read_text(encoding="utf8"))
    for name in ("vision", "map", "app"):
        html = html.replace("__" + name.upper() + "__", (HERE / (name + ".js")).read_text(encoding="utf8"))

    def svg(match):
        return f'<svg aria-hidden="true" class="ic" viewBox="0 0 24 24"><path d="{icons[match[1]]}"/></svg>'

    html = re.sub(r"~([a-z]+)~", svg, html)
    html = html.replace("__DB__", b64encode(make_index()).decode("ascii"))
    target = ROOT / "docs/index.html"
    target.write_bytes(html.encode("utf8"))
    print(f"Built {target.name} ({target.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
