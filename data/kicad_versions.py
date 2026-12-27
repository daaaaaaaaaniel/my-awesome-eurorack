#!/usr/bin/env python3
"""Adds the boards that are missing in data/kicad-versions.tsv: repo, board, the "(version N)" in the first line of the file.
The website needs it, because its viewer can't draw every KiCad version (site/build.py, kicad_version).

  python3 data/kicad_versions.py          add what is missing; a board without a copy on this computer is downloaded
  python3 data/kicad_versions.py --check  only say how many are missing; exit 1 if there are any

Which boards a module has comes from the results of the component program. Old lines stay as they are."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import component_results as results, repofile
TABLE = os.path.join(HERE, "kicad-versions.tsv")

def missing():
    """(repo, path) -> commit of every KiCad board that counts and has no line yet"""
    have = {tuple(l.split("\t")[:2]) for l in open(TABLE, encoding="utf-8")}; A = results.answers(); out = {}
    for i, L in results.documents().items():
        pins = dict(c.rsplit("@", 1) for c in results.parts(A[i]["commit"]))
        for d in L:
            repo, path = d["local_repo"], d["document"]; other = "/".join(path.split("/")[:2])
            if d["kind"] != "board" or d["used"] == "no" or not path.endswith(".kicad_pcb") or "!" in path: continue
            if other in pins and other != repo: repo, path = other, path[len(other) + 1:]      # git submodules (p29)
            if (repo, path) not in have: out[repo, path] = pins[repo]
    return out
def version(data):
    m = re.search(rb"\(version\s+(\d+)\)", data[:400]); return m.group(1).decode() if m else ""

def main(check):
    todo = missing(); print(f"boards without a line in kicad-versions.tsv: {len(todo)}")
    if check or not todo: return bool(todo)
    repofile.ready(); lines = [f"{r}\t{p}\t{version(repofile.get(r, sha, p))}\n" for (r, p), sha in sorted(todo.items())]
    text = open(TABLE, encoding="utf-8").read()
    with open(TABLE, "a", encoding="utf-8") as f: f.write("" if text.endswith("\n") else "\n"); f.write("".join(lines))
    print("added:", *lines, sep="\n  "); return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:] == ["--check"]))
