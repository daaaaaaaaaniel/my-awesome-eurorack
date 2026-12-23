#!/usr/bin/env python3
"""Re-run components.sh over every detector-derived row of data/modules.tsv at the current DETECTOR_VERSION. A report;
changes are applied only with --apply. Hand-written notes after the tally are kept, and so is the verdict they defend (HELD).

A row's verdict comes from the files it recorded in comp_basis (issue #6, 2026-12-22). Each folder is searched first; when the
search finds other files than the row recorded, the row is run again on the recorded ones and that result counts. Files the
row did not record are listed under "New files", as something to look at: they never change a verdict by themselves.
Rows judged by hand are searched too and compared (HAND lines), but never changed or stamped (d 2026-12-23). Rows from web pages have no files to search.
  --search      take what the search finds, for updates that add a new kind of file and for new files that were looked at
                (use it with --ids). Rows that share a folder, are one build of a split folder (name ends in (SMD) / (THT)) or
                are pinned in data/comp_pins.tsv stay on their own files even then: a search would pool other boards into them.
  --test-set    only the fixed test modules in data/test-rows.tsv (after a small fix: must report 0 changed verdicts)
  --ids=p1,p2   only these rows          --basis=REGEX  only rows whose comp_basis starts so
  --blank       only rows with no verdict          --part=i/n  every n-th row by id"""
import os, re, subprocess, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import scope as SC
for a in sys.argv[1:]:   # a mistyped option must not pass unnoticed
    if a == "--pin-all": print("note: --pin-all is no longer needed; recorded files are always used")
    elif not re.match(r"--(apply|search|blank|test-set)$|--(ids|basis|part)=", a): sys.exit(f"rerun_rows.py: unknown option {a}")
APPLY = "--apply" in sys.argv; SEARCH = "--search" in sys.argv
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
# --basis=REGEX: re-run only rows whose comp_basis matches (a change confined to one detector
# path cannot move rows decided by another; only rows actually re-run get the new detector_version)
BA = [a[8:] for a in sys.argv if a.startswith("--basis=")]
IDS = set(",".join(a[6:] for a in sys.argv if a.startswith("--ids=")).split(",")) - {""}
# --test-set: data/test-rows.tsv holds no expected answers; the table's own rows are what a run is compared with
TEST = [l.split("\t")[0] for l in open("data/test-rows.tsv", encoding="utf-8").read().splitlines()[1:]] if "--test-set" in sys.argv else []
if TEST and any(a.startswith("--ids=") for a in sys.argv):
    out = sorted(IDS - set(TEST)); IDS &= set(TEST)
    if out: print(f"note: not in the test set (data/test-rows.tsv), so not run with --test-set: {', '.join(out)}", flush=True)
elif TEST: IDS = set(TEST)
if not IDS and any(a == "--test-set" or a.startswith("--ids=") for a in sys.argv):   # an empty choice must never mean every row
    sys.exit("rerun_rows.py: STOPPED: --ids / --test-set select no module; nothing was run")
PA = [a for a in sys.argv if a.startswith("--part=")]
# data/comp_pins.tsv (id, file_filter, basis): rows pinned to named board files by a ruling
PINS = {}
if os.path.exists("data/comp_pins.tsv"):
    for pl in open("data/comp_pins.tsv").read().splitlines()[1:]:
        if pl.strip(): pid, pf = pl.split("\t")[:2]; PINS[pid] = pf

def hand_note(rest):
    """what a person wrote after the tally, without components.sh's own remarks. A note right after such a remark starts at
    the ' - ' that follows its last file name (p243: the remark swallowed the note up to its ';', found 2026-12-22)"""
    if not MACHINE.match(rest): return rest
    m = re.search(r"\.\w+( - .*\(v\d+ reads [^()]*\))$", rest)
    return m.group(1) if m else MACHINE.sub("", rest)
def counted(basis):
    """the files a basis says were counted; [] when it names none. Names may hold ( ) and ,"""
    m = re.search(r"\(files=\d+: (.*?)\): smd=", basis) or re.search(r"\(files=\d+: ([^)]*)\)", basis)
    return [x.strip() for x in m.group(1).split(", ") if x.strip()] if m else []
SUP = re.compile(r" \[superseded, not counted: ([^\]]*)\]")
def superseded(basis):
    m = SUP.search(basis); return m.group(1).split(", ") if m else []

