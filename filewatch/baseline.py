"""Baseline database load/save (a simple, human-readable JSON file)."""

import json
import os
from datetime import datetime

from . import __version__


def save(snapshot, db_path, root):
    payload = {
        "tool": "filewatch",
        "version": __version__,
        "root": os.path.abspath(root),
        "created": datetime.now().isoformat(timespec="seconds"),
        "file_count": len(snapshot),
        "files": snapshot,
    }
    with open(db_path, "w") as fh:
        json.dump(payload, fh, indent=2, sort_keys=True)


def load(db_path):
    with open(db_path, "r") as fh:
        payload = json.load(fh)
    if payload.get("tool") != "filewatch" or "files" not in payload:
        raise ValueError(f"{db_path} is not a valid FileWatch baseline")
    return payload
