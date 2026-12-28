#!/usr/bin/env python3
"""file_evidence.py: which links `schematic?` may hold (no network): python3 data/file_evidence_test.py"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import file_evidence as F
R = "https://github.com/a/b/blob/main/"; ok = []
def refused(value, link="https://github.com/a/b", sha="213f9f9"): return bool(F.schematic_link_problem({"schematic": value, "link": link, "sha": sha}))
for name, value, want in (("blank", "", False), ("x", "x", False), ("n/a", "n/a", False), ("a PDF", R + "m/main.pdf", False), ("a picture", R + "m/sch.PNG", False),
        ("a PDF made from a .sch file", R + "m/main.sch.pdf", False), ("a PDF with a page number", R + "m/main.pdf#page=2", False),
        ("Eagle or KiCad 5 (p891)", "https://github.com/little-scale/eurorack/blob/master/4000-series/4022_counter.sch", True),
        ("... with spaces and brackets (p914)", R + "TINRS%20-%20Tuesday%20%28third%20batch%29.sch", True), ("KiCad 6", R + "m/main.kicad_sch", True), ("a board", R + "m/main.brd", True),
        ("EasyEDA", R + "m/SCH_main.json", True), ("DipTrace", R + "m/main.dch", True), ("Fritzing", R + "m/main.fzz", True), ("a zip", R + "m/main.zip", True), ("a zip, with ?raw=true", R + "m/main.zip?raw=true", True)):
    ok.append((name, refused(value) == want))
ok.append(("a web page that shows the schematic itself", not refused("https://a.org/vcf/", link="https://a.org/vcf/", sha="sha256:0123456789ab")))
for name, u, sha in (("a design file that is also the link of the module", R + "x.sch", "213f9f9"), ("... in a row from a web page", R + "x.sch", "sha256:0123456789ab"), ("a page that is also the link, but the row is from a repo", "https://a.org/vcf/", "213f9f9")):
    ok.append((name, refused(u, link=u, sha=sha)))
with open(os.path.join(F.HERE, "modules.tsv"), encoding="utf-8", newline="") as f: M = list(csv.DictReader(f, delimiter="\t"))
ok.append(("every link in our table", not [m["id"] for m in M if F.schematic_link_problem(m)]))
with open(os.path.join(F.HERE, "generate.py"), encoding="utf-8") as f: ok.append(("generate.py asks", "schematic_link_problem(m)" in f.read()))
for n, r in ok: print("ok  " if r else "FAIL", n)
sys.exit(not all(r for _, r in ok))
