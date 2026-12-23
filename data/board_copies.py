#!/usr/bin/env python3
"""Which boards of a module repeat another one? (detector v30, d 2026-12-23: 'this is a bug')
  python3 data/board_copies.py DIR PATH [PATH ...]     DIR/1, DIR/2 ... hold the parts of each PATH, as part_class.py reads them;
                                                       a value in the 6th column (Eagle, EasyEDA) is for this script only

components.sh adds up the boards of a module, so parts drawn in two files counted twice: a second copy of the board (p284,
p754), or the whole design beside the two halves it was cut into (p300, p356). A board is left out when
 1. at least 90% of its parts are on a larger board under the same reference and footprint, half of them or more with the
    same value too (one half of p300 has other resistor values); or
 2. its parts are, by value and footprint, exactly those of the larger board that are left once the boards already left out
    for it are taken away (board-B of p356 has other references).
Measured on the 198 modules with 2+ boards, by reference and footprint: copies and halves share 92-100%, different boards at most
87% (p413 Input and Output; 28% with the value). Not caught: p918, versions of one board that write their values differently
(99%, 26% with the value). Of two equal boards the one with the shorter path stays.

stdout: the numbers of the boards left out, then one line for the basis: 'left.brd (on larger.brd), ...'"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from part_class import classify

def parts(path):
    """(reference, footprint, value) of every part; holes, logos, wire pads and the like are no parts"""
    out = []
    for l in open(path, encoding="utf-8", errors="replace").read().split("\n"):
        name, ref, mount, pads, value, value6 = (l.split("\t") + [""] * 6)[:6]
        if name and classify(name, ref, mount, pads, value) != "notpart": out.append((ref, name, value or value6))
    return out

def copies(boards, paths):
    """-> {number of a board to leave out: number of the board that has its parts}, numbered from 0"""
    kept, rest, out = [], {}, {}
    for i in sorted(range(len(boards)), key=lambda i: (-len(boards[i]), len(paths[i]), paths[i])):
        b = boards[i]; bought = Counter(p[1:] for p in b)
        for k in kept:
            same = sum((Counter(b) & Counter(boards[k])).values())
            placed = sum((Counter(p[:2] for p in b) & Counter(p[:2] for p in boards[k])).values())
            if b and (placed >= .9 * len(b) and same >= .5 * len(b) or bought == rest[k]):
                out[i] = k; rest[k] = rest[k] - bought; break
        else: kept.append(i); rest[i] = bought
    return out

if __name__ == "__main__":
    folder, *paths = sys.argv[1:]
    out = copies([parts(os.path.join(folder, str(n))) for n in range(1, len(paths) + 1)], paths)
    names = [os.path.basename(p) for p in paths]
    names = [p if names.count(n) > 1 else n for p, n in zip(paths, names)]   # two files of one name: say which
    print(*(i + 1 for i in sorted(out))); print(", ".join(f"{names[i]} (on {names[out[i]]})" for i in sorted(out)))
