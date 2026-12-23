#!/usr/bin/env python3
"""Tests for board_backups.py: python3 data/board_backups_test.py. Real names from data/trees/ unless marked 'made up'."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import board_backups as B
bad = 0; n = 0
def ok(what, got, want):
    global bad, n; n += 1
    if got != want: bad += 1; print(f"FAILED {what}\n   got  {got!r}\n   want {want!r}")
def side(path, *current):
    """'skip', 'kept' or None (not a backup at all) for one file beside the current files"""
    s, k = B.split([path, *current], [path, *current]); return "skip" if path in s else "kept" if path in k else None
# --- a dated zip whose board is there
for z, cur in [
    ("LFO/LFO-backups/LFO-2022-04-10_141012.zip", "LFO/LFO.kicad_pcb"),                                            # KiCad, p38
    ("production/backups/psu_2025-12-11_12-27-40.zip", "psu.kicad_pcb"),                                            # JLCPCB plugin, p535
    ("PSU - Filter-backups/PSU - Filter-2022-03-06_000608.zip", "PSU - Filter.kicad_pcb"),                          # spaces and a hyphen, p264
    ("Dual Timbre_v1.1-backups/Dual Timbre_v1.1-2025-06-08_112446.zip", "Dual Timbre_v1.1.kicad_pcb"),               # a version, p351
    ("production/backups/bergman_303_vcf_v0.02_2025-03-30_22-14-56.zip", "bergman_303_vcf_v0.02.kicad_pcb"),         # p221
    ("sycamore/sycamore/sycamore-backups/sycamore-2024-03-19_191908.zip", "sycamore/sycamore.kicad_pcb"),            # board in another folder, p760
    ("Fjöl/fjöl-backups/fjöl-2022-05-10_095220.zip", "Fjöl/fjöl.kicad_pcb"),                                         # accents, made up
    ("a-backups/a-2024-01-02_030405-2025-06-07_080910.zip", "a-2024-01-02_030405.kicad_pcb"),                        # a date in the project name, made up
]: ok(z, side(z, cur), "skip")
# --- a dated zip whose board is not there stays
for z, *cur in [
    ("CVADC-backups/CVADC-2023-01-01_120000.zip", "CVADC.kicad_pro", "CVADC.kicad_sch"),                             # a project without a board, p1110
    ("output stage-backups/output stage-2024-01-29_152140.zip", "supra_board.kicad_pcb"),                            # another project's board, p376
    ("production/backups/bergman_303_vcf_2025-03-30_19-19-34.zip", "bergman_303_vcf_v0.02.kicad_pcb"),               # board under another name, p221
    ("P-backups/DaisyDelayHardware_Panel_Posh-2024-07-17_231540.zip", "DaisyDelayHardware_Panel.kicad_pcb"),         # a longer name, p1123
    ("frontpanel-backups/frontpanel-2022-03-19_161415.zip", "frontpanel(1).kicad_pcb"),                              # p851
    ("x-backups/lfo-2022-04-10_141012.zip", "midi_lfo.kicad_pcb"),                                                   # the end of another name, made up
    ("x-backups/lfo-2022-04-10_141012.zip", "old-backups/lfo.kicad_pcb"),                                            # that board is a backup too, made up
    ("backup/lfo_2022-04-10.zip", "lfo.kicad_pcb"),                                                                  # a date but no time, made up
    ("backup/lfo-2022-04-10_14-1012.zip", "lfo.kicad_pcb"),                                                          # neither program's form, made up
    ("core-backup/production/vco-core.zip", "vco-core.kicad_pcb"),                                                   # no date (p536 also has a current zip of that name)
]: ok(z, side(z, *cur), "kept")
# --- a maker's dated zip outside a backup folder is never a backup
for z, cur in [
    ("Uksed/Uksed v47_2025-08-21.zip", "Uksed/Uksed v47.kicad_pcb"),
    ("EasyEDA_Project/Project_USB-C-PD Eurorack PSU Inductor_2020-12-07_19-14-40.zip", "Project_USB-C-PD Eurorack PSU Inductor.kicad_pcb"),
    ("Gerber_precision-adder-new-better-front-v2.1_2020-09-27_11-06-03.zip", "Gerber_precision-adder-new-better-front-v2.1.kicad_pcb"),
    ("gerbers/LFO-2022-04-10_141012.zip", "LFO.kicad_pcb"),                                                          # even in KiCad's own form, made up
]: ok(z, side(z, cur), None)
# --- d's rule of 2026-09-28 for loose copies
ok("same name", side("core-BACKUP/core/vco-core.kicad_pcb", "core/vco-core.kicad_pcb"), "skip")
ok("only copy", side("fjol-backups/fjol-2022-05-10_095220/fjol.kicad_pcb", "top.kicad_pcb"), "kept")
# --- a dated folder is a dated zip, unzipped
D = "Hardware/fjol-backups/fjol-2022-05-10_095220/"
for z, cur, want in [
    (D + "fjol 2.kicad_pcb", "Hardware/fjol.kicad_pcb", "skip"),                                                     # p851
    (D + "fjöl.pretty/x.kicad_mod", "Hardware/fjol.kicad_pcb", "skip"),
    (D + "frontpanel/frontpanel-backups/frontpanel-2022-03-19_161415/frontpanel.kicad_pcb", "Hardware/fjol.kicad_pcb", "skip"),   # a backup in a backup
    (D + "fjol 2.kicad_pcb", "Hardware/fjol-top.kicad_pcb", "kept"),                                                 # that board is not there, made up
    ("fjol-backups/2022/fjol 2.kicad_pcb", "fjol.kicad_pcb", "kept"),                                                # no such folder name, made up
    ("releases/fjol-2022-05-10_095220/fjol 2.kicad_pcb", "fjol.kicad_pcb", None),                                    # not under a backup folder, made up
    ("fjol-2022-05-10_095220/backup/other.kicad_pcb", "fjol.kicad_pcb", "kept"),                                     # the dated folder is outside it, made up
]: ok(z, side(z, cur), want)
ok("board outside the file filter", B.split(["b/x-backups/x-2022-04-10_141012.zip"], ["b/x.kicad_pcb"]), (["b/x-backups/x-2022-04-10_141012.zip"], []))
# --- the remark
Z = [f"A/LFO-backups/LFO-{d}.zip" for d in ("2025-02-23_154414", "2022-04-10_141012", "2025-02-23_152517")]
ok("no backups", B.note([], [], ["a.kicad_pcb"]), "")
ok("set aside", B.note(Z, [], []), "; backup copy not counted (current board present): 3 zips LFO-backups/LFO-2022-04-10_141012.zip to LFO-2025-02-23_154414.zip")
ok("one zip", B.note(Z[:1], [], []), "; backup copy not counted (current board present): LFO-backups/LFO-2025-02-23_154414.zip")
ok("not read", B.note([], Z[:1], ["b.kicad_pcb"]), "; backup copy not counted (no current board of that name, and a KiCad board inside a zip cannot be read): LFO-backups/LFO-2025-02-23_154414.zip")
ok("really counted", B.note([], Z[:1], Z[:1]), "; backup counted - no current board of that name: LFO-backups/LFO-2025-02-23_154414.zip")
ok("loose board, not counted", B.note([], ["b-backup/x.kicad_pcb"], []), "; backup copy not counted (no current file of that name): b-backup/x.kicad_pcb")
ok("files the detector never counts", B.note(["b-backup/x.kicad_sch", "b-backup/fp-lib-table"], ["b-backup/plot.pdf"], []), "")
# rerun_rows.py must see every remark as the detector's own, and a hand-written note after it as a person's
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rerun_rows.py"), encoding="utf-8").read(); g = {"re": re}
exec(src[src.index("MACHINE = re.compile("):src.index("TALLY = ")] + src[src.index("def hand_note("):src.index("def counted(")], g)
full = B.note(Z, ["c-backups/c-2022-04-10_141012.zip", "b-backup/x.kicad_pcb", "b-backup/y.brd"], ["b-backup/y.brd"])
ok("four remarks", full.count("; backup "), 4)
hand = " - counted by hand (v28 reads both; user 2026-12-22)"
ok("no hand note", g["hand_note"](full), ""); ok("hand note after the remarks", g["hand_note"](full + hand), hand)
ok("hand note after one group of zips", g["hand_note"](B.note(Z, [], []) + hand), hand)
print(f"{n - bad} of {n} passed"); sys.exit(bool(bad))
