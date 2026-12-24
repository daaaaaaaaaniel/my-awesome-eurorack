#!/usr/bin/env python3
"""Tries the examples in spec.md on the program.   python3 spec/components/spec_test.py [FOLDER]
FOLDER holds examples.py (default data/components), with one function in RUN for each heading '### Examples: `name(inputs)`'.
Exit code 0: every example gives the result on the page; 1: one doesn't, or a word list is damaged; 3: there is no program yet."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "data", "components")

def examples(text):
    """(name, inputs, result) of every example"""
    for name, inputs, table in re.findall(r"^### Examples: `(\w+)\((.*?)\)`\n\n((?:\|.*\n)+)", text, re.M):
        for row in table.strip().split("\n")[2:]:
            cells = [c.strip().strip("`") for c in row.strip("|").split("|")]; n = len(inputs.split(","))
            yield name, cells[:n], cells[n]

wrong, tried = [], list(examples(open(os.path.join(HERE, "spec.md"), encoding="utf-8").read()))
for f in sorted(os.listdir(os.path.join(HERE, "lists"))):
    rows = [l.split("\t") for l in open(os.path.join(HERE, "lists", f), encoding="utf-8").read().splitlines()]
    if any(len(r) != len(rows[0]) for r in rows) or len({r[0] for r in rows}) != len(rows): wrong.append(f"lists/{f}: a word is there twice, or a field is missing")
there = os.path.exists(os.path.join(CODE, "examples.py"))
if there:
    sys.path.insert(0, CODE); from examples import RUN
    for name, inputs, want in tried:
        got = RUN[name](*inputs)
        if got != want: wrong.append(f"{name}({' | '.join(inputs)}) gives '{got}', the page says '{want}'")
print(f"{len(tried)} examples" + ("" if there else ", not tried: there is no program yet"), *wrong, sep="\n")
sys.exit(1 if wrong else 0 if there else 3)
