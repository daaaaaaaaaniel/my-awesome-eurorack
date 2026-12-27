#!/usr/bin/env python3
"""module_files.py: which modules need a line in module-files.tsv, and what it says: python3 data/module_files_test.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import module_files as M
mod = lambda i, d, repo="o/r", sha="abc1234": dict(id=i, repo=repo, module_dir=d, sha=sha, module_name=i.upper(), date="2026-12")
line = lambda i, folder, files="", repo="o/r": dict(module=i, repo=repo, folder=folder, files=files, same_hardware="", note="")
get = lambda L, i: next((r for r in L if r["module"] == i), None)
ok = []
L, bad = M.add([line("p1", "a", "a/x.brd")], [mod("p1", "a")], [mod("p2", "b")], {})
ok.append(("a module with a folder of its own needs no line", not bad and not get(L, "p2")))
L, bad = M.add([], [], [mod("p2", "b"), mod("p3", "b")], {"p2": {"files": ["b/smd.brd"]}, "p3": {"files": ["b/tht.brd", "b/tht.sch"]}})
ok.append(("an SMD and a THT build in one folder: the folder stays empty, the files are named", not bad and get(L, "p2")["folder"] == "" and get(L, "p3")["files"] == "b/tht.brd | b/tht.sch"))
L, bad = M.add([], [], [mod("p2", "b"), mod("p3", "b")], {"p2": {"files": ["b/smd.brd"]}})
ok.append(("... and one of them without files: refused", bad and "p3" in bad[0]))
old = [line("p1", "a", "a/x.brd")]
L, bad = M.add(old, [mod("p1", "a")], [mod("p2", "a")], {"p2": {"files": ["a/y.brd"]}})
ok.append(("a new module in the folder of an old one: asks for the files of the old one", len(bad) == 1 and bad[0].startswith("p1 ")))
L, bad = M.add(old, [mod("p1", "a")], [mod("p2", "a")], {"p2": {"files": ["a/y.brd"]}, "p1": {"files": ["a/x.brd", "a/bom.csv"]}})
ok.append(("... and with them, the old line has no folder any more", not bad and get(L, "p1")["folder"] == "" and get(L, "p1")["files"] == "a/x.brd | a/bom.csv" and len(L) == 2))
ok.append(("the list that was passed in stays as it was", old == [line("p1", "a", "a/x.brd")]))
L, bad = M.add([line("p1", "a", "a/x.brd | b/both.brd")], [mod("p1", "a")], [mod("p2", "b")], {})
ok.append(("a file in the new module's folder belongs to another module: refused without a line", bad and "p2" in bad[0]))
L, bad = M.add([], [], [mod("p2", ".")], {"p2": {"files": ["hw/x.brd"], "files_repo": "o/hw", "files_note": "the board is there"}})
ok.append(("a board in another repo", not bad and get(L, "p2")["repo"] == "o/hw" and get(L, "p2")["folder"] == "" and get(L, "p2")["note"]))
L, bad = M.add([], [], [mod("p2", "b")], {"p2": {"files": ["b/gone.brd"]}}, exists=lambda r, c, f: False)
ok.append(("a file that isn't in the repo: refused", bad and "b/gone.brd" in bad[0]))
L, bad = M.add([], [], [mod("p2", "b")], {"p2": {"files": ["b/CLAUDE.md"]}})
ok.append(("a file for AI agents: refused", bad and "AI agents" in bad[0]))
L, bad = M.add([], [], [mod("p2", "b")], {"p2": {"files": ["b/old.brd"]}}, ruled_out=[dict(repo="o/r", path="b/old.brd", reason="")])
ok.append(("a file that components-skips.tsv rules out: refused", bad and "b/old.brd" in bad[0]))
L, bad = M.add([], [], [mod("p2", "page.html", "web.site", "sha256:0123")], {})
ok.append(("a module that is only on a web page needs no line", not bad and not L))
for name, r in ok: print("ok  " if r else "FAIL", name)
sys.exit(0 if all(r for _, r in ok) else 1)