class Row: pass
FOLDER = {}; rows = []; hand = []   # FOLDER: (repo, module_dir) -> every row of the table in it, re-run or not
for n, l in enumerate(L[1:], 1):
    if not l: continue
    f = qsplit(l); w = Row(); w.n, w.f, w.id, w.repo, w.basis = n, f, f[ix["id"]], f[ix["repo"]], f[ix["comp_basis"]]
    w.md = f[ix["module_dir"]] or "."   # never an empty field: bash read collapses empty TSV fields
    w.key = (w.repo, w.md); FOLDER.setdefault(w.key, []).append(w)
    byhand = not DET.match(w.basis) and w.id not in PINS   # a pinned row is judged all the same (p1068)
    if byhand and (w.id in TEST or f[ix["sha"]].startswith("sha256:")): continue
    if w.id in TEST: TEST.remove(w.id)
    w.rec = counted(w.basis)
    if BA and not re.match(BA[0], w.basis): continue
    if IDS and w.id not in IDS: continue   # --ids=p1,p2: re-run only these rows (v23)
    if "--blank" in sys.argv and f[ix["components"]]: continue   # v22: only rows with no verdict can change
    # --part=i/n: only every n-th row (run the parts one after another, each with --apply). By row id, not list position:
    # applying one part changes which rows match --basis, and position slices then skip or repeat rows (seen 2026-09-26)
    if PA:
        i, n_ = map(int, PA[0][7:].split("/"))
        if int(re.sub(r"\D", "", w.id) or 0) % n_ != i: continue
    (hand if byhand else rows).append(w)
if TEST: sys.exit(f"rerun_rows.py: data/test-rows.tsv names rows the detector does not decide (gone, or judged by hand): {', '.join(TEST)}")
for w in rows:   # rows whose files were picked by hand from a folder holding more: never judged on a search
    w.fixed = w.id in PINS or len(FOLDER[w.key]) > 1 or bool(re.search(r"\((SMD|THT)\)$", w.f[ix["module_name"]]))

def detect(jobs, ids):
    """run components.sh once over [(repo, module_dir, file filter, extra paths)] -> its output columns, one list per job.
    ids: the row ids of each job, to name the module when the run fails"""
    if not jobs: return []
    inp = "".join(f"{r}\t{md}\t{flt or '.'}\t{ex}\n" if ex else f"{r}\t{md}\t{flt}\n" for r, md, flt, ex in jobs)
    run = subprocess.run(["bash", "data/components.sh"], input=inp.encode("utf-8"), capture_output=True)
    err = run.stderr.decode("utf-8", "replace"); raw = run.stdout.split(b"\n")   # messages can quote a BOM in any encoding
    if raw[-1] == b"": raw.pop()
    if run.returncode == 3: sys.exit(err.strip() or "components.sh: a tool is missing")   # sheets.py: nothing applied
    for l in err.splitlines():
        if l.startswith(("unreadable: ", "not fetched: ", "skipped: ", "note: ")): print(l)
    out = []
    def stop(why):
        n = len(out); at = f"{ids[n]} {jobs[n][0]} [{jobs[n][1]}]" if n < len(jobs) else "the end, after the last module"
        sys.exit(f"rerun_rows.py: STOPPED at {at}: {why}. {n} of {len(jobs)} were done before it; no result was kept, nothing was applied. "
                 "Last messages:\n" + "\n".join("  " + l[:300] for l in err.splitlines()[-4:]))
    for l in raw:   # one line per job, in order: the first one that is missing or unreadable names the module
        try: l = l.decode("utf-8")
        except UnicodeDecodeError: stop("its result is not readable as UTF-8")
        if len(out) == len(jobs): stop(f"components.sh gave {len(raw)} results for {len(jobs)} modules")
        if l.count("\t") != 5: stop("its result is not one line of 6 columns: " + l[:120])
        out.append(l)
    if run.returncode or len(out) < len(jobs): stop(f"components.sh ended with exit code {run.returncode}")
    return [o.split("\t") for o in out]

