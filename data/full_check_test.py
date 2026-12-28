"""Test of full_check.py: which answers by hand it names, and when the viewer's code counts as changed. Run after a change to it: python3 data/full_check_test.py. Reads nothing and changes nothing."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import full_check as F
def line(answer, program, compared): return dict(answer=answer, program_answer=program, compared=compared)
def old(answer, program): return dict(answer=answer, program_answer=program)      # results from before the column `compared`
differs, other, test, alone = line("THT", "both", "another answer"), line("THT", "THT", "same answer, other evidence"), line("THT", "THT", "same answer, same evidence"), line("THT", "", "no answer from the program")
bad = []
for name, now, last, want in (
    ("a new entry that differs", differs, None, True), ("somebody has looked at it", differs, differs, False), ("the program finds yet another answer", line("THT", "SMD", "another answer"), differs, True),
    ("the entry has changed", line("", "both", "another answer"), differs, True), ("a test that fails now", differs, test, True), ("the program finds an answer for the first time", differs, alone, True),
    ("the same answer from other evidence", other, alone, True), ("somebody has looked at that too", other, other, False), ("the evidence is another one now", other, test, True),
    ("the program has taken over", test, other, False), ("the program had taken over and has no answer now", alone, test, True),
    ("no answer by the program", alone, differs, False), ("no entry", line("THT", "THT", ""), None, False),
    ("known before the column existed", differs, old("THT", "both"), False), ("never compared before", other, old("THT", "THT"), True)):
    got = F.to_compare({"p1": now}, {"p1": last} if last else {}) == ["p1"]
    if got != want: bad.append(f"{name}: named {got}, want {want}")
build = "# ---- BOM box\nx\n# ---- KiCanvas test\nbox\nKC_JS\n# ---- 3D view\ny\n"
for name, other, same in (("nothing changed", build, True), ("something else changed", build.replace("\ny\n", "\nz\n"), True), ("the viewer changed", build.replace("KC_JS", "KC_JS2"), False)):
    if (F.viewer_code(other) == F.viewer_code(build)) != same: bad.append(f"viewer code, {name}: same is not {same}")
if F.viewer_code("no such part") is not None: bad.append("viewer code: a part that isn't there was found")
print("\n".join(bad) or "full_check_test.py: all fine"); sys.exit(bool(bad))
