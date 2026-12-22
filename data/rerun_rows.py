#!/usr/bin/env python3
"""Re-run components.sh over every detector-derived row of data/modules.tsv at the current
DETECTOR_VERSION, pinned to the files each row recorded (files=N: a, b -> filter), keeping any
hand-written suffix after the tally. Writes a report; applies changes only with --apply."""
import csv, os, re, subprocess, sys
APPLY = "--apply" in sys.argv
def qsplit(x):
    """split a record on tabs outside double-quoted fields (licence quotes can hold tabs)"""
    out, cur, q = [], [], False
    for ch in x:
        if ch == '"': q = not q
        if ch == "\t" and not q: out.append("".join(cur)); cur = []
        else: cur.append(ch)
    out.append("".join(cur)); return out
p = "data/modules.tsv"; raw = open(p, newline="").read(); NL = "\r\n" if "\r\n" in raw else "\n"
# a quoted field can hold newlines (licence quotes): join physical lines into logical records
L = []
for pl in raw.split(NL):
    if L and L[-1].count('"') % 2: L[-1] += NL + pl   # inside an open quoted field
    else: L.append(pl)
h = L[0].split("\t"); ix = {k: h.index(k) for k in h}
DV = open("data/generate.py").read().split('DETECTOR_VERSION = "')[1].split('"')[0]
# gerber paste+drill (v22) was missing until 2026-10-23: no upgrade from v22 to v26 re-ran those rows
DET = re.compile(r"^(kicad footprints|BOM[ (]|easyeda|eagle|ibom|gerber paste\+drill|no \.kicad_pcb|fetch failed|\d+ \.kicad_pcb fetched)")
# remarks components.sh writes after the tally itself: re-made by every run, never a hand note (v27: kept, they doubled up)
MACHINE = re.compile(r"^(; (fetch failed for \d+ other|\d+ \.kicad_pcb under 100 bytes|stencil copy not counted|backup copy not counted|"
                     r"backup counted|autosave copy not counted|faceplate PCB not counted)[^;]*)+")
TALLY = re.compile(r"smd_ic=\d+(?: panel=\d+)?")   # panel=N (PANEL_COUNT) is part of the tally, not a hand note
jobs = []; KEPT = []
# --basis=REGEX: re-run only rows whose comp_basis matches (a change confined to one detector
# path cannot move rows decided by another; only rows actually re-run get the new detector_version)
BA = [a[8:] for a in sys.argv if a.startswith("--basis=")]
IDS = set(",".join(a[6:] for a in sys.argv if a.startswith("--ids=")).split(",")) - {""}
# data/comp_pins.tsv (id, file_filter, basis): rows pinned to named board files by a ruling
PINS = {}
if os.path.exists("data/comp_pins.tsv"):
    for pl in open("data/comp_pins.tsv").read().splitlines()[1:]:
        if pl.strip(): pid, pf = pl.split("\t")[:2]; PINS[pid] = pf
for n, l in enumerate(L[1:], 1):
    if not l: continue
    f = qsplit(l); b = f[ix["comp_basis"]]
    if not DET.match(b): continue
    if BA and not re.match(BA[0], b): continue
    if IDS and f[ix["id"]] not in IDS: continue   # --ids=p1,p2: re-run only these rows (v23)
    if "--blank" in sys.argv and f[ix["components"]]: continue   # v22: only rows with no verdict can change
    fm = re.search(r"\(files=\d+: (.*?)\): smd=", b) or re.search(r"\(files=\d+: ([^)]*)\)", b)   # names may hold ( ) and ,
    # pin to the recorded files only for rows split by hand from one folder (their name says
    # which build); otherwise re-run unpinned so new sources (e.g. Eagle, v15) are seen
    split = re.search(r"\((SMD|THT)\)$", f[ix["module_name"]]) and fm
    filt = "|".join(re.escape(x.strip()) + "$" for x in fm.group(1).split(",")) if split else ""
    # --pin-all: a change to how files are COUNTED (not which are found) re-runs each row on the
    # files it recorded, counted and superseded alike, so flat-folder board rows keep their scope
    if "--pin-all" in sys.argv and fm:
        sm = re.search(r"\[superseded, not counted: ([^\]]*)\]", b)
        names = fm.group(1).split(", ") + (sm.group(1).split(", ") if sm else [])
        # (^|/): a name matches at a path boundary only - "minion.kicad_pcb$" also matched
        # midi_minion.kicad_pcb and pooled the MIDI Minion into p181 (found 2026-09-28)
        filt = "|".join("(^|/)" + re.escape(x.strip()) + "$" for x in names if x.strip())
        if "--with-html" in sys.argv: filt += r"|\.html?$"
    filt = PINS.get(f[ix["id"]], filt)
    md = f[ix["module_dir"]] or "."   # never an empty field: bash read collapses empty TSV fields
    # Recorded files outside the row's folder (sub-boards pooled from sibling folders, p511) are
    # passed as components.sh's 4th column; one that cannot be found exactly once in the repo tree
    # keeps the row as it is (reported), so a re-run never silently drops a board (2026-09-28).
    extra = ""
    if "--pin-all" in sys.argv and fm and f[ix["id"]] not in PINS:
        scope = subprocess.run(["bash", "data/modulefiles.sh", f[ix["repo"]], md], capture_output=True, text=True).stdout.splitlines()[1:]
        tree = open(os.path.join("data", "trees", f[ix["repo"]].replace("/", "_") + ".txt"), encoding="utf-8").read().splitlines()
        at = lambda p, x: p == x or p.endswith("/" + x)
        xb = [l.split("\t")[3] for l in open("data/html-boms.tsv", encoding="utf-8").read().splitlines()[1:]
              if l.count("\t") >= 3 and l.split("\t")[1] == f[ix["repo"]] and l.split("\t")[2] == md]   # components.sh adds these itself
        out_ = [x.strip() for x in names if x.strip() and not any(at(p, x.strip()) for p in scope + xb)]
        hits = {x: [p for p in tree if at(p, x)] for x in out_}
        if any(len(v) != 1 for v in hits.values()):
            KEPT.append(f"KEPT    {f[ix['id']]} {f[ix['repo']]}: recorded file(s) not found once in the tree: "
                        + ", ".join(f"{x} ({len(v)})" for x, v in hits.items() if len(v) != 1))
            continue
        extra = "|".join(v[0] for v in hits.values())
    if f[ix["id"]] in PINS:
        # a pin naming a board outside the row's folder (p1175 MiniDiv: hardware/circuit/ is a module folder of its own,
        # and an old version has the same file name): pass the tree's matches, only when the folder itself has none
        scope = subprocess.run(["bash", "data/modulefiles.sh", f[ix["repo"]], md], capture_output=True, text=True).stdout.splitlines()[1:]
        if not any(re.search(filt, x, re.I) for x in scope):
            tree = open(os.path.join("data", "trees", f[ix["repo"]].replace("/", "_") + ".txt"), encoding="utf-8").read().splitlines()
            extra = "|".join(x for x in tree if re.search(filt, x, re.I))
    jobs.append((n, f[ix["repo"]], md, filt, b, extra))
