# FileWatch

A lightweight, **dependency-free** file integrity monitor written in pure Python.

FileWatch takes a cryptographic (SHA-256) baseline of a directory tree, then
detects anything that changes on later scans — files **added**, **modified**, or
**deleted**, plus **risky permission changes** like world-writable or
setuid/setgid bits. It's a small, readable take on the idea behind tools like
Tripwire and AIDE.

No `pip install`, no third-party packages. Python 3.7+ and you're set.

```
$ python -m filewatch check /etc --db etc-baseline.json

FileWatch 1.0.0 — checked 184 files against baseline of 183 (created 2026-06-24T10:16:43)

FileWatch — integrity report
root: /etc
================================================================
  3 change(s) — HIGH: 3
----------------------------------------------------------------
   HIGH  ~ app.conf
        modified: content changed (size 10 -> 10 bytes)
   HIGH  - bin/run.sh
        deleted: file present in baseline is now missing
   HIGH  ! evil.sh
        risky-permission: new file with risky permissions: world-writable (0o777)
```

## Why I built it

I'm working toward SOC analyst / junior pentesting roles. File integrity
monitoring is a fundamental detective control — if an attacker drops a webshell,
modifies a config, or deletes logs to cover their tracks, FIM is what catches it.
I wanted to build the core idea myself so I understand exactly how it works.

## How it works

1. **Baseline** — walk the tree, hash every file with SHA-256, and record size,
   permissions, and mtime to a readable JSON file.
2. **Check** — re-scan and diff against the baseline.
3. **Update** — accept the current state as the new baseline.

Comparison is content-first (SHA-256), so a file that's edited and then restored
to its original bytes correctly shows as unchanged.

## Features

- Detects **added / modified / deleted** files via SHA-256
- Flags **risky permissions** — world-writable, setuid, setgid
- **Severity-ranked** report with clear per-file detail
- **JSON export** for piping into other tooling
- **Non-zero exit code** on any high/critical change — drop it in cron or CI as a tripwire
- Sensible **default excludes** (`.git`, `__pycache__`, `*.pyc`, `.DS_Store`) plus custom `--exclude` globs
- **Zero dependencies** + a unit test suite

## Usage

```bash
# 1. Create a baseline
python -m filewatch baseline /etc --db etc-baseline.json

# 2. Later, check for changes
python -m filewatch check /etc --db etc-baseline.json

# Export findings + ignore extra paths
python -m filewatch check /var/www --db web.json --json changes.json --exclude "*/cache/*"

# Accept the current state as the new baseline
python -m filewatch update /etc --db etc-baseline.json
```

## Try it

```bash
bash demo.sh
```

The demo builds a throwaway directory, baselines it, tampers with it (modifies a
config, adds a world-writable script, deletes a file), and shows the detection.

## Running the tests

```bash
python -m unittest discover tests -v
```

## Project layout

```
filewatch/
├── filewatch/
│   ├── __main__.py   # CLI (baseline / check / update)
│   ├── scanner.py    # walk + SHA-256 hashing
│   ├── baseline.py   # JSON baseline load/save
│   ├── diff.py       # change detection + severity
│   └── report.py     # terminal + JSON output
├── tests/            # unittest suite
└── demo.sh           # end-to-end demo
```

## Roadmap

- Scheduled checks with change-history logging
- Email/webhook alerting on high-severity changes
- Optional faster hashing (BLAKE2) for very large trees
- YAML config for watch sets and per-path severity overrides

## License

MIT — see [LICENSE](LICENSE).
