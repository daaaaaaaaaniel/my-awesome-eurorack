#!/usr/bin/env python3
"""Does no page for visitors contain a text of developer mode? Build the website first: python3 site/build.py
  python3 site/developer_test.py"""
import csv, glob, html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOCS = os.path.join(ROOT, "docs")
E = json.load(open(os.path.join(DOCS, "developer.json"), encoding="utf-8"))
# what an answer rests on can name the same files as the evidence, so only our own remarks are looked for
secret = {i: [t for about, t in L if about.split(": ")[-1] in {"module", "creator", "type", "license", "schematic", "layout", "components", "bom", "link", "notes", "build_notes", "prototype", "panel", "photo", "build"} or about == "waits for d's decision"] for i, L in E.items()}
wrong, n = [], 0
for p in glob.glob(os.path.join(DOCS, "**", "*.html"), recursive=True):
    name = os.path.relpath(p, DOCS); text = open(p, encoding="utf-8").read()
    if name == "developer.html":
        if 'name="robots" content="noindex"' not in text: wrong.append("developer.html doesn't ask search engines to leave it out")
        continue
    n += 1; seen = html.unescape(text)
    if "developer.html" in seen or "developer.json" in seen: wrong.append(f"{name} links to developer mode")
    if text.count("developer.js?v=") != 1: wrong.append(f"{name} doesn't load developer.js once")
    m = re.search(r'data-module="(p\d+)"', text)
    if "<dt>Creator</dt>" in text: wrong.append(f"{name} says how we know the maker, which is only for developers (d 2026-12-28)")
    for t in secret.get(m.group(1), []) if m else [t for L in secret.values() for t in L] if name == "index.html" else []:
        if t in seen: wrong.append(f"{name} shows a text that is only for developers: {t[:80]}")
with open(os.path.join(ROOT, "data", "modules.tsv"), encoding="utf-8", newline="") as f: M = list(csv.DictReader(f, delimiter="\t"))
wrong += [f"{m['id']}: developer mode doesn't say how we know the maker" for m in M if m["creator_basis"] and ["how we know the maker", m["creator_basis"]] not in E.get(m["id"], [])]
print("\n".join(wrong[:20]) or f"developer_test.py: {n} pages for visitors, none shows one of {sum(map(len, secret.values()))} texts for developers"); sys.exit(bool(wrong))
