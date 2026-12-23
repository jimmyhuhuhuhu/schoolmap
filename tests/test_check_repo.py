import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "maintenance"))
from check_repo import check_index, git


class CheckIndexTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        git(self.repo, "init", "--quiet")

    def stage(self, name, body):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        git(self.repo, "add", "--force", "--", name)
        return path

    def test_links_follow_staged_tree(self):
        readme = self.stage("README.md", "[docs](docs/) ![figure](docs/figure%201.png)\n"
                            "[ref]: <docs/figure 1.png>\n")
        self.stage("docs/figure 1.png", "")
        readme.write_text("[absent](absent.md)", encoding="utf-8")
        self.assertEqual(check_index(self.repo), (2, []))
        git(self.repo, "add", "README.md")
        self.assertIn("absent.md", " ".join(check_index(self.repo)[1]))

    def test_different_archive_at_release_path_is_rejected(self):
        self.stage("records/v2/ZERO-BEACON-V2-Map.zip", "unreviewed")
        self.assertIn("belongs in the local project data", " ".join(check_index(self.repo)[1]))

    def test_public_data_checks(self):
        self.stage("docs/README.md", "![missing](missing.png)\n")
        self.stage("private.NPZ", "")
        self.stage("broken.json", "{")
        notebook = {"nbformat": 4, "nbformat_minor": 5, "metadata": {},
                    "cells": [{"cell_type": "code", "source": "", "metadata": {},
                               "execution_count": 1, "outputs": [{"output_type": "stream"}]}]}
        self.stage("executed.ipynb", json.dumps(notebook))
        self.stage("malformed.ipynb", "[]")
        count, errors = check_index(self.repo)
        self.assertEqual(count, 5)
        for term in ("missing.png", "private.NPZ", "broken.json", "outputs", "invalid notebook"):
            self.assertIn(term, "\n".join(errors))


if __name__ == "__main__":
    unittest.main()
