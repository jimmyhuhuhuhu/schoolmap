import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "tools" / "point_viewer" / "export.py"
HUGE_ID = 2**53 + 1  # JavaScript Number cannot represent this COLMAP ID exactly.


class StandalonePage(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.in_payload = False
        self.payload_text = []
        self.external_resources = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.in_payload = attrs.get("id") == "point-data" and attrs.get("type") == "application/json"
        resource_attr = {"script": "src", "img": "src", "link": "href", "iframe": "src"}.get(tag)
        url = attrs.get(resource_attr)
        if url and not url.startswith(("data:", "#")):
            self.external_resources.append(url)

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_payload = False

    def handle_data(self, data):
        if self.in_payload:
            self.payload_text.append(data)


@unittest.skipUnless(importlib.util.find_spec("numpy") and importlib.util.find_spec("pycolmap"),
                     "Install the project requirements to exercise the COLMAP exporter.")
class PointViewerExportTests(unittest.TestCase):
    def setUp(self):
        import pycolmap

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.model = self.directory / "model"
        self.sparse = self.model / "sparse"
        self.sparse.mkdir(parents=True)
        self.html = self.directory / "points.html"
        # Read a tiny text model and write it back as a native COLMAP binary model.
        text_model = self.directory / "fixture"
        text_model.mkdir()
        pycolmap.Reconstruction().write_text(str(text_model))
        (text_model / "points3D.txt").write_text(
            f"{HUGE_ID} 7.75 2.25 3.5 4 5 6 0.125\n"
            "9 -3.125 0.5 -12 70 80 90 0.75\n", encoding="ascii"
        )
        pycolmap.Reconstruction(str(text_model)).write(str(self.sparse))

    def export(self, source):
        return subprocess.run([sys.executable, str(EXPORT), str(source), "--out", str(self.html)],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")

    def payload(self):
        page = StandalonePage(self.html.read_text(encoding="utf-8"))
        self.assertEqual(page.external_resources, [])
        return json.loads("".join(page.payload_text))

    def add_alignment(self, ids):
        import numpy as np

        aligned = self.model / "aligned"
        aligned.mkdir(exist_ok=True)
        np.savez(aligned / "display_points.npz", ids=np.array(ids, dtype=np.uint64),
                 xyz=np.array([[11.125, -0.75, 30.5], [91.25, 6.75, -0.125]]),
                 leg=np.array([4, 1]))

    def test_native_coordinates_and_reordered_alignment_use_exact_ids(self):
        self.add_alignment([HUGE_ID, 9])
        result = self.export(self.model)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = self.payload()
        raw = payload["raw"]
        self.assertEqual(raw["ids"], ["9", str(HUGE_ID)])
        self.assertEqual(raw["xyz"], [[-3.125, 0.5, -12], [7.75, 2.25, 3.5]])
        self.assertEqual(raw["rgb"], [[70, 80, 90], [4, 5, 6]])
        self.assertEqual(raw["error"], [0.75, 0.125])
        aligned = payload["aligned"]
        records = {pid: (xyz, leg) for pid, xyz, leg in zip(aligned["ids"], aligned["xyz"], aligned["leg"])}
        self.assertEqual(records, {str(HUGE_ID): ([11.125, -0.75, 30.5], 4), "9": ([91.25, 6.75, -0.125], 1)})

    def test_raw_only_and_invalid_alignment_preserve_existing_viewer(self):
        result = self.export(self.sparse)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIsNone(self.payload()["aligned"])
        original = self.html.read_bytes()
        for bad_ids in ([9, 9], [9, 10]):
            with self.subTest(ids=bad_ids):
                self.add_alignment(bad_ids)
                self.assertNotEqual(self.export(self.model).returncode, 0)
                self.assertEqual(self.html.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
