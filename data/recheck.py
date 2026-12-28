#!/usr/bin/env python3
"""Have the repos we left out 'for now' changed since we last looked? (d, 2026-12-20: run at every star-list top-up)

  python3 data/recheck.py                          list only what changed (prints 'nothing changed' otherwise)
  python3 data/recheck.py --looked REPO [FOLDER] 'RESULT'
                                                   after looking at a change: remember the repo's present version

Which repos: every line of data/triage.tsv (bucket OUT) and data/skips.tsv whose reason says RECHECK ALLOWED - left out
on a condition (no schematic published yet, unfinished, unreachable), not by a ruling. To stop checking one, take the
marker out of its reason; a repo that comes IN, or whose folder gets a row, drops out by itself.
Remembered in data/rechecks.tsv: repo, folder, the commit last looked at ('gone' = not reachable), date, result. A newly
marked line is added by itself, starting from its inventory commit, with no date.
For a folder ('.' = whole repo) only changes inside that folder count. Reads file names only: nothing from the repos is
opened or run. Files kept off GitHub (Dropbox, maker sites) are not seen and need a look by hand.
A run that ends in 'nothing changed' is noted in data/recheck-done.tsv: its date, and the names of all starred repos at that time. If the
inventory has a starred repo that isn't among these names, data/generate.py refuses to write until recheck.py has ended that way again
(--skip-recheck lets one run through). So a change it lists blocks until it is recorded with --looked and recheck.py is run once more.
Until 2026-12-28 only the number of repos was saved, so nobody noticed if one was removed and another one added.
Exit status: 0 nothing changed, 1 something to look at, 2 a check failed (network) - that repo's record is left alone."""
import csv, os, re, subprocess, sys, tempfile
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__)); STORE = os.path.join(HERE, "rechecks.tsv")
DONE = os.path.join(HERE, "recheck-done.tsv")
COLS = ["repo", "folder", "looked_at", "date", "result"]
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
HARDWARE = re.compile(r"\.(kicad_(pcb|sch)|sch|brd|pdf|zip|gbr|dch|diy|csv|xlsx|ods)$|schem|gerber|easyeda|hardware/|pcb|bom", re.I)

