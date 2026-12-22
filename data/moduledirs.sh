#!/bin/bash
# Module directories of a repo ("<files> <dir>", most files first), or NO_TREE. The rules are in scope.py.
exec python3 -S -E "$(dirname "${BASH_SOURCE[0]}")/scope.py" --dirs "$1"
