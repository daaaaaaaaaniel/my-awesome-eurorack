#!/usr/bin/env python3
"""Tests for folders that hold several modules (own_files in panel_photos.py, 2026-12-23): which file belongs to which
module. Run after any change to it:  python3 data/panel_shared_test.py"""
import os, sys
sys.argv.append("--no-content-check"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panel_photos as P
B = lambda *b: f"eagle packages (files={len(b)}: {', '.join(b)}): smd=1"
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
    for i, name, basis in mods: P.add_module(i, f"test/{k}", ".", name, basis)
    got = {i: P.own_files(i, f"test/{k}", ".", list(files)) for i, _, _ in mods}
    for f, want in files.items():
        n += 1; have = "".join(i for i, _, _ in mods if f in got[i])
        if have != want: bad += 1; print(f"FAIL {f}: goes to {have or 'none'}, expected {want or 'none'}")
print(f"{n - bad}/{n} passed"); sys.exit(1 if bad else 0)
