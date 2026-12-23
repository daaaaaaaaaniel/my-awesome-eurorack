#!/usr/bin/env python3
"""Read a .kicad_pcb on stdin; print one line per footprint: <footprint>\t<reference>\t<smd|tht|none>\t<pads>\t<value>.

Handles KiCad v5 `(module …)` and v6+ `(footprint "…")`, with the reference in
`(fp_text reference "Q1" …)` (v5/v6) or `(property "Reference" "Q1" …)` (v7+).
Mounting (v27) comes from the footprint's own pads, as eagle_parts.py and ibom_parts.py do: any `smd` pad -> smd;
else any `thru_hole` pad -> tht; else (only np_thru_hole / connect pads, or none) -> none. <pads> counts smd and
thru_hole pads. Before v27 only the footprint name was read, and names that matched no package pattern were dropped.
v29: names and references that hold a space are read in full ('control board:DIL16' was read as 'control').
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from derive_bom import footprint_texts
txt = sys.stdin.read()
starts = [m.start() for m in re.finditer(r'\((?:footprint|module) "?[^" )]', txt)]
for a, b in zip(starts, starts[1:] + [len(txt)]):
    body = txt[a:b]
    name, ref, val = (x.strip().replace("\t", " ") for x in footprint_texts(body))
    kinds = re.findall(r'\(pad +(?:"[^"]*"|\S+) +(smd|thru_hole|np_thru_hole|connect)\b', body)
    mt = "smd" if "smd" in kinds else ("tht" if "thru_hole" in kinds else "none")
    print(f"{name}\t{ref}\t{mt}\t{len([k for k in kinds if k in ('smd', 'thru_hole')])}\t{val}")
