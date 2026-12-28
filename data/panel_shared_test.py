#!/usr/bin/env python3
"""Tests for folders that hold several modules (own_files in panel_photos.py, 2026-12-23): which file belongs to which
module. Run after any change to it:  python3 data/panel_shared_test.py"""
import os, sys
sys.argv.append("--no-content-check"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panel_photos as P
B = lambda *b: b
FOLDERS = [   # modules (id, name, board files), then file -> the modules it belongs to
    ([("a", "2xVCA", B("2xVCA.brd")), ("b", "2xVCA (SMD)", B("2xVCA_SMD.brd"))],
     {"Panels/2xVCA-1.0-8HP-base-panel-holes-engraving.svg": "a", "Panels/2xVCA_SMD_6HP_panel.svg": "b", "README.md": ""}),
    ([("a", "4520 Divider", B("4520_divider.brd")), ("b", "234 Sync Clock Divider", B("234_sync_clock_divider.brd")), ("c", "Trigger", B("trigger.brd"))],
     {"4520-1.0-6HP-panel.svg": "a", "234-1.0-4HP-panel.svg": "b", "trigger-1.0-6HP-panel.svg": "c"}),
    ([("a", "VU (SMD)", B("VU_Main.kicad_pcb")), ("b", "VU (THT)", B("VU_Main_THT.kicad_pcb"))],                 # two versions, one panel
     {"kicad/VU_Panel.kicad_pcb": "ab", "assembled/VU_THT_Assembled_Front_F.jpg": "b"}),
    ([("a", "Four Monks Expander 1 (mix lvl)", ""), ("b", "Passive Attenuator", B("Passive Attn.brd")), ("c", "Passive Mult", B("Passive Mult.brd"))],
     {"Four Monks Expander 1 (mix lvl) PANEL.brd": "a", "Passive Attn PANEL.brd": "b", "Passive Mult PANEL.brd": "c"}),
    ([("a", "009 Gate Sequencer", B("main_pcb.kicad_pcb")), ("b", "030 Euclidean", B("main_pcb.kicad_pcb"))],       # one board for both
     {"panel/hagiwo_double_seq.kicad_pcb": "ab"}),
    ([("a", "On its own", "")], {"anything.svg": "a"}),
]
bad = n = 0
for k, (mods, files) in enumerate(FOLDERS):
    for i, name, boards in mods: P.add_module(i, f"test/{k}", ".", name, boards)
    got = {i: P.own_files(i, f"test/{k}", ".", list(files)) for i, _, _ in mods}
    for f, want in files.items():
        n += 1; have = "".join(i for i, _, _ in mods if f in got[i])
        if have != want: bad += 1; print(f"FAIL {f}: goes to {have or 'none'}, expected {want or 'none'}")
# a panel file that names nobody: versions of one circuit share it, but only if one of them has a printed board (2026-12-28)
for k, mods, want in (("lfo", [("x1", "util LFO", "kicad + gerbers"), ("x2", "util LFO (stripboard)", "stripboard")], "x1x2"),
                      ("mix", [("x3", "Mixer (mix)", "kicad"), ("x4", "Mixer (simplemix)", "kicad")], ""), ("two", [("x5", "VCA", "kicad"), ("x6", "VCO", "stripboard")], "")):
    for i, name, lay in mods: P.LAYOUT[i] = lay; P.add_module(i, "test/" + k, ".", name, B(name + ".kicad_pcb"))
    n += 1; have = "".join(i for i, _, _ in mods if P.own_files(i, "test/" + k, ".", ["faceplate.dxf"]))
    if have != want: bad += 1; print(f"FAIL {k}: the nameless panel goes to {have or 'none'}, expected {want or 'none'}")
# whose panel a folder in skips.tsv is
M = [dict(id="p1", module_name="Bonk Daddy (2HP)"), dict(id="p2", module_name="Bonk Daddy"), dict(id="p3", module_name="amissio")]
for why, want in (("BonkDaddy 2HP panel PCB", "p1"), ("BonkDaddy panel PCB", "p2"), ("panel folder for amissio; rowed at p3", "p3"), ("front panel r3.3 - panel, no row", None),
                  ("panel of an older version of p3", None), ("blank panel", None), ("panels only for p1 and p2", None), ("same board as p3, and the panel", None)):
    n += 1; have = P.panel_of(why, M)
    if have != want: bad += 1; print(f"FAIL reason {why!r}: {have}, expected {want}")
# the width that a README states, without panel files
P.MODS = [dict(repo="o/one", id="y1")] + [dict(repo="o/two", id=i) for i in ("y2", "y3")]
for text, want in (("# 30hp Drumkit module", "30HP"), ("Width: 6HP\nStill 6 HP", "6HP"), ("12hp on an Intellijel 1U rack.", "1U 12HP"), ("The old 4HP module. Now 6HP", ""), ("No width", ""),
                   ("fits into a Moog 60 HP skiff", ""), ("* https://example.com/kit-gate-sequencer-12hp/", ""), ("A 4HP module for the [Daisy 8HP](https://x.y/z)", "")):
    n += 1; P.fetch = lambda *a: text.encode(); have = P.stated_width("o/two", "m", "m/", ["m/README.md"])[0]
    if have != want: bad += 1; print(f"FAIL README {text!r}: {have or 'nothing'}, expected {want or 'nothing'}")
n += 1; P.fetch = lambda *a: b"5HP"
if P.stated_width("o/two", "m", "m/", ["m/a.md"]) != ("", ""): bad += 1; print("FAIL the README of a repo with several modules was used for one of them")
print(f"{n - bad}/{n} passed"); sys.exit(1 if bad else 0)
