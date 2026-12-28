#!/usr/bin/env python3
"""component_results.py: do the results fit our tables, and the two new cells: python3 data/component_results_test.py"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import by_hand, component_results as C
ok = []
g = lambda board, grade, reason="": dict(board=board, grade=grade, reason=reason)
for name, lines, want in (
    ("one board: only the grade", [g("hw/main.kicad_pcb", "cpl-ready")], "cpl-ready"),
    ("two boards: each with its name", [g("main.kicad_pcb", "parts-identified"), g("x/control.kicad_pcb", "no-smd")], "main: parts-identified, control: no-smd"),
    ("a board without a grade: the reason", [g("main.brd", "cpl-ready"), g("control.brd", "", "missing")], "main: cpl-ready, control: missing"),
    ("only placement files: the grade", [g("", "cpl-ready")], "cpl-ready"),
    ("nothing to grade: blank", [g("", "", "not available")], ""), ("no line: blank", [], ""),
    ("two boards with one name: the folder too", [g("a/psu.kicad_pcb", "no-smd"), g("b/psu.kicad_pcb", "cpl-ready")], "a/psu: no-smd, b/psu: cpl-ready"),
    ("two boards with one name, in two archives", [g("e/ctl.zip!1-PCB.json", "no-smd"), g("e/main.zip!1-PCB.json", "cpl-ready")], "ctl/1-PCB: no-smd, main/1-PCB: cpl-ready"),
    ("a board in an archive", [g("x.zip!pcb/A.json", "no-smd"), g("x.zip!pcb/B.json", "no-smd")], "A: no-smd, B: no-smd")):
    ok.append((name, C.grade_cell(lines) == want))
ok.append(("a module with generated BOMs: one link to its folder", C.bom_link(dict(module="p1", generated_by_program="generated-boms/p1/a.tsv | generated-boms/p1/b.tsv")).endswith("/data/components/current/generated-boms/p1")))
ok.append(("a module without: blank", C.bom_link(dict(module="p1", generated_by_program="")) == ""))
ok.append(("boards of a new module: from the files that somebody named", C.named(["a.sch", "a.brd"]) == ("a.brd",) and C.named(["a.pdf"]) == ("a.pdf",)))
# On our real list of modules, with made-up results that fit it
with open(os.path.join(C.HERE, "modules.tsv"), encoding="utf-8", newline="") as f: M = list(csv.DictReader(f, delimiter="\t"))
hand = {e["module"]: e for e in by_hand.read()}
import tempfile
C.MADE_FROM = os.path.join(tempfile.mkdtemp(), "made-from.tsv"); C.save_lists(C.lists_now(M))
def fit():
    return {m["id"]: dict(module=m["id"], commit="" if m["sha"].startswith("sha256:") else f'{m["repo"]}@{m["sha"]}', by=e["by"] if (e := hand.get(m["id"])) else "program",
                          answer=e["answer"].replace("blank", "") if e else "SMD", reason_by_hand=e["reason"] if e else "", compared="no answer from the program" if e else "") for m in M}
ok.append(("results that fit: nothing to say", C.problems(M, fit()) == []))
i = next(m["id"] for m in M if m["id"] not in hand and not m["sha"].startswith("sha256:")); h = next(iter(hand))
def says(change, what): A = fit(); change(A); p = C.problems(M, A); return len(p) == 1 and what in p[0]
ok.append(("a module without results", says(lambda A: A.pop(i), f"{i} has no results")))
ok.append(("results from another commit", says(lambda A: A[i].update(commit=A[i]["commit"].split("@")[0] + "@0000000"), "@0000000")))
ok.append(("results without a commit", says(lambda A: A[i].update(commit=""), "don't say which commit")))
ok.append(("results from a repo that we don't know", says(lambda A: A[i].update(commit="no/such@1234567"), "nothing about this repo")))
ok.append(("results of a module that we don't have", says(lambda A: A.update(p0=dict(A[i], module="p0")), "p0")))
ok.append(("an answer by hand that has changed since", says(lambda A: A[h].update(reason_by_hand="another"), h)))
ok.append(("the program has taken over", not C.problems(M, {**fit(), h: {**fit()[h], "by": "program", "compared": "same answer, same evidence"}})))
ok.append(("a new answer by hand that the results don't know", says(lambda A: A[h].update(by="program", reason_by_hand="", compared=""), h)))
other = [dict(m, module_dir="another") if m["id"] == i else m for m in M]; typed = [dict(m, type="another", photos="x") for m in M]
ok.append(("a module with another folder: the list has changed", C.changed_lists(other) == ["modules.tsv"]))
ok.append(("a new type doesn't concern the program", C.changed_lists(typed) == []))
C.save_lists(dict(C.lists_now(M), **{"module-files.tsv": "0"})); p = C.problems(M, fit())
ok.append(("a changed list: named", len(p) == 1 and p[0].startswith("module-files.tsv has changed")))
os.unlink(C.MADE_FROM); ok.append(("never saved: all lists count as changed", len(C.changed_lists(M)) == len(C.LISTS)))
for name, r in ok: print("ok  " if r else "FAIL", name)
sys.exit(0 if all(r for _, r in ok) else 1)
