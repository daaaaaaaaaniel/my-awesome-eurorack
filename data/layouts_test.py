#!/usr/bin/env python3
"""layouts.py on file names and .diy texts from our repos (no network): python3 data/layouts_test.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import layouts as L
diy = lambda board: lambda p: f"<project><org.diylc.components.boards.{board}/></project>".encode(); none = lambda p: None; ok = []
for name, file, read, want in (("a PDF named stripboard", "m/Bumm Bumm Garage EG II V0.1 Stripboard Layout.pdf", none, ["stripboard"]), ("with plus signs (p606)", "m/lfo+stripboard+layout.jpg", none, ["stripboard"]),
        ("perfboard is protoboard here", "m/MS20_PCB_Perfboard.pdf", none, ["protoboard"]), ("a .diy file says it inside", "m/unbuffered mixer.diy", diy("PerfBoard"), ["protoboard"]),
        ("... also when its name says something else", "m/perfboard.diy", diy("VeroBoard"), ["stripboard"]), ("a .diy file without a copy: by its name", "m/veroboard.diy", none, ["stripboard"]),
        ("a photo of it on a breadboard", "m/breadboard-prototype.jpg", none, ["breadboard"]), ("Fritzing's breadboard drawing", "m/candelabra_bb.jpg", none, ["breadboard"]), ("... but not any name with bb", "m/abb.jpg", none, []), ("the panel for a stripboard build", "m/Converter Stripboard 0.1 Panel.pdf", none, []),
        ("an ordinary board with such a name", "m/Eurorack_breadboard_PSU_ad.brd", none, []), ("a program", "m/tools/ProtoBoardGenerator.exe", none, []),
        ("a picture in a panel's folder", "m/x_panel/breadboard.svg", none, []), ("a photo of a prototype", "m/exits proto.jpg", none, []), ("firmware", "m/firmware/breadboard.md", none, [])):
    ok.append((name, sorted(L.found([file], "m", read)) == want))
ok.append(("the module's own folder doesn't count", L.found(["Stripboard panel builds/a/x.pdf"], "Stripboard panel builds/a", none) == {}))
for n, r in ok: print("ok  " if r else "FAIL", n)
sys.exit(not all(r for _, r in ok))
