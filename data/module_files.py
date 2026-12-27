#!/usr/bin/env python3
"""Adds modules to data/module-files.tsv, the list that says which files belong to which module.

data/commit_chunk.py uses this for new modules, so nobody has to edit two tables by hand. Not every module needs a line. The rule for
that is in data/components/fill_input.py (compare_lists), and only there. Test: python3 data/module_files_test.py"""
import csv, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "components")]
import fill_input, repofile
TABLE = os.path.join(HERE, "module-files.tsv")
COLS = "module repo folder files same_hardware note".split()
FIELDS = ("files", "files_repo", "files_folder", "same_hardware", "files_note")   # what a decision can say about the files of a module

def read(path=TABLE):
    with open(path, encoding="utf-8", newline="") as f: rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    if not rows or rows[0] != COLS or any(len(r) != len(COLS) for r in rows): raise SystemExit("module_files.py: STOPPED, data/module-files.tsv doesn't have the columns " + " ".join(COLS))
    return [dict(zip(COLS, r)) for r in rows[1:]]
def write(rows, path=TABLE):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=os.path.dirname(path), delete=False) as f:
        f.write("".join("\t".join(r) + "\n" for r in [COLS] + [[e[c] for c in COLS] for e in rows]))
    os.chmod(f.name, 0o644); os.replace(f.name, path)

def add(listed, old, new, said, exists=None, ruled_out=()):
    """(the new list, what is wrong). Changes nothing on disk.
    old, new: rows of modules.tsv. said: module -> what somebody decided about its files (FIELDS), for new modules, and for old ones that had
    their folder to themselves until now. exists(repo, commit, path): is this file in the repo?"""
    listed = [dict(r) for r in listed]; line = {r["module"]: r for r in listed}; mods = {m["id"]: m for m in old + new}; wrong = []
    home = lambda m: (m["repo"], fill_input.folder_of(m["module_dir"]))
    on_github = [m for m in old + new if not m["sha"].startswith("sha256:")]; count = {}
    for m in on_github: count[home(m)] = count.get(home(m), 0) + 1
    # An old module that has shared its folder with nobody until now: only a person knows which files stay with it
    for h in sorted({home(m) for m in new if count.get(home(m), 0) > 1}):
        for m in old:
            if home(m) == h and m["id"] not in said and (m["id"] not in line or line[m["id"]]["folder"]):
                wrong.append(f'{m["id"]} ({m["module_name"]}) had the folder {h[1]} to itself until now. Say which files are its own: {{"do": "files", "module": "{m["id"]}", "files": [...]}}')
    for i, s in said.items():
        m = mods.get(i)
        if not m: wrong.append(f"{i} isn't in modules.tsv"); continue
        repo = s.get("files_repo") or m["repo"]; files = s.get("files") or []
        if isinstance(files, str): wrong.append(f"{i}: 'files' has to be a list of paths"); continue
        for f in files:
            if "\t" in f or " | " in f: wrong.append(f"{i}: this path can't be in the list: {f}")
            elif repofile.for_agents(f.split("!")[0]): wrong.append(f"{i}: this file is addressed to AI agents: {f}")
            elif exists and not exists(repo, m["sha"] if repo == m["repo"] else None, f): wrong.append(f"{i}: there is no such file in {repo}: {f}")
        # A folder that several modules share stays empty in the list, for all of them
        folder = s.get("files_folder", "") if repo != m["repo"] else "" if count.get(home(m), 0) > 1 else home(m)[1]
        e = dict(module=i, repo=repo, folder=folder, files=" | ".join(files), same_hardware=s.get("same_hardware", ""), note=s.get("files_note", ""))
        if not folder and not files: wrong.append(f"{i} shares its folder, so 'files' has to name its files"); continue
        if i in line: line[i].update({k: v for k, v in e.items() if v or k in ("folder", "files")})
        else: listed.append(e); line[i] = e
    if not wrong:
        for check in (lambda: fill_input.compare_lists(on_github, [dict(r) for r in listed], {}, []), lambda: fill_input.check_ruled_out(listed, list(ruled_out))):
            try: check()
            except SystemExit as stop: wrong.append(str(stop))
    return listed, wrong

def in_repo(pins):
    """exists() for add(): looks in the list of the repo's files at its pinned commit"""
    def exists(repo, commit, path):
        t = repofile.tree(repo, commit or pins.get(repo, "")); return bool(t) and bool(repofile._hash_of(t, path) or repofile._hash_of(t, path.split("!")[0]))
    return exists
