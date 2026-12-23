"""Check the Git index before publishing a project milestone. Requires Python and Git."""

import argparse
import json
import posixpath
import re
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit


# Image diagrams exported to PNG are intentional public artifacts.
LOCAL_EXTENSIONS = set(".mp4 .mov .mkv .insv .avi .webm .m4v .mts .m2ts .jpg .jpeg .heic .heif .webp "
                       ".zip .bundle .db .sqlite .sqlite3 .ply .bin .npz .npy".split())
LOCAL_DIRS = set("images data queries map result results aligned test-frames _work .venv __pycache__ .ipynb_checkpoints".split())
LOCAL_FILES = {"zero-beacon-school-3d.html", "zero-beacon-feature-points.html", "preview.html"}
DEST = r'(?:<([^>]+)>|((?:[^()\s<>]|\([^()\s<>]*\))+))'
INLINE_LINK = re.compile(r'\]\(\s*' + DEST + r'(?:\s+["\'][^\n]*?["\'])?\s*\)')
REFERENCE = re.compile(r'^ {0,3}\[[^\]]+\]:\s*' + DEST)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def markdown_errors(path, text, targets):
    fence = ""
    for number, line in enumerate(text.splitlines(), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            token, rest = marker.groups()
            if not fence:
                fence = token
            elif token.startswith(fence) and not rest.strip():
                fence = ""
            continue
        if fence:
            continue
        line = re.sub(r"(`+).*?\1", "", line)
        for match in [*REFERENCE.finditer(line), *INLINE_LINK.finditer(line)]:
            href = next(group for group in match.groups() if group is not None)
            url = urlsplit(href)
            if not url.path or url.scheme or url.netloc:
                continue
            dest = unquote(url.path)
            location = dest.lstrip("/") if dest.startswith("/") else posixpath.join(str(path.parent), dest)
            if posixpath.normpath(location) not in targets:
                yield f"{path} (line {number}) points to a missing file or directory: {href}"


def notebook_errors(path, data):
    if not (isinstance(data, dict) and data.get("nbformat") == 4
            and isinstance(data.get("nbformat_minor"), int) and data["nbformat_minor"] >= 0
            and isinstance(data.get("cells"), list) and isinstance(data.get("metadata"), dict)):
        yield f"{path} has an invalid notebook structure"
        return
    for number, cell in enumerate(data["cells"], 1):
        where = f"{path} (cell {number})"
        if not isinstance(cell, dict) or cell.get("cell_type") not in ("code", "markdown", "raw"):
            yield f"{where} has an invalid cell type"
            continue
        if not isinstance(cell.get("metadata"), dict):
            yield f"{where} has invalid cell metadata"
        source = cell.get("source")
        if not (isinstance(source, str) or isinstance(source, list) and all(isinstance(x, str) for x in source)):
            yield f"{where} has invalid source text"
        if cell.get("attachments"):
            yield f"{where} contains embedded attachments"
        if cell["cell_type"] == "code" and cell.get("outputs") != []:
            yield f"{where} must have an empty outputs list"


def check_index(repo):
    # Read immutable blobs by object ID so the check sees exactly the staged files.
    entries = git(repo, "ls-files", "--stage", "-z").decode("utf-8").split("\0")
    objects = {}
    errors = []
    for entry in filter(None, entries):
        info, name = entry.split("\t", 1)
        _, oid, stage = info.split()
        if stage != "0":
            errors.append(f"{name} has an unresolved merge")
            continue
        objects[PurePosixPath(name)] = oid
    targets = {str(p) for p in objects}
    targets.update(str(parent) for path in objects for parent in path.parents)
    for path, oid in objects.items():
        name = path.name.lower()
        suffix = path.suffix.lower()
        # Only the reviewed V2 package is public. Other archives stay local.
        if (str(path) == "records/v2/ZERO-BEACON-V2-Map.zip"
                and oid == "2d59c0b36984f6469518cfc364f4b02c5e458e65"):
            continue
        if (suffix in LOCAL_EXTENSIONS or name in LOCAL_FILES or ".db-" in name or name == ".env" or name.startswith(".env.")
                or LOCAL_DIRS.intersection(p.lower() for p in path.parts[:-1])):
            errors.append(f"{path} belongs in the local project data")
            continue
        if suffix not in (".md", ".json", ".ipynb"):
            continue
        try:
            text = git(repo, "cat-file", "blob", oid).decode("utf-8-sig")
            if suffix == ".md":
                errors.extend(markdown_errors(path, text, targets))
            else:
                data = json.loads(text)
                if suffix == ".ipynb":
                    errors.extend(notebook_errors(path, data))
        except ValueError as exc:
            errors.append(f"{path} cannot be read: {exc}")
    return len(objects), errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Path inside the repository")
    args = parser.parse_args()
    root = git(args.repo, "rev-parse", "--show-toplevel").decode("utf-8").strip()
    count, problems = check_index(root)
    for problem in problems:
        print(problem)
    print(f"Checked {count} staged/tracked files. Found {len(problems)} problem(s).")
    raise SystemExit(bool(problems))
