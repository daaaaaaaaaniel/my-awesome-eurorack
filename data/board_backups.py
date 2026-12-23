#!/usr/bin/env python3
"""Which files of a module are backup copies of a board, and what the evidence says about them (components.sh; tests: board_backups_test.py).

d's rule (2026-09-28): a backup copy is left out only when the board it backs up is in the module; a backup that is the only copy counts.
Only files under a folder named *backup* are looked at, so a maker's dated release elsewhere is never set aside. There a file is a copy when
  - a file of the same name is in the module outside every backup folder (KiCAD9-BACKUP/core/vco-core.kicad_pcb), or
  - it is a zip named PROJECT + date and time, and PROJECT.kicad_pcb is in the module outside every backup folder (d 2026-12-22). Two programs
    write such zips: KiCad (LFO-backups/LFO-2022-04-10_141012.zip) and the JLCPCB plugin 'Fabrication Toolkit'
    (production/backups/psu_2025-12-11_12-27-40.zip). No other date form was found among the 498 backup zips of 2026-12-22. A zip with a
    date but no time stays: it may be a maker's own release. Or
  - it is anywhere under a folder with such a name: the same zip, unzipped (d 2026-12-22). fjol-backups/fjol-2022-05-10_095220/ holds
    'fjol 2.kicad_pcb', an old copy although no current file has that name (p851, the only maker who does this).
A board whose name differs from the zip's (bergman_303_vcf_v0.02 / bergman_303_vcf) is not taken for the same one: names alone do not prove it.

  board_backups.py split MODULE_FILES < FILES   prints 'SKIP<TAB>path' / 'KEPT<TAB>path' for every backup file in FILES
  board_backups.py note < LINES                 LINES = those lines plus 'COUNTED<TAB>path' for every file the tally used -> the remark"""
import re, sys
BK = re.compile(r"(^|/)[^/]*backups?[^/]*/", re.I)
STAMP = re.compile(r"^(.+)[-_]((?:19|20)\d\d-[01]\d-[0-3]\d_[0-2]\d(-?)[0-5]\d\3[0-5]\d)(\.zip)?$", re.I)
# files the detector could count: the only ones the remark names (issue #4: p536's named 15 plots and libraries)
READS = re.compile(r"\.(kicad_pcb|brd|zip|html?|gtp|gbp|drl|xln)$|(^|/)[^/]*bom[^/]*\.(csv|md|txt|tsv|xlsx|ods)$", re.I)
base = lambda p: p.rsplit("/", 1)[-1]
def project(path):
    """the project a dated backup zip was made from; None for any other file"""
    m = STAMP.match(base(path)); return m.group(1) if m and m.group(4) else None
def projects(path):
    """the projects a file under a backup folder may be an old copy of: its own (a dated zip) and those of the dated folders it is in"""
    d = path.split("/")[:-1]; i = next((n for n, x in enumerate(d) if "backup" in x.lower()), len(d))
    dated = [m for m in map(STAMP.match, d[i:]) if m and not m.group(4)]
    return [x for x in [project(path), *(m.group(1) for m in dated)] if x]
def split(files, module):
    """(copies of something current, backups with nothing current of that name) among files; module: every file of the module"""
    cur = {base(p) for p in [*module, *files] if not BK.search(p)}
    skip, kept = [], []
    for p in files:
        if not BK.search(p): continue
        (skip if base(p) in cur or any(n + ".kicad_pcb" in cur for n in projects(p)) else kept).append(p)
    return skip, kept
def names(paths):
    """'folder/file, ...' with the dated zips of one project as '3 zips folder/first.zip to last.zip'. Always ends in a file name:
    rerun_rows.py finds a hand-written note after the remark by that."""
    out, zips = [], {}
    for p in paths:
        n = project(p)
        if n: zips.setdefault((p[:-len(base(p))], n), []).append(p)
        else: out.append("/".join(p.split("/")[-2:]))
    for z in zips.values():
        z.sort(); a = "/".join(z[0].split("/")[-2:])
        out.append(a if len(z) == 1 else f"{len(z)} zips {a} to {base(z[-1])}")
    return ", ".join(out)
def note(skip, kept, counted):
    counted = set(counted); used = [p for p in kept if p in counted]
    rest = [p for p in kept if p not in counted and READS.search(p)]
    zips = [p for p in rest if p.lower().endswith(".zip")]; loose = [p for p in rest if p not in zips]
    skip = [p for p in skip if READS.search(p)]; s = ""
    if skip: s += "; backup copy not counted (current board present): " + names(skip)
    if zips: s += "; backup copy not counted (no current board of that name, and a KiCad board inside a zip cannot be read): " + names(zips)
    if loose: s += "; backup copy not counted (no current file of that name): " + names(loose)
    if used: s += "; backup counted - no current board of that name: " + names(used)
    return s
if __name__ == "__main__":
    rd = lambda b: [l for l in b.decode("utf-8", "surrogateescape").split("\n") if l]
    lines = rd(sys.stdin.buffer.read())
    if sys.argv[1:2] == ["split"]:
        skip, kept = split(lines, rd(open(sys.argv[2], "rb").read())); out = "".join(f"SKIP\t{p}\n" for p in skip) + "".join(f"KEPT\t{p}\n" for p in kept)
    elif sys.argv[1:] == ["note"]:
        g = {"SKIP": [], "KEPT": [], "COUNTED": []}
        for l in lines: k, p = l.split("\t", 1); g[k].append(p)
        out = note(g["SKIP"], g["KEPT"], g["COUNTED"])
    else: sys.exit(__doc__)
    sys.stdout.buffer.write(out.encode("utf-8", "surrogateescape"))
