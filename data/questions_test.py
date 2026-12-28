#!/usr/bin/env python3
"""questions.py: which modules a question for d is about: python3 data/questions_test.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import questions as Q
M = [{"id": i, "repo": r, "module_dir": d} for i, r, d in (("p1", "a/one", "."), ("p2", "a/many", ""), ("p3", "a/many", "."), ("p4", "a/dirs", "VCO"), ("p5", "a/dirs", "VCO/new"), ("p6", "site.com", "shop/vcf.html"))]
def about(repo, folder, text="IN or OUT?"):
    with tempfile.NamedTemporaryFile("w", suffix=".tsv", encoding="utf-8") as f:
        f.write(f"repo\tmodule_dir\tquestion\tevidence\tdate\n{repo}\t{folder}\t{text}\t\t2026-12-28\n"); f.flush(); (q, ids), = Q.read(M, f.name); assert q["question"] == text; return ids
ok = [("the module of the folder", about("a/dirs", "VCO") == ["p4"]), ("modules that share a folder: all of them", about("a/many", ".") == ["p2", "p3"]),
      ("the root of a repo, written '.' or left blank", about("a/many", "") == ["p2", "p3"] and about("a/one", "") == ["p1"]), ("a module from a web page", about("site.com", "shop/vcf.html") == ["p6"]),
      ("a folder without a module of the table", about("a/dirs", "LFO") == []), ("... also if a module is in a folder above or below", about("a/dirs", "VCO/old") == [] and about("a/dirs", ".") == []),
      ("a number in the text doesn't count", about("a/dirs", "VCO", "p1, p5: which one?") == ["p4"] and about("a/dirs", "LFO", "Row p1: IN?") == []),
      ("quotation marks in the text are kept", about("a/one", ".", 'the "old" one') == ["p1"])]
for name, r in ok: print("ok  " if r else "FAIL", name)
bad = sum(not r for _, r in ok); print(f"{len(ok) - bad} of {len(ok)} ok"); sys.exit(1 if bad else 0)
