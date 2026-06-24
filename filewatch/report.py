"""Terminal + JSON reporting for FileWatch changes."""

import json
import sys
from collections import Counter

_COLORS = {"critical": "\033[97;41m", "high": "\033[91m", "medium": "\033[93m",
           "low": "\033[96m", "info": "\033[90m"}
_RESET, _BOLD, _DIM, _GREEN = "\033[0m", "\033[1m", "\033[2m", "\033[92m"

_TYPE_GLYPH = {
    "added": "+", "deleted": "-", "modified": "~",
    "permission-change": "p", "risky-permission": "!", "unreadable": "?",
}


def _c(text, color, on):
    return f"{color}{text}{_RESET}" if on else text


def print_report(changes, root, color=None):
    on = sys.stdout.isatty() if color is None else color
    print()
    print(_c(f"{_BOLD}FileWatch — integrity report{_RESET}", _BOLD, on))
    print(_c(f"root: {root}", _DIM, on))
    print("=" * 64)

    if not changes:
        print(_c("  No changes since baseline. ✔", _GREEN, on))
        print()
        return

    counts = Counter(ch["severity"] for ch in changes)
    summary = "  ".join(
        _c(f"{s.upper()}: {counts[s]}", _COLORS[s], on)
        for s in ("critical", "high", "medium", "low", "info") if counts.get(s))
    print(f"  {len(changes)} change(s) — {summary}")
    print("-" * 64)
    for ch in changes:
        glyph = _TYPE_GLYPH.get(ch["type"], "*")
        tag = _c(f" {ch['severity'].upper()} ", _COLORS[ch["severity"]], on)
        print(f"  {tag} {_c(glyph, _BOLD, on)} {ch['path']}")
        print(_c(f"        {ch['type']}: {ch['detail']}", _DIM, on))
    print()


def export_json(changes, root, path):
    payload = {
        "root": root,
        "total_changes": len(changes),
        "severity_counts": dict(Counter(ch["severity"] for ch in changes)),
        "changes": changes,
    }
    with open(path, "w") as fh:
        json.dump(payload, fh, indent=2)
    print(f"  → wrote {len(changes)} change(s) to {path}")
