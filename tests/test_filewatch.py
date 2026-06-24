"""Unit tests for FileWatch. Run with: python -m unittest discover tests"""

import os
import tempfile
import unittest

from filewatch.scanner import snapshot
from filewatch.diff import compare, _is_risky_mode


class TempTree:
    """Context manager that builds a small temp directory tree."""
    def __init__(self, files):
        self.files = files
    def __enter__(self):
        self.dir = tempfile.mkdtemp()
        for rel, content in self.files.items():
            full = os.path.join(self.dir, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as fh:
                fh.write(content)
        return self.dir
    def __exit__(self, *exc):
        import shutil
        shutil.rmtree(self.dir, ignore_errors=True)


class TestScanner(unittest.TestCase):
    def test_snapshot_hashes_files(self):
        with TempTree({"a.txt": "hello", "sub/b.txt": "world"}) as d:
            snap = snapshot(d)
            self.assertIn("a.txt", snap)
            self.assertIn(os.path.join("sub", "b.txt"), snap)
            self.assertEqual(len(snap["a.txt"]["sha256"]), 64)

    def test_excludes_pycache(self):
        with TempTree({"keep.py": "x", "__pycache__/skip.pyc": "y"}) as d:
            snap = snapshot(d)
            self.assertIn("keep.py", snap)
            self.assertFalse(any("__pycache__" in p for p in snap))


class TestDiff(unittest.TestCase):
    def test_detects_added_deleted_modified(self):
        base = {"keep.txt": {"sha256": "aaa", "size": 3, "mode": "0o644", "mtime": 1},
                "gone.txt": {"sha256": "bbb", "size": 3, "mode": "0o644", "mtime": 1}}
        cur = {"keep.txt": {"sha256": "ccc", "size": 5, "mode": "0o644", "mtime": 2},
               "new.txt": {"sha256": "ddd", "size": 2, "mode": "0o644", "mtime": 2}}
        changes = compare(base, cur)
        types = {ch["type"] for ch in changes}
        self.assertEqual(types, {"modified", "deleted", "added"})

    def test_no_change_when_identical(self):
        snap = {"a": {"sha256": "x", "size": 1, "mode": "0o644", "mtime": 1}}
        self.assertEqual(compare(snap, dict(snap)), [])

    def test_risky_permission_flagged(self):
        base = {"f": {"sha256": "x", "size": 1, "mode": "0o644", "mtime": 1}}
        cur = {"f": {"sha256": "x", "size": 1, "mode": "0o777", "mtime": 1}}
        changes = compare(base, cur)
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["severity"], "high")
        self.assertIn("world-writable", changes[0]["detail"])

    def test_risky_mode_helper(self):
        self.assertIn("setuid", _is_risky_mode("0o4755"))
        self.assertIn("world-writable", _is_risky_mode("0o666"))
        self.assertIsNone(_is_risky_mode("0o644"))

    def test_end_to_end_with_real_files(self):
        with TempTree({"app.conf": "port=8080", "bin/run.sh": "echo hi"}) as d:
            base = snapshot(d)
            with open(os.path.join(d, "app.conf"), "w") as fh:
                fh.write("port=9090")        # modify
            with open(os.path.join(d, "evil.sh"), "w") as fh:
                fh.write("rm -rf /")          # add
            os.remove(os.path.join(d, "bin/run.sh"))  # delete
            changes = compare(base, snapshot(d))
            by_type = {ch["type"]: ch for ch in changes}
            self.assertIn("modified", by_type)
            self.assertIn("added", by_type)
            self.assertIn("deleted", by_type)


if __name__ == "__main__":
    unittest.main()
