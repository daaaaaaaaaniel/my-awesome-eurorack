#!/usr/bin/env python3
"""Tests of data/public_text.py (the texts for visitors) and data/file_evidence.py (the evidence for layout and schematic).
  python3 data/public_text_test.py"""
import public_text as P, file_evidence as F

REFUSED = {
    # the notes of 2026-12-27 that led to this check
    "row until 2026-12-27: V1.0": "a date of ours",
    "the build guide is 68 MB, so we keep no copy": "we, our or us",
    "schematic and layout corrected 2026-12-27, they were the Tulip's": "a date of ours",
    # and what our tables used to say
    "user: d 2026-09-28 00:08: the GitHub account odeliy is the maker Noise Reap": "d or Claude as a person",
    "MCU board proprietary per user": "d or Claude as a person",
    "bench tool; d ruled IN": "d or Claude as a person",
    "the maker's drawing was chosen; d's choice, and it's fine": "d or Claude as a person",
    "added by hand (data/photo-includes.tsv): LINFront.png": "a file of ours",
    "see STATE.md": "a file of ours",
    "repo microresearch/ERD (as the other rows of this repo)": "a word of ours",
    "README 'Gate Delay'; handwritten row 24": "a word of ours",
    "board files are .pcb (not read by the detector)": "a word of ours",
    "The program says 'both', from the schematic.": "our program as somebody who acts",
    "A script counted 180 SMD parts": "our program as somebody who acts",
    "shares its folder with p597": "a module number",
}
ALLOWED = [
    "", "See alt. version: EuroPi (surface-mount)",
    "The README says 'designed for a single row' and 'we built it, d is the distance'.",                     # makers may write all of this
    'README "updated 2026-11-02 by our user: thanks"',
    "Two rows of pins, an envelope detector, and the user manual.", "The two boards are connected with a row of headers.",
    "There are two board files for the program DesignSpark PCB (.pcb).", "a VCA with 3 dB, 5 V p-p and a 2N3904",
    "drums/check.py in the maker's repo", "measured 39.86 x 128.36 mm outline in hw/panel_p12.svg", "The README is from 2025-02-02.",
    "Connect GND to d.1 and leave D open", "the maker's board, the designer's BOM and the kit's guide",
    "The editor of this table knows that the GitHub account odeliy belongs to Noise Reap."]

def main():
    bad = []
    for t, n in REFUSED.items():
        if n not in [x for x, _ in P.problems(t)]: bad.append(f"not refused as {n!r}: {t}")
    bad += [f"refused, but it is allowed: {t} {P.problems(t)}" for t in ALLOWED if P.problems(t)]
    m = {"id": "p1", "notes": "", "for_developers": "open panel: 12HP? | module: d, 2026-12-20: 'yes'"}
    if P.check_module(m): bad.append(f"entries: {P.check_module(m)}")
    for wrong in ("d said yes", "module: one | two", "Panel: x"):
        if not P.check_module(dict(m, for_developers=wrong)): bad.append(f"entry not refused: {wrong}")
    # --- evidence for layout and schematic ---
    doc = lambda name, kind, used="yes", why="", reason="": {"document": name, "kind": kind, "used": used, "why": why, "reason": reason, "local_repo": "a/b"}
    mod = dict(id="p1", repo="a/b", sha="abc", module_dir=".", layout="kicad + gerbers", schematic="x", layout_basis="", schematic_basis="")
    D = [doc("x_v2.kicad_pcb", "board"), doc("x_v1.kicad_pcb", "board", "no", "old version"), doc("g.zip", "gerbers"), doc("x.kicad_sch", "schematic")]
    new, wrong = F.find([mod], {"p1": D})
    if new != {("p1", "layout_basis"): "Files: KiCad x_v2.kicad_pcb (older version: x_v1.kicad_pcb); gerbers g.zip", ("p1", "schematic_basis"): "Files: x.kicad_sch"} or wrong: bad.append(f"evidence: {new} {wrong}")
    done = dict(mod, layout_basis=new["p1", "layout_basis"], schematic_basis=new["p1", "schematic_basis"])
    if F.find([done], {"p1": D})[0]: bad.append("evidence: a second run changes something")
    own = dict(done, layout_basis="The panel is a board too. | Files: KiCad old.kicad_pcb")      # a sentence by somebody stays, our part is replaced
    if F.find([own], {"p1": D})[0]["p1", "layout_basis"] != "The panel is a board too. | " + done["layout_basis"]: bad.append("evidence: a sentence by somebody was lost")
    names = dict(done, layout_basis="Use x_v2.kicad_pcb. The gerbers are in g.zip.")
    if F.find([names], {"p1": D})[0]: bad.append("evidence: files are named twice")
    if [w[1] for w in F.find([mod], {"p1": D[:1] + D[3:]})[1]] != ["layout_basis"]: bad.append("evidence: missing gerbers aren't reported")
    if [w[1] for w in F.find([dict(mod, layout="")], {"p1": D})[1]] != ["layout_basis"]: bad.append("evidence: a board without a value in layout isn't reported")
    keep = F.files_of; F.files_of = lambda m: ["a/x.pcb", "a/y.md"]      # DesignSpark PCB: the component program doesn't list these files
    got = F.find([dict(mod, layout="designspark", schematic="")], {"p1": []})
    if got[0].get(("p1", "layout_basis")) != "Files: DesignSpark PCB a/x.pcb" or got[1]: bad.append(f"evidence for designspark: {got}")
    F.files_of = keep
    blank, keep = dict(mod, layout="", schematic=""), F.files_of      # blank cells get a sentence too, and it stays the same in the next run
    for files, lay, sch in ((["README.md"], F.NO_LAYOUT, "No schematic file was found for this module."), (["a.pdf", "b.pcb"], "contain a board: b.pcb", "shows the schematic: a.pdf")):
        F.files_of = lambda m: files
        got = F.find([blank], {"p1": []})[0]
        if not got["p1", "layout_basis"].endswith(lay) or not got["p1", "schematic_basis"].endswith(sch): bad.append(f"evidence for blank cells: {got}")
        if F.find([dict(blank, **{c: t for (_, c), t in got.items()})], {"p1": []})[0]: bad.append("evidence for blank cells: a second run changes something")
    F.files_of = keep
    print("\n".join(bad) or f"public_text_test.py: all {len(REFUSED) + len(ALLOWED) + 15} checks passed"); return bool(bad)
if __name__ == "__main__": raise SystemExit(main())
