#!/bin/bash
# List the files that belong to ONE module of a repo, from its saved tree. The rules are in scope.py.
#   usage: modulefiles.sh owner/repo [module_dir]
#   output: first line "SCOPE<TAB><resolved dir>", then one path per line.
exec python3 -S -E "$(dirname "${BASH_SOURCE[0]}")/scope.py" "$1" "${2:-.}"
