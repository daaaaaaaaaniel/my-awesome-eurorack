#!/usr/bin/env python3
"""Which modules an open question for d is about.

A question in data/needs-ruling.tsv is about every module of the table that has the same repo and the same folder as the question. If
several modules share the folder, it is about all of them: the repo of p142 has all its modules in one folder. If no module has this
folder, the question is about something that isn't in the table. A module number in the question's text is only for people, and no
program reads it (d 2026-12-28). generate.py uses this file for data/to-look-at.tsv. Test: python3 data/questions_test.py"""
import collections, csv, os
TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "needs-ruling.tsv")
def place(row): return row["repo"], row["module_dir"].strip("/") or "."      # the root of a repo is written '.' or left blank
def read(mods, path=TABLE):
    """[(question, [module, ...]), ...] in the order of the table. mods: the rows of modules.tsv"""
    at = collections.defaultdict(list)
    for m in mods: at[place(m)].append(m["id"])
    with open(path, encoding="utf-8", newline="") as f: return [(q, at.get(place(q), [])) for q in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]