# --part=i/n: only every n-th job starting at i (a sandboxed shell call has a time limit;
# run the parts one after another, each with --apply)
pa = [a for a in sys.argv if a.startswith("--part=")]
if pa:
    # by row id, not list position: applying one part changes which rows match --basis, and
    # position slices then skip or repeat rows (seen 2026-09-26 on the v21 re-run)
    i, n_ = map(int, pa[0][7:].split("/")); jobs = [j for j in jobs if int(re.sub(r"\D", "", qsplit(L[j[0]])[0]) or 0) % n_ == i]
inp = "".join(f"{r}\t{md}\t{flt or '.'}\t{ex}\n" if ex else f"{r}\t{md}\t{flt}\n" for _, r, md, flt, _, ex in jobs)
run = subprocess.run(["bash", "data/components.sh"], input=inp, capture_output=True, text=True); out = run.stdout.splitlines()
if run.returncode == 3: sys.exit(run.stderr.strip() or "components.sh: a tool is missing")   # sheets.py: nothing applied
for l in run.stderr.splitlines():
    if l.startswith("unreadable: "): print(l)
assert len(out) == len(jobs), (len(out), len(jobs))
changed = 0; rep = []; ran = set()
for (n, r, md, flt, oldb, _ex), o in zip(jobs, out):
    c = o.split("\t"); f = qsplit(L[n])
    suf = ""
    m = TALLY.search(oldb)
    if m: suf = MACHINE.sub("", oldb[m.end():])
    newb = c[3] + (suf if suf and not TALLY.search(suf) else "")
    # a fetch that failed proves nothing: keep the row and its stamp (a network blip once could blank a good row)
    if c[3].startswith("fetch failed"):
        rep.append(f"FAILED  {f[ix['id']]} {r}: {c[3][:120]} - row kept, not stamped"); continue
    ran.add(n)
    nf = lambda x: (re.search(r"\(files=(\d+)", x) or [0, "?"])[1]
    if nf(oldb) != nf(c[3]) and f[ix["id"]] not in PINS:
        rep.append(f"FILES   {f[ix['id']]} {r}: files {nf(oldb)} -> {nf(c[3])}")
    # a hand-written note after the tally means a person judged this row: never overwrite its
    # verdict mechanically (p918 was blanked by hand and v22 re-set it) - report it instead
    if suf.strip() and (f[ix["components"]], f[ix["comp_conf"]]) != (c[2], c[4]):
        rep.append(f"HELD    {f[ix['id']]} {r}: hand note kept, detector now says {c[2] or '-'}/{c[4]} - review")
        c = c[:2] + [f[ix["components"]], c[3], f[ix["comp_conf"]]] + c[5:]; newb = oldb
    if (f[ix["components"]], f[ix["comp_conf"]]) != (c[2], c[4]):
        changed += 1; rep.append(f"CHANGED {f[ix['id']]} {r} [{md or '.'}]: {f[ix['components']] or '-'}/{f[ix['comp_conf']]} -> {c[2] or '-'}/{c[4]} | {c[3][:160]}")
    elif "superseded" in c[3] or "eagle brd" in c[3]:
        rep.append(f"same    {f[ix['id']]} {r}: {c[3][:160]}")
    f[ix["components"]], f[ix["comp_conf"]], f[ix["comp_basis"]] = c[2], c[4], newb
    L[n] = "\t".join(f)
# per-row stamps (d 2026-10-23): only rows actually re-run get the current version
L = [L[0]] + ["\t".join(qsplit(x)[:ix["detector_version"]] + [DV] + qsplit(x)[ix["detector_version"] + 1:]) if x and k in ran else x
              for k, x in enumerate(L[1:], 1)]
print(f"{pa[0] if pa else 'all'}: rows re-run: {len(jobs)}; verdict/confidence changed: {changed}")
print("\n".join(rep + KEPT))
if APPLY: open(p, "w", newline="").write(NL.join(L)); print("applied")