def tree(repo): return open(os.path.join("data", "trees", repo.replace("/", "_") + ".txt"), encoding="utf-8").read().splitlines()
def pin(w):
    """(filter, extra paths, None) that make components.sh read the row's own files only, or (None, None, why not)"""
    scope = SC.modulefiles(w.repo, w.md)[1]
    if w.id in PINS:
        # a pin naming a board outside the row's folder (p1175 MiniDiv: hardware/circuit/ is a module folder of its own,
        # and an old version has the same file name): pass the tree's matches, only when the folder itself has none
        flt = PINS[w.id]; inside = any(re.search(flt, x, re.I) for x in scope)
        return flt, "" if inside else "|".join(x for x in tree(w.repo) if re.search(flt, x, re.I)), None
    # Superseded files are left out: without the newer file beside them they would count (p705 ripples_v40.brd, whose
    # ripples_v90.brd is named nowhere). A file inside a zip ("x.zip!board.json") is pinned by its zip.
    names = list(dict.fromkeys(x.split("!")[0] for x in w.rec))
    # (^|/): a name matches at a path boundary only - "minion.kicad_pcb$" also matched
    # midi_minion.kicad_pcb and pooled the MIDI Minion into p181 (found 2026-09-28)
    flt = "|".join("(^|/)" + re.escape(x) + "$" for x in names)
    # Recorded files outside the row's folder (sub-boards pooled from sibling folders, p511) are passed as components.sh's
    # 4th column; one that is not found exactly once in the repo tree keeps the row as it is (2026-09-28)
    at = lambda p, x: p == x or p.endswith("/" + x)
    xb = [l.split("\t")[3] for l in open("data/html-boms.tsv", encoding="utf-8").read().splitlines()[1:]
          if l.count("\t") >= 3 and l.split("\t")[1] == w.repo and l.split("\t")[2] == w.md]   # components.sh adds these itself
    hits = {x: [p for p in tree(w.repo) if at(p, x)] for x in names if not any(at(p, x) for p in scope + xb)}
    lost = [f"{x} ({len(v)})" for x, v in hits.items() if len(v) != 1]
    if lost: return None, None, "recorded file(s) not found once in the tree: " + ", ".join(lost)
    return flt, "|".join(v[0] for v in hits.values()), None

# 1. search each folder once, whatever the rows recorded
keys = list(dict.fromkeys(w.key for w in rows + hand))
SEL = {k: ",".join(w.id for w in rows + hand if w.key == k) for k in keys}
FOUND = dict(zip(keys, detect([(r, md, "", "") for r, md in keys], [SEL[k] for k in keys])))
# 2. a row is judged on that search only when it found exactly the recorded files; otherwise on the recorded files
rep = []; again = []; new = {}; nrec = 0
def keep(w, why, tag="KEPT   "): w.res = None; rep.append(f"{tag} {w.id} {w.repo}: {why} - row kept, not stamped")
for w in rows:
    s = FOUND[w.key]; have = counted(s[3]); failed = s[3].startswith("fetch failed"); w.res = s
    if failed and not w.rec: keep(w, s[3][:120], "FAILED "); continue
    same = Counter(have) == Counter(w.rec) and not failed
    if not same and not failed:
        known = Counter()   # per file name, the most often any one row of this folder recorded it
        for o in FOLDER[w.key]: known |= Counter(counted(o.f[ix["comp_basis"]])) | Counter(superseded(o.f[ix["comp_basis"]]))
        more = Counter(have) - known
        if more: new.setdefault(w.key, (more, known, []))[2].append(w)
    if w.id in PINS or not same and w.rec and (w.fixed or failed or not SEARCH):
        nrec += 1; flt, extra, why = pin(w)
        if why: keep(w, why)
        else: again.append((w, flt, extra))
        if failed: rep.append(f"SEARCH  {w.id} {w.repo}: not searched for new files, {s[3][:60]}")
    elif not same and (w.fixed or not SEARCH): keep(w, "no files recorded, but the search now finds some (see New files)")
for (w, _, _), c in zip(again, detect([(w.repo, w.md, flt, ex) for w, flt, ex in again], [w.id for w, _, _ in again])):
    w.res = c; over = Counter(counted(c[3])) - Counter(w.rec)
    if over and w.id not in PINS:   # same file name twice in the folder, or a BOM since added to html-boms.tsv
        keep(w, f"cannot be run on its recorded files alone, also read: {', '.join(over)} (pin it in data/comp_pins.tsv)"); continue
    m = SUP.search(w.basis)   # still true of the recorded files, but only a search can say it
    if m and not SUP.search(c[3]) and counted(c[3]):
        c[3] = re.sub(r"(?= \[(?:panel hardware only|unclassified:|no package named)| \(files=)", lambda _: m.group(0), c[3], count=1)

