"""Compare a baseline snapshot against the current filesystem state."""

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def _is_risky_mode(mode_str):
    """Flag world-writable or setuid/setgid permission bits."""
    try:
        mode = int(mode_str, 8)
    except (ValueError, TypeError):
        return None
    reasons = []
    if mode & 0o002:
        reasons.append("world-writable")
    if mode & 0o4000:
        reasons.append("setuid")
    if mode & 0o2000:
        reasons.append("setgid")
    return reasons or None


def compare(baseline_files, current_files):
    """Return a sorted list of change dicts.

    Each change: {severity, type, path, detail}.
      type ∈ {added, deleted, modified, permission-change, risky-permission, unreadable}
    """
    changes = []
    base_paths = set(baseline_files)
    cur_paths = set(current_files)

    # Deleted — could be log/tool tampering; treat as high.
    for path in base_paths - cur_paths:
        changes.append(_change("high", "deleted", path,
                               "file present in baseline is now missing"))

    # Added — new file that wasn't in the baseline.
    for path in cur_paths - base_paths:
        meta = current_files[path]
        risky = _is_risky_mode(meta.get("mode")) if "error" not in meta else None
        if risky:
            changes.append(_change("high", "risky-permission", path,
                                   f"new file with risky permissions: {', '.join(risky)} ({meta['mode']})"))
        else:
            changes.append(_change("medium", "added", path, "new file not in baseline"))

    # Common paths — compare content + permissions.
    for path in base_paths & cur_paths:
        b, c = baseline_files[path], current_files[path]

        if "error" in c:
            changes.append(_change("medium", "unreadable", path, f"could not read: {c['error']}"))
            continue
        if "error" in b:
            continue

        if b.get("sha256") != c.get("sha256"):
            changes.append(_change(
                "high", "modified", path,
                f"content changed (size {b.get('size')} -> {c.get('size')} bytes)"))

        if b.get("mode") != c.get("mode"):
            risky = _is_risky_mode(c.get("mode"))
            sev = "high" if risky else "medium"
            extra = f"; now {', '.join(risky)}" if risky else ""
            changes.append(_change(
                sev, "permission-change", path,
                f"permissions changed {b.get('mode')} -> {c.get('mode')}{extra}"))

    changes.sort(key=lambda ch: (SEVERITY_ORDER.get(ch["severity"], 9), ch["path"]))
    return changes


def _change(severity, type_, path, detail):
    return {"severity": severity, "type": type_, "path": path, "detail": detail}
