#!/usr/bin/env python3
"""recheck.py: does it notice every new starred repo? On small tables of its own, without the network: python3 data/recheck_test.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import recheck as R
ok = []
with tempfile.TemporaryDirectory() as d:
    inv, done = os.path.join(d, "inventory.tsv"), os.path.join(d, "recheck-done.tsv")
    def inventory(*names, extra=()):
        with open(inv, "w", encoding="utf-8") as f: f.write("page\trepo\tdescription\n" + "".join(f"1\t{n}\tx\n" for n in names) + "".join(f"user-added\t{n}\tx\n" for n in extra))
    def new(): return R.new_stars(inv, done)
    inventory("a/one", "b/two", "C/Three")
    ok.append(("without an earlier run, every repo is new", new() == (["C/Three", "a/one", "b/two"], "never")))
    R.note_run("2026-12-28", inv, done)
    ok.append(("nothing is new after a run", new() == ([], "2026-12-28")))
    inventory("a/one", "b/two"); ok.append(("one repo removed: nothing is new", new()[0] == []))
    inventory("a/one", "b/two", "d/four"); ok.append(("one removed and one added, so the number is the same: the new one is noticed", new()[0] == ["d/four"]))
    inventory("a/one", "d/four"); ok.append(("fewer repos than before: the new one is noticed", new()[0] == ["d/four"]))
    inventory("a/one", "b/two", "C/Three", extra=["e/five"]); ok.append(("a repo added by hand isn't a star", new()[0] == []))
    with open(done, "w") as f: f.write("date\tstarred_repos\n2026-12-20\t411\n")
    try: new(); stopped = False
    except SystemExit: stopped = True
    ok.append(("a file with only the number, as before 2026-12-28, stops the run", stopped))
ok.append(("our own file can be read", R.last_run()[0] != "never"))
for n, r in ok: print("ok  " if r else "FAIL", n)
sys.exit(not all(r for _, r in ok))
