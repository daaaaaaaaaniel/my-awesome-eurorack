#!/bin/bash
# Run a command in the Linux reference container with this checkout, the file store and the backup (read-only) connected:
#   docker/run.sh python3 data/rerun_rows.py --ids=p01,p217
# Needs colima running and the image built (see linux.Dockerfile). Folders: same settings and defaults as data/repofile.py.
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 -S -E "$R/data/repofile.py" --check || exit 3   # store or backup missing: say so here
{ read -r S; read -r B; } < <(python3 -S -E -c 'import sys; sys.path.insert(0, sys.argv[1]); import repofile as r; print(r.STORE or "none"); print(r.BACK or "none")' "$R/data")
[ -n "$S" ] && [ -n "$B" ] || { echo "docker/run.sh: could not read the settings from data/repofile.py" >&2; exit 1; }
m=(); s=none; b=none
[ "$S" != none ] && { m+=(-v "$S:/file-store"); s=/file-store; }
[ "$B" != none ] && { m+=(-v "$B:/backup:ro"); b=/backup; }
exec docker run --rm -i -v "$R":/repo -w /repo "${m[@]}" -e EURORACK_STORE=$s -e EURORACK_BACKUP=$b eurorack-linux "$@"
