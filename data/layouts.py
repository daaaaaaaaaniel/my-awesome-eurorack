#!/usr/bin/env python3
"""Layouts for building a module without a circuit board: on stripboard, perfboard or a breadboard (d 2026-12-22, 2026-12-27).

  python3 data/layouts.py          modules of the table with such a file whose `layout` doesn't say so. Downloads nothing
  python3 data/layouts.py p625     only these modules

cards.py uses found() to draft the `layout` of new modules. It goes by the file names, and by what is inside a .diy file (DIY Layout
Creator names its board). Fritzing calls its breadboard drawing NAME_bb. So it finds candidates: open the file before you change the
table. It can't find a layout whose name says only 'PCB' (p579, p586), and it doesn't look outside the module's folder (p459, p1166).
People say perfboard and stripboard for each other. On stripboard, the drawing shows cuts in the copper (often an x), and the wires run
across the strips. A photo of a module on perfboard counts too, unless the design is a circuit board now (2026-12-27)."""
import csv, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import repofile
FILE = re.compile(r"\.(diy|pdf|png|jpe?g|svg|gif|webp|md)$", re.I)
BOARDS = (("stripboard", re.compile(r"strip[-_ +]?board|vero[-_ +]?board", re.I)), ("protoboard", re.compile(r"perf[-_ +]?board|proto[-_ +]?board", re.I)),
          ("breadboard", re.compile(r"bread[-_ +]?board|_bb\.\w+$", re.I)))
INSIDE = {"VeroBoard": "stripboard", "TriPadBoard": "stripboard", "PerfBoard": "protoboard", "Breadboard": "breadboard"}
NOT = re.compile(r"(^|/)[^/]*(panel|firmware|software|datasheet|librar|footprint)[^/]*(/|$)", re.I)   # a panel for a build on stripboard isn't its layout
def found(files, folder, read):
    """{'stripboard': [files], ...} for the files of a module. read(path) gives the bytes, or None if there is no copy"""
    out = {}
    for f in files:
        name = f if folder in ("", ".") else f[len(folder.rstrip("/")) + 1:]; last = name.split("/")[-1]
        if not FILE.search(last) or NOT.search(name): continue
        kinds = [k for k, rx in BOARDS if rx.search(last)]
        if last.lower().endswith(".diy"):
            inside = {INSIDE[b] for b in re.findall(r"boards\.(\w+)", (read(f) or b"").decode("utf-8", "replace")) if b in INSIDE}
            kinds = sorted(inside) or kinds
        for k in kinds: out.setdefault(k, []).append(f)
    return out

def main(ids):
    csv.field_size_limit(10**9); trees = {}; n = 0
    with open(os.path.join(HERE, "modules.tsv"), encoding="utf-8", newline="") as f: M = list(csv.DictReader(f, delimiter="\t"))
    def files(repo):
        p = os.path.join(HERE, "trees", repo.replace("/", "_") + ".txt")
        if repo not in trees: trees[repo] = open(p, encoding="utf-8", errors="surrogateescape").read().splitlines() if os.path.exists(p) else []
        return trees[repo]
    def reader(m):
        def read(p):
            try: return repofile.here(m["repo"], m["sha"], p)
            except repofile.Skipped: return None
        return read
    for m in M:
        if ids and m["id"] not in ids: continue
        d = m["module_dir"]; F = [f for f in files(m["repo"]) if d in ("", ".") or f.startswith(d.rstrip("/") + "/")]
        for k, L in found(F, d, reader(m)).items():
            if k not in m["layout"].lower(): n += 1; print(f"{m['id']}\t{m['module_name']}\tlayout: {m['layout'] or 'blank'}\t{k}?\t{' | '.join(L[:3])}")
    print(f"{n} to look at"); return 0
if __name__ == "__main__": sys.exit(main(set(sys.argv[1:])))
