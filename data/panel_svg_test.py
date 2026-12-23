#!/usr/bin/env python3
"""Tests for the panel outline drawn in an SVG (svg_drawn in panel_photos.py, 2026-12-23). Run after any change to it:
  python3 data/panel_svg_test.py"""
import os, sys
sys.argv.append("--no-content-check"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panel_photos as P
A4 = '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">%s</svg>'
CASES = [   # what, svg, HP values expected
    ("rectangle on an A4 page (Chronos)", A4 % '<rect x="9" y="9" width="30" height="128.5"/>', [6]),
    ("path, moved and scaled", A4 % '<g transform="translate(5,5) scale(2)"><path d="m 1,1 h 20 v 64.25 h -20 z"/></g>', [8]),
    ("turned on its side (Eurorack-pcbs VCO)", A4 % '<rect x="9" y="9" width="128.5" height="40"/>', [8]),
    ("turned with rotate()", A4 % '<rect width="30" height="128.5" transform="rotate(90 50 50)"/>', [6]),
    ("two halves of one page, the same width (6hp psu)", A4 % '<rect width="30.48" height="128.5"/><rect x="30.48" width="30.48" height="128.5"/>', [6]),
    ("two panels of different widths: no answer (MiniVerb v1.1)", A4 % '<rect width="39.86" height="128.36"/><rect x="50" width="20" height="128.5"/>', []),
    ("four separate lines (a KiCad plot)", A4 % '<path d="M0 0 L30 0"/><path d="M30 0 L30 128.5"/><path d="M30 128.5 L0 128.5"/><path d="M0 128.5 L0 0"/>', [6]),
    ("Illustrator: 72 px to the inch", '<!-- Generator: Adobe Illustrator --><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 800"><rect width="85.04" height="364.25"/></svg>', [6]),
    ("Inkscape 0.91: 90 px to the inch", '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="i" inkscape:version="0.91 r1"><rect width="106.3" height="455.31"/></svg>', [6]),
    ("hidden, or only a clipping shape", A4 % '<defs><rect width="30" height="128.5"/></defs><rect style="display:none" width="30" height="128.5"/>', []),
    ("a circuit board, not panel height", A4 % '<rect width="28" height="108"/>', []),
]
bad = 0
for what, svg, want in CASES:
    got = [P.to_hp(w, h)[1] for w, h in P.svg_drawn(svg)]
    if got != want: bad += 1; print(f"FAIL {what}: {got}, expected {want}")
print(f"{len(CASES) - bad}/{len(CASES)} passed"); sys.exit(1 if bad else 0)
