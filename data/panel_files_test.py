#!/usr/bin/env python3
"""panel_files.py on small lists of its own (no network): python3 data/panel_files_test.py"""
import csv, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import panel_files as P
ok = []; many = [f"g/panel-{n}.gbr" for n in range(9)] + ["panel, new.kicad_pcb"]
def m(i, panel, basis): return {"id": i, "repo": "a/b", "panel": panel, "panel_basis": basis}
def there(repo): return {*many, "a.svg", "b.svg"}
good = m("p9", "6HP · kicad + gerbers", "measured | " + P.sentence(many) + " | svg by panel outline: x.svg")
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, "panel-files.tsv"); P.save({"p10": ["b.svg"], "p9": many, "p2": [" a.brd"]}, f)
    ok.append(("the whole list comes back, in its order, with a comma or a space in a name", P.read(f) == {"p2": [" a.brd"], "p9": many, "p10": ["b.svg"]}))
    P.save({"p10": [], "p2": ["c.dxf"]}, f); ok.append(("a new run replaces only its own modules", P.read(f) == {"p2": ["c.dxf"], "p9": many}))
ok.append(("the sentence names eight files and says how many there are", P.sentence(many).startswith("panel files (10): ") and P.sentence(many).endswith("panel-7.gbr ...")))
ok.append(("a list that fits", P.problems([good], {"p9": many}, there) == []))
renamed = P.problems([good], {"p9": many[:-1] + ["panel, newer.kicad_pcb"]}, there)
ok.append(("generate.py stops: the tenth file, which the sentence doesn't name, isn't in the repo any more", len(renamed) == 1 and "panel, newer.kicad_pcb" in renamed[0]))
ok.append(("every file of our own list is in the saved list of its repo", not [p for p in P.problems(list(csv.DictReader(open(os.path.join(P.HERE, "modules.tsv"), encoding="utf-8", newline=""), delimiter="\t")))]))
for name, mods, lists in (("a file is missing in the list", [good], {"p9": many[:-1]}), ("the list is missing", [good], {}), ("a list for a module without panel files", [m("p1", "6HP", "stated")], {"p1": ["a.svg"]}),
                          ("a module that doesn't exist", [], {"p1": ["a.svg"]}), ("another file than in the sentence", [m("p1", "6HP · svg", P.sentence(["a.svg"]))], {"p1": ["b.svg"]}),
                          ("a file twice", [m("p1", "6HP · svg", P.sentence(["a.svg"] * 2))], {"p1": ["a.svg"] * 2})):
    ok.append((f"generate.py stops: {name}", len(P.problems(mods, lists, there)) == 1))
for n, r in ok: print("ok  " if r else "FAIL", n)
sys.exit(not all(r for _, r in ok))
