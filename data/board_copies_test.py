#!/usr/bin/env python3
"""Does board_copies.py leave out the right boards? Run after any change to it: python3 data/board_copies_test.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from board_copies import copies
def board(refs, value="10k", footprint="R_0805"): return [(r, footprint, value) for r in refs.split()]
A, B = board("R1 R2 R3 R4 R5 R6"), board("J1 J2 J3 J4", "PJ301M", "Jack")
CASES = [   # boards {path: parts}, paths left out, what it stands for
    ({"x-board.brd": A + B, "x.brd": A + B}, ["x-board.brd"], "p754: two copies; the shorter path stays"),
    ({"x.brd": A + B, "a.brd": A, "b.brd": B}, ["a.brd", "b.brd"], "p748: a whole board beside its halves"),
    ({"x.brd": A + B, "a.brd": A, "b.brd": board("U1 X1 X2 X3", "PJ301M", "Jack")}, ["a.brd", "b.brd"], "p356: board-B has other references"),
    ({"x.brd": A + B, "b.brd": board("U1 X1 X2 X3", "PJ301M", "Jack")}, [], "other references, and not all that is left: a board of its own"),
    ({"x.brd": A + B, "a.brd": board("R1 R2 R3") + board("R4 R5 R6", "12k")}, ["a.brd"], "p300: newer values on half of the parts"),
    ({"x.brd": A + B, "a.brd": board("R1 R2") + board("R3 R4 R5 R6", "1M")}, [], "p413: parts numbered alike, other values"),
    ({"main.brd": A + B, "ctrl.brd": board("R1 R2 R3 R4 R5 R6", "10k", "R_Axial")}, [], "p243: parts numbered alike, other footprints"),
    ({"main.brd": A + B, "io.brd": A + board("J7 J8 J9", "PJ301M", "Jack")}, [], "p919: only two thirds are shared"),
    ({"x.brd": A + B, "panel.brd": B}, ["panel.brd"], "p1090: a panel file that repeats the board's jacks"),
    ({"x.brd": A, "empty.brd": []}, [], "a file without parts repeats nothing"),
]
bad = 0
for boards, want, row in CASES:
    paths = list(boards); got = [paths[i] for i in sorted(copies(list(boards.values()), paths))]
    if got != want: bad += 1; print(f"FAIL {row}: left out {got}, expected {want}")
print(f"{len(CASES) - bad} of {len(CASES)} cases pass"); sys.exit(bool(bad))
