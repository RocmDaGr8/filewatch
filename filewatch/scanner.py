"""Filesystem scanning: walk a tree and capture per-file metadata + hashes."""

import hashlib
import os
import stat
from fnmatch import fnmatch

# Always skip these — they churn constantly and aren't meaningful to monitor.
DEFAULT_EXCLUDES = ["*/.git/*", "*/__pycache__/*", "*.pyc", "*/.DS_Store"]

_CHUNK = 65536  # 64 KiB — hash large files without loading them fully into memory


def hash_file(path):
    """Return the SHA-256 hex digest of a file, streaming it in chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def _excluded(rel_path, excludes):
    # Match against a leading-slash form so patterns like */.git/* work on the
    # top level too.
    candidate = "/" + rel_path
    return any(fnmatch(candidate, pat) or fnmatch(rel_path, pat) for pat in excludes)


def snapshot(root, excludes=None):
    """Walk ``root`` and return a dict of relative_path -> metadata.

    Metadata: sha256, size (bytes), mode (octal string), mtime (epoch int).
    Paths are stored relative to ``root`` so a baseline stays valid even if the
    tree is moved.
    """
    excludes = DEFAULT_EXCLUDES if excludes is None else excludes
    root = os.path.abspath(root)
    files = {}

    for dirpath, dirnames, filenames in os.walk(root):
        # prune excluded directories in place so we don't descend into them
        dirnames[:] = [
            d for d in dirnames
            if not _excluded(os.path.relpath(os.path.join(dirpath, d), root), excludes)
        ]
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            if _excluded(rel, excludes):
                continue
            if not os.path.isfile(full) or os.path.islink(full):
                continue  # skip symlinks, sockets, devices, etc.
            try:
                st = os.stat(full)
                files[rel] = {
                    "sha256": hash_file(full),
                    "size": st.st_size,
                    "mode": oct(stat.S_IMODE(st.st_mode)),
                    "mtime": int(st.st_mtime),
                }
            except (OSError, PermissionError) as e:
                files[rel] = {"error": str(e)}

    return files
