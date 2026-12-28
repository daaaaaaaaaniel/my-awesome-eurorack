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
BOARDS = [   # what, file, content, HP expected
    ("lines of no length far away (Hagiwo 009/030)", "a.kicad_pcb", "(gr_line (start 0 0) (end 29.95 0) (layer Edge.Cuts)) (gr_line (start 29.95 0) (end 29.95 128.45) (layer Edge.Cuts)) (gr_line (start 1518 1518) (end 1518 1518) (layer Edge.Cuts))", 6),
    ("an old KiCad .brd (ERD/SIR)", "a.brd", "PCBNEW-BOARD Version 1\n$DRAWSEGMENT\nPo 0 0 0 16000 0 150\nDe 28 0 900 0 0\n$EndDRAWSEGMENT\n$DRAWSEGMENT\nPo 0 16000 0 16000 50600 150\nDe 28 0 900 0 0\n$EndDRAWSEGMENT\n", 8),
]
def dxf(*boxes): return "0\nSECTION\n2\nENTITIES\n" + "".join(f"0\nLWPOLYLINE\n8\n{layer}\n10\n{x}\n20\n0\n10\n{x + w}\n20\n{h}\n" for layer, x, w, h in boxes) + "0\nENDSEC\n0\nEOF\n"
BOARDS += [
    ("a DXF with notes beside the panel, on a layer of their own (util LFO)", "a.dxf", dxf(("0", 0, 29.85, 128.5), ("Notes", 60, 40, 150)), 6),
]
# a small shape in a DXF is as high as a 1U panel, but isn't one (analog logic module)
if any(P.to_hp(w, h) for w, h in P.dxf_parts([l.strip() for l in dxf(("0", 0, 60, 90), ("Object", 0, 20, 39.6)).splitlines()])): bad += 1; print("FAIL a small shape in a DXF counts as a 1U panel")
for what, name, text, want in BOARDS:
    got = [P.to_hp(w, h) for w, h in P.measure(name, text.encode())]
    if [g for g in got if g and g[1]] != [("3U", want)]: bad += 1; print(f"FAIL {what}: {got}, expected {want}")
CASES += BOARDS
import zlib
PDFS = [   # what, page contents in points, HP expected
    ("a rectangle on a bigger page (Panels/FP_CLK.pdf)", "q 1 0 0 1 20 20 cm 0 0 56.69 364.25 re S Q", [4]),
    ("two long sides as separate lines (Mixer/faceplate.pdf)", "9 9 m 9 373.25 l S 136.8 9 m 136.8 373.25 l S", [9]),
    ("four long sides: two panels on the page (p574)", "9 9 m 9 373 l S 123 9 m 123 373 l S 271 9 m 271 373 l S 280 9 m 280 373 l S", []),
    ("only a frame for clipping (p491)", "0 0 56.69 364.25 re W n", []),
]
for what, page, want in PDFS:
    got = [P.to_hp(w, h)[1] for w, h in P.pdf_drawn(b"%PDF-1.4\nstream\n" + zlib.compress(page.encode()) + b"\nendstream")]
    if got != want: bad += 1; print(f"FAIL {what}: {got}, expected {want}")
CASES += PDFS
print(f"{len(CASES) - bad}/{len(CASES)} passed"); sys.exit(1 if bad else 0)
