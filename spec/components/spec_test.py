#!/usr/bin/env python3
"""Tries the examples in spec-beta.md, crutch-beta.md and assembly-grade-after-beta.md (what changes after the beta) on the program.   python3 spec/components/spec_test.py [FOLDER]
FOLDER holds examples.py (default data/components), with one function in RUN for each heading '### Examples: `name(inputs)`'.
Exit code 0: every example gives the result on the page, or its function isn't in RUN yet and is named as not built; 1: one doesn't, a word list is damaged, a table of examples isn't found, the page and file-types.tsv disagree about an extension, or spec-beta.md doesn't link to a crutch; 3: there is no program yet."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "data", "components")

def examples(text):
    """(name, inputs, result) of every example. If there are several columns with results in front of the remark, ' | ' stands between them"""
    for name, inputs, table in re.findall(r"^### Examples: `(\w+)\((.*?)\)`\n\n((?:\|.*\n)+)", text, re.M):
        head, _, *rows = [[c.strip().strip("`") for c in row.strip("|").split("|")] for row in table.strip().split("\n")]
        n = len(inputs.split(",")); end = head.index("Remark") if "Remark" in head else len(head)
        for cells in rows: yield name, cells[:n], " | ".join(cells[n:end])

page, crutches, new = (open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("spec-beta.md", "crutch-beta.md", "assembly-grade-after-beta.md"))
wrong, tried = [], [*examples(page), *examples(crutches), *examples(new)]
for f in sorted(os.listdir(os.path.join(HERE, "lists"))):
    rows = [l.split("\t") for l in open(os.path.join(HERE, "lists", f), encoding="utf-8").read().splitlines()]
    if any(len(r) != len(rows[0]) for r in rows) or len({r[0] for r in rows[1:]}) != len(rows)-1: wrong.append(f"lists/{f}: a word is there twice, or a field is missing")
names = {"Interactive BOM (iBOM)": "iBOM"}
can = {r[0]: r[2].split(", ") for r in (l.split("\t") for l in open(os.path.join(HERE, "lists", "file-types.tsv"), encoding="utf-8").read().splitlines())}
for kind, ends in re.findall(r"^\| ([^|]+) \| ([^|]*`\.\w+`[^|]*) \| [^|]+ \|$", page, re.M):
    for e in re.findall(r"`\.(\w+)`", ends):
        if names.get(kind, kind).lower() not in [k.lower() for k in can.get(e, [])]: wrong.append(f"the page says that .{e} can be '{kind}', lists/file-types.tsv doesn't")
for name in re.findall(r"^### Examples: `(\w+)", page + "\n" + crutches + "\n" + new, re.M):
    if name not in [t[0] for t in tried]: wrong.append(f"the examples for {name} weren't found: their table has to follow the heading directly")
for title in re.findall(r"^## (.+)$", crutches, re.M):
    if f"(crutch-beta.md#{re.sub(r'[^a-z0-9 -]', '', title.lower()).replace(' ', '-')})" not in page: wrong.append(f"spec-beta.md doesn't link to the crutch '{title}'")
there = os.path.exists(os.path.join(CODE, "examples.py"))
if there:
    sys.path.insert(0, CODE); from examples import RUN
    for name in sorted({t[0] for t in tried} - set(RUN)): print(f"not built yet: {name}")
    for name, inputs, want in tried:
        if name not in RUN: continue
        got = RUN[name](*inputs)
        if got != want: wrong.append(f"{name}({' | '.join(inputs)}) gives '{got}', the page says '{want}'")
print(f"{len(tried)} examples" + ("" if there else ", not tried: there is no program yet"), *wrong, sep="\n")
sys.exit(1 if wrong else 0 if there else 3)