def read(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return [l.rstrip("\r\n").split("\t") for l in f if l.strip()]

def starred(inventory=os.path.join(HERE, "inventory.tsv")):
    """the names of the starred repos in the inventory. Those that somebody added by hand ('user-added') don't count"""
    with open(inventory, encoding="utf-8") as f: return {l.split("\t")[1] for l in f if l.split("\t")[0].isdigit()}

def last_run(done=DONE):
    """(date, names of the starred repos) of the last run that ended in 'nothing changed'; ('never', no names) without one"""
    if not os.path.exists(done): return "never", set()
    with open(done, encoding="utf-8") as f: L = f.read().splitlines()
    if len(L) < 2 or not re.fullmatch(r"# last recheck: \d{4}-\d\d-\d\d", L[0]) or L[1] != "repo": sys.exit("recheck.py: STOPPED, data/recheck-done.tsv has to begin with '# last recheck: DATE' and the line 'repo'")
    return L[0].rsplit(" ", 1)[1], set(L[2:])

def new_stars(inventory=os.path.join(HERE, "inventory.tsv"), done=DONE):
    """(names of the starred repos that came in since the last run, date of that run). generate.py asks this"""
    day, known = last_run(done); return sorted(starred(inventory) - known), day

def note_run(day, inventory=os.path.join(HERE, "inventory.tsv"), done=DONE):
    with open(done, "w", encoding="utf-8") as f: f.write(f"# last recheck: {day}\nrepo\n" + "".join(n + "\n" for n in sorted(starred(inventory), key=str.lower)))

def git(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True, env=ENV, timeout=300)
    return r.returncode, r.stdout, r.stderr

def head(repo):
    """present commit, 'gone' when GitHub says there is no such public repo, None when the check itself failed"""
    rc, out, err = git("-c", "credential.helper=", "ls-remote", f"https://github.com/{repo}", "HEAD")
    if rc == 0: return out.split()[0][:7] if out.split() else "empty"
    return "gone" if re.search(r"not found|could not read Username|Authentication failed", err) else None

def marked():
    """(repo, folder) -> reason, for every exclusion that may be looked at again"""
    rows = {(r[1], r[4] or ".") for r in csv.reader(open(os.path.join(HERE, "modules.tsv"), newline="", encoding="utf-8"), delimiter="\t")}
    m = {}
    for r in read("triage.tsv")[1:]:
        if r[1] == "OUT" and "RECHECK ALLOWED" in r[2]: m[(r[0], ".")] = r[2]
    for r in read("skips.tsv"):
        if len(r) > 2 and "RECHECK ALLOWED" in r[2] and (r[0], r[1]) not in rows: m.setdefault((r[0], r[1] or "."), r[2])
    return m

def changes(repo, folder, old, new):
    """[(status, path)] between two commits inside the folder; None = the old commit no longer exists"""
    with tempfile.TemporaryDirectory() as d:
        rc, _, err = git("clone", "-q", "--filter=blob:none", "--no-checkout", f"https://github.com/{repo}", d)
        if rc: raise RuntimeError(err.strip()[-200:])
        if git("-C", d, "cat-file", "-e", old + "^{commit}")[0]: return None
        rc, out, err = git("-C", d, "-c", "core.quotePath=false", "diff", "--name-status", "--no-renames", old, new, "--", folder)
        if rc: raise RuntimeError(err.strip()[-200:])
        return [tuple(l.split("\t", 1)) for l in out.splitlines()]

def save(store):
    with open(STORE, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(COLS) + "\n" + "".join("\t".join(v) + "\n" for _, v in sorted(store.items())))

def main():
    store = {(r[0], r[1]): r for r in read("rechecks.tsv")[1:]} if os.path.exists(STORE) else {}
    m = marked(); today = date.today().isoformat()
    if "--looked" in sys.argv:
        a = sys.argv[sys.argv.index("--looked") + 1:]
        if len(a) not in (2, 3): sys.exit(__doc__)
        key = (a[0], a[1] if len(a) == 3 else "."); res = a[-1].replace("\t", " ").replace('"', "'")
        if key not in m: sys.exit(f"{key[0]} {key[1]}: not marked RECHECK ALLOWED in triage.tsv or skips.tsv")
        h = head(key[0])
        if h is None: sys.exit("GitHub could not be asked; nothing saved")
        store[key] = [*key, h, today, res]; save(store); print("remembered:", *store[key]); return 0
    inv = {r[1]: r[5] for r in read("inventory.tsv")[1:]}
    for k in [k for k in store if k not in m]: print(f"no longer waiting, dropped from rechecks.tsv: {k[0]} {k[1]}"); del store[k]
    for k in m:
        if k not in store: store[k] = [*k, inv.get(k[0], ""), "", "not looked at again yet (starts from its inventory commit)"]
    heads = {r: head(r) for r in sorted({k[0] for k in m})}; found = failed = 0
    for k in sorted(m):
        repo, folder, old = store[k][:3]; now = heads[repo]; where = repo + ("" if folder == "." else f"  folder {folder}")
        if now is None: failed += 1; print(f"CHECK FAILED  {where}"); continue
        if now == old[:7]: continue
        if "gone" in (now, old) or not old:
            found += 1; print(f"{'GONE      ' if now == 'gone' else 'REACHABLE '}  {where}  ({old or '?'} -> {now})"); continue
        try: ch = changes(repo, folder, old, now)
        except Exception as e: failed += 1; print(f"CHECK FAILED  {where}: {e}"); continue
        if ch == []: continue                        # the repo moved on, this folder did not
        found += 1; print(f"CHANGED     {where}  ({old} -> {now})\n            waiting because: {m[k][:200]}")
        if ch is None: print("            history was rewritten: the version we looked at no longer exists, look at the whole repo"); continue
        hw = [c for c in ch if HARDWARE.search(c[1])]; show = (hw or ch)[:12]
        print(f"            {len(ch)} file(s) changed, {len(hw)} look like hardware files")
        for s, p in show: print(f"              {({'A': 'new', 'M': 'edited', 'D': 'removed'}).get(s[0], s)}: {p}")
    save(store)
    if not found and not failed:                     # nothing left open: generate.py may go on (it refuses after new stars)
        note_run(today)
    print(f"{len(m)} waiting, {found} to look at" + (f", {failed} could not be checked" if failed else "") if found or failed else f"nothing changed ({len(m)} waiting)")
    return 2 if failed else 1 if found else 0

if __name__ == "__main__": sys.exit(main())
