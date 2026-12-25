#!/usr/bin/env python3
"""The THT/SMD answers that people worked out, data/components-by-hand.tsv: check them and notice changed documents.

  python3 data/by_hand.py                  check the table. Names each entry with a mistake or a changed document; changes nothing
  python3 data/by_hand.py --write          write the fingerprints that are still empty
  python3 data/by_hand.py --looked p1,p2   somebody has looked at the changed documents of these entries and the answer still holds:
                                           write their new fingerprints
Exit code: 0 all fine, 1 something to look at. What the columns mean: spec/components/switch.md, 'Answers that were worked out by hand'.

A document is a path in the module's repo at the commit in modules.tsv, or a web address. The fingerprint is the first 12 characters
of the file's hash in that commit, or of the sha256 of the saved page in web-sources.tsv. No document is opened or downloaded, but the list
of a repo's files is fetched if it isn't in the file store yet. Other scripts use problems() and changed(), so the rules stay in one place."""
import csv, os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import repofile
TABLE = os.path.join(HERE, "components-by-hand.tsv")
COLS = "module answer rejected reason documents fingerprints by date".split()
ANSWERS = ("THT", "SMD", "both", "blank")   # blank: somebody left the field empty on purpose
# rejected: the answer of the component program that somebody has checked and found wrong. The report doesn't name it again
BY = ("d", "Claude", "not recorded")
SEP = " | "

def read(path=TABLE):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    if not rows or rows[0] != COLS: raise SystemExit(f"by_hand.py: STOPPED, the columns of {os.path.basename(path)} have to be: {' '.join(COLS)}")
    bad = [n for n, r in enumerate(rows, 1) if len(r) != len(COLS)]
    if bad: raise SystemExit(f"by_hand.py: STOPPED, wrong number of columns in line {', '.join(map(str, bad))} of {os.path.basename(path)}")
    return [dict(zip(COLS, r)) for r in rows[1:]]

def write(rows, path=TABLE):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=os.path.dirname(path), delete=False) as f:
        f.write("".join("\t".join(r) + "\n" for r in [COLS] + [[e[c] for c in COLS] for e in rows]))
    os.chmod(f.name, 0o644); os.replace(f.name, path)

def modules():
    with open(os.path.join(HERE, "modules.tsv"), encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f, delimiter="\t")}
def web_sources():
    with open(os.path.join(HERE, "web-sources.tsv"), encoding="utf-8", newline="") as f:
        return {r["url"]: r["sha256"] for r in csv.DictReader(f, delimiter="\t")}

def parts(text): return text.split(SEP) if text else []

def fingerprint(document, module, web):
    """12 characters, or '' if the document isn't there any more"""
    if re.match("https?://", document): return web.get(document, "")[:12]
    if repofile.for_agents(document): raise SystemExit(f"by_hand.py: STOPPED, {module['id']} names a file addressed to AI agents: {document}")
    repofile.ready(); t = repofile.tree(module["repo"], module["sha"])
    if t is None: raise SystemExit(f"by_hand.py: STOPPED, no list of the files of {module['repo']} at {module['sha']}")
    return (repofile._hash_of(t, document) or "")[:12]

def problems(rows, mods):
    """mistakes in the table itself, as sentences"""
    out, seen = [], set()
    for e in rows:
        i = e["module"]; say = lambda s: out.append(f"{i}: {s}")
        if i in seen: say("has two entries")
        seen.add(i)
        if i not in mods: say("isn't in modules.tsv")
        if e["answer"] not in ANSWERS: say(f"answer '{e['answer']}' isn't one of {', '.join(ANSWERS)}")
        if e["rejected"] and (e["rejected"] not in ANSWERS or e["rejected"] == e["answer"]): say(f"rejected '{e['rejected']}' has to be another answer than '{e['answer']}'")
        if e["by"] not in BY: say(f"by '{e['by']}' isn't one of {', '.join(BY)}")
        if not e["reason"].strip(): say("has no reason")
        if not e["documents"] and e["by"] != "d": say("names no document")
        if e["date"] and not re.fullmatch(r"\d{4}-\d\d-\d\d", e["date"]): say(f"date '{e['date']}' isn't a date such as 2026-12-25")
        if any('"' in v for v in e.values()): say("has a straight double quotation mark, and GitHub can't show the table then")
        if e["fingerprints"] and len(parts(e["fingerprints"])) != len(parts(e["documents"])): say("needs one fingerprint for each document")
    return out

def changed(rows, mods, web):
    """[(entry, document, what happened)] for each document that isn't the one the answer rests on"""
    out = []
    for e in rows:
        if e["module"] not in mods: continue
        docs = parts(e["documents"]); old = parts(e["fingerprints"]) or [""] * len(docs)
        for d, f in zip(docs, old):
            now = fingerprint(d, mods[e["module"]], web)
            if not now: out.append((e, d, "isn't there any more, or never was"))
            elif not f: out.append((e, d, "has no fingerprint yet: --write"))
            elif f != now: out.append((e, d, "has changed since somebody looked"))
    return out

def main(a):
    if a and not (a == ["--write"] or a[0] == "--looked" and len(a) == 2): sys.exit(__doc__)
    rows, mods, web = read(), modules(), web_sources()
    bad = problems(rows, mods)
    if a and not bad:
        ids = set(a[1].split(",")) if a[0] == "--looked" else {e["module"] for e in rows if not e["fingerprints"]}
        if ids - {e["module"] for e in rows}: sys.exit(f"by_hand.py: STOPPED, no entry for {', '.join(sorted(ids - {e['module'] for e in rows}))}")
        for e in rows:
            if e["module"] in ids:
                new = [fingerprint(d, mods[e["module"]], web) for d in parts(e["documents"])]
                if all(new): e["fingerprints"] = SEP.join(new)   # otherwise changed() names the missing document
        write(rows)
    moved = [] if bad else changed(rows, mods, web)
    for s in bad: print(s)
    for e, d, s in moved: print(f"{e['module']} ({e['answer']}): {d} {s}")
    print(f"{len(rows)} entries, {len(bad)} with a mistake, {len({e['module'] for e, _, _ in moved})} with a document to look at")
    return 1 if bad or moved else 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