changed = 0; ran = set()
for w in rows:
    c, f, oldb = w.res, w.f, w.basis
    if c is None: continue
    suf = ""
    m = TALLY.search(oldb)
    if m: suf = hand_note(oldb[m.end():])
    newb = c[3] + (suf if suf and not TALLY.search(suf) else "")
    # a fetch that failed proves nothing: keep the row and its stamp (a network blip once could blank a good row)
    if c[3].startswith("fetch failed"): keep(w, c[3][:120], "FAILED "); continue
    ran.add(w.n)
    if Counter(counted(c[3])) != Counter(w.rec):
        rep.append(f"FILES   {w.id} {w.repo}: counted {', '.join(counted(c[3])) or 'none'}; recorded {', '.join(w.rec) or 'none'}")
    # a hand-written note after the tally means a person judged this row: never overwrite its
    # verdict mechanically (p918 was blanked by hand and v22 re-set it) - report it instead
    if suf.strip() and (f[ix["components"]], f[ix["comp_conf"]]) != (c[2], c[4]):
        rep.append(f"HELD    {w.id} {w.repo}: hand note kept, detector now says {c[2] or '-'}/{c[4]} - review")
        c = c[:2] + [f[ix["components"]], c[3], f[ix["comp_conf"]]] + c[5:]; newb = oldb
    if (f[ix["components"]], f[ix["comp_conf"]]) != (c[2], c[4]):
        changed += 1; rep.append(f"CHANGED {w.id} {w.repo} [{w.md}]: {f[ix['components']] or '-'}/{f[ix['comp_conf']]} -> {c[2] or '-'}/{c[4]} | {c[3][:160]}")
    elif newb != oldb: rep.append(f"TEXT    {w.id} {w.repo}: same verdict, basis now reads: {newb[:300]}")
    f[ix["components"]], f[ix["comp_conf"]], f[ix["comp_basis"]] = c[2], c[4], newb
    f[ix["detector_version"]] = DV   # per-row stamps (d 2026-10-23): only rows actually re-run get the current version
    L[w.n] = "\t".join(f)
print(f"{PA[0] if PA else 'all'}: rows re-run: {len(ran)} of {len(rows)}; verdict/confidence changed: {changed}; "
      f"judged on their recorded files because the search found others: {nrec}")
if rep: print("\n".join(rep))
tally = Counter(); said = {}
for w in hand:   # compared only: a person's answer is never changed or stamped here
    s = FOUND[w.key]; mine = w.f[ix["components"]]; files = counted(s[3])
    if s[3].startswith("fetch failed"): how = "not compared, " + s[3][:80]
    elif files and len(FOLDER[w.key]) > 1: how = "not compared, the search pools the folder's other modules"
    elif s[2] == mine: how = "same"
    elif not s[2]: how = "the detector has no answer"
    else: how = "DIFFERENT"
    tally[how.split(",")[0]] += 1
    if how != "same": said.setdefault((w.key, how, mine), []).append(w.id)
for (k, how, mine), ids in said.items():
    s = FOUND[k]; print(f"HAND    {', '.join(ids)} {k[0]} [{k[1]}]: {how}: by hand {mine or '-'}, detector {s[2] or '-'}/{s[4]} | {s[3][:160]}")
if hand: print(f"judged by hand: {len(hand)}; " + "; ".join(f"{k}: {v}" for k, v in tally.items()) + " (nothing changed in them)")
if new: print(f"New files (counted by a search, recorded by no row of the folder; {len(new)} folders): look at them, no verdict was changed by them"
              if not SEARCH else f"New files ({len(new)} folders):")
IN = {}   # (repo, file name) -> ids of the rows that counted it: a new file here can be another row's board
for ws in FOLDER.values():
    for w in ws:
        for x in counted(w.basis): IN.setdefault((w.repo, x), []).append(w.id)
for (r, md), (more, known, ws) in new.items():
    s = FOUND[(r, md)]; w = ws[0]
    names = [("another " if known[x] else "") + x + (f" x{k}" if k > 1 else "")
             + (f" (in {', '.join(IN[r, x][:3])})" if (r, x) in IN and not known[x] else "") for x, k in more.items()]
    print(f"NEW     {', '.join(w.id for w in ws)} {r} [{md}]: {', '.join(names[:8])}{f' and {len(names) - 8} more' if len(names) > 8 else ''}"
          + ("" if w.fixed else f" | the search reads {s[2] or '-'}/{s[4]}, the row {w.f[ix['components']] or '-'}/{w.f[ix['comp_conf']]}"))
if APPLY: open(p, "w", newline="").write(NL.join(L)); print("applied")
