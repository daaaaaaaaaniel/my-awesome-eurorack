#!/usr/bin/env python3
"""Does kicad_parts.py read names, references and values in full? Run after any change to it or to derive_bom.py's
footprint_texts(): python3 data/kicad_parts_test.py"""
import os, subprocess, sys
PAD = '(pad 1 thru_hole circle (at 0 0) (size 1 1)) (pad 2 thru_hole circle (at 1 0) (size 1 1))'
CASES = [   # footprint block, expected line, row
    (f'(module "main board:DIL 16" (layer F.Cu) (fp_text reference IC5 (at 0 0)) (fp_text value 74HC595N (at 0 0)) {PAD})',
     "main board:DIL 16\tIC5\ttht\t2\t74HC595N", "p275: a space in the library name hid 10 of 12 DIP chips"),
    (f'(module R_0805 (layer F.Cu) (fp_text reference R1 (at 0 0)) (fp_text value "47k (was 62k)" (at 0 0)) {PAD})',
     "R_0805\tR1\ttht\t2\t47k (was 62k)", "p397: a bracket in the value"),
    (f'(footprint "x:jack" (layer "F.Cu") (fp_text reference "tri x" (at 0 0)) (fp_text value "Jack_Output" (at 0 0)) {PAD})',
     "x:jack\ttri x\ttht\t2\tJack_Output", "p397: a space in the reference"),
    (f'(footprint "x:LED 5mm" (layer "F.Cu") (property "Reference" "D1" (at 0 0)) (property "Value" "100k 1%" (at 0 0)) {PAD})',
     "x:LED 5mm\tD1\ttht\t2\t100k 1%", "KiCad 7 and later"),
]
reader = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kicad_parts.py")
board = "(kicad_pcb (version 4)\n" + "\n".join(c[0] for c in CASES) + ")"
got = subprocess.run([sys.executable, reader], input=board.encode(), stdout=subprocess.PIPE, check=True).stdout.decode().splitlines()
bad = [f"{row}: got {g!r}" for g, (_, want, row) in zip(got, CASES) if g != want]
if len(got) != len(CASES): bad.append(f"{len(got)} footprints read, not {len(CASES)}")
print("\n".join(bad + [f"{len(CASES) - len(bad)} of {len(CASES)} cases pass"])); sys.exit(bool(bad))
