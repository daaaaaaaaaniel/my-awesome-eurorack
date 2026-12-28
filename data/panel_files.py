#!/usr/bin/env python3
"""The panel files of each module: data/panel-files.tsv (module, file), one line for each file, with its path in the module's repo.

  python3 data/panel_files.py      say whether the list and the table fit together. Changes nothing

panel_photos.py finds the files, and saves them here if it's started with --save-files. The website links them, and backup_files.py keeps them.
panel_basis in modules.tsv has a sentence for people, which only names the first eight. Until 2026-12-28 programs read that sentence, so the KiCad
or Eagle panel was missing on 49 pages where gerbers filled the eight places (issue 26). No program reads files from the sentence any more.
generate.py stops if the list and the sentence don't fit together (problems), for example because somebody changed only one of them. It also stops if a file isn't in
the saved list of the repo's files (data/trees), because the maker has renamed or deleted it: the link on the website would be dead.
The order of the files is that of panel_photos.py."""
import csv, functools, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import scope
HERE = os.path.dirname(os.path.abspath(__file__)); LIST = os.path.join(HERE, "panel-files.tsv"); MOST = 8

def read(path=LIST):
    """{module: [file]}"""
    out = {}
    with open(path, encoding="utf-8", newline="") as f:
        for l in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE): out.setdefault(l["module"], []).append(l["file"])
    return out

def save(new, path=LIST):
    """replace the lines of these modules: {module: [file]}. No files: the module has no lines"""
    L = {**(read(path) if os.path.exists(path) else {}), **new}
    bad = [f for F in new.values() for f in F if re.search(r"[\t\r\n]", f)]
    if bad: raise SystemExit(f"panel_files.py: STOPPED, nothing saved: a tab or a new line in the name of a file: {bad[:3]!r}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("module\tfile\n" + "".join(f"{i}\t{x}\n" for i in sorted(L, key=lambda i: (len(i), i)) for x in L[i]))

def sentence(files):
    """the part of panel_basis about the files"""
    return f"panel files ({len(files)}): " + ", ".join(files[:MOST]) + (" ..." if len(files) > MOST else "")

@functools.cache
def in_repo(repo):
    """the names of all files of the repo, from its saved list"""
    return {os.fsdecode(p) for p in scope._tree(repo) or []}

def problems(mods, lists=None, files_of=in_repo):
    """where the list and modules.tsv don't fit together: [text]"""
    lists = read() if lists is None else lists; known = {m["id"] for m in mods}
    out = [f"{i}: is in panel-files.tsv, but not in modules.tsv" for i in lists if i not in known]
    for m in mods:
        F = lists.get(m["id"], []); said = [p for p in (m["panel_basis"] or "").split(" | ") if p.startswith("panel files (")]; i = m["id"]
        if bool(F) != ("·" in (m["panel"] or "")): out.append(f"{i}: panel is {m['panel']!r}, but panel-files.tsv has {len(F) or 'no'} files")
        elif F and sentence(F).replace('"', "'") not in m["panel_basis"]: out.append(f"{i}: panel_basis doesn't name the files of panel-files.tsv. It should say: {sentence(F)[:120]!r}")
        elif said and not F: out.append(f"{i}: panel_basis names panel files, but panel-files.tsv has none")
        there = files_of(m["repo"]) if F else ()
        if gone := [f for f in F if f not in there]: out.append(f"{i}: {len(gone)} files of panel-files.tsv aren't in the saved list of {m['repo']}. Run panel_photos.py --save-files for this module: {gone[:3]!r}")
        if len(F) != len(set(F)): out.append(f"{i}: a file is twice in panel-files.tsv")
    return out

if __name__ == "__main__":
    if sys.argv[1:]: sys.exit(__doc__)
    with open(os.path.join(HERE, "modules.tsv"), encoding="utf-8", newline="") as f: P = problems(list(csv.DictReader(f, delimiter="\t")))
    L = read(); print("\n".join(P[:40]) + f"\n{len(P)} problems" if P else f"{sum(map(len, L.values()))} files of {len(L)} modules, all as in modules.tsv"); sys.exit(bool(P))
