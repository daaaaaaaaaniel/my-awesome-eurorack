#!/usr/bin/env python3
"""Bulk-run helper 2/2: apply review decisions to the drafts from data/cards.py.

  python3 data/commit_chunk.py data/drafts/decisions.jsonl

One JSON object per line, keyed by the card number "k":
  {"k":1, "do":"row", "type":"VCO", "type_basis":"README ...", <any draft column to override>}
  {"k":1, "do":"row", "module_name":"X (SMD)", "files":["hw/x_smd.kicad_pcb", "hw/x_smd.kicad_sch"], ...}
                                             # which files are the module's: needed if its folder holds several modules or builds
                                             # (one decision for each). Also: files_repo + files_folder (its files are in another repo),
                                             # same_hardware (it only differs from this module in its firmware), files_note (why)
  {"do":"files", "module":"p10", "files":[...]}   # an older module that shares its folder with a new one from now on
  {"k":2, "do":"skip", "reason":"firmware only, no hardware"}          # -> data/skips.tsv
  {"k":3, "do":"ruling", "q":"IN or OUT?", "evidence":"..."}             # -> data/needs-ruling.tsv
A card with no decision line is left for the next chunk. Rows get the next free p-ids.
Which text belongs in notes, build_notes, the columns ending in _basis and for_developers: at the top of data/public_text.py. Any other
key is refused, so that no text gets lost, and so is our internal wording in a column that visitors read.
"files" go into data/module-files.tsv (module_files.py). The THT/SMD answer isn't written here: it comes from the component program,
see the commands that are printed at the end.
"""
import csv, json, os, re, subprocess, sys
from datetime import date
import module_files, public_text, repofile
from find_boms import BOMDIR, BOMF

HERE = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10**8)
drafts = {d["k"]: d for d in json.load(open(os.path.join(HERE, "drafts", "current.json")))}
dec = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip() and not l.lstrip().startswith("#")]

from urllib.parse import quote
branch, pin = {}, {}
for l in open(os.path.join(HERE, "inventory.tsv"), encoding="utf-8"):
    f = l.rstrip("\r\n").split("\t")
    if len(f) >= 7: branch[f[1]] = f[6]; pin[f[1]] = f[5]
mp = os.path.join(HERE, "modules.tsv")
with open(mp, encoding="utf-8", newline="") as f:
    rd = csv.DictReader(f, delimiter="\t"); cols = rd.fieldnames; mods = list(rd)
nid = max(int(m["id"][1:]) for m in mods if re.fullmatch(r"p\d+", m["id"])) + 1

new, skips, rulings, defers, bad, said = [], [], [], [], [], {}
for x in dec:
    if x["do"] == "files": said[x["module"]] = x; continue
    d = drafts.get(x["k"])
    if not d: bad.append(f"k={x['k']}: no such card"); continue
    if x["do"] == "skip":
        skips.append([d["repo"], d["module_dir"], x["reason"]]); continue
    if x["do"] == "defer":
        defers.append([d["repo"], d["module_dir"], x["reason"]]); continue
    if x["do"] == "ruling":
        rulings.append([d["repo"], d["module_dir"], x["q"], x.get("evidence", d["link"]), date.today().isoformat()]); continue
    row = {c: "" for c in cols}
    row.update({k: v for k, v in d.items() if k in cols})
    for k in ("filter", "pool"):
        if k in x: bad.append(f"k={x['k']}: '{k}' is no longer used. Name the files of the module in 'files'")
    for k in sorted(x.keys() - set(cols) - {"k", "do", "filter", "pool"} - set(module_files.FIELDS)):
        bad.append(f"k={x['k']}: '{k}' is no column of modules.tsv. " + {"components": "The THT/SMD answer comes from the component program. An answer worked out by hand goes into data/components-by-hand.tsv",
                   "followup": "It was split up: data/public_text.py says which text belongs where"}.get(k, "See the top of data/public_text.py"))
    row.update({k: v for k, v in x.items() if k in cols})
    if "module_dir" in x and "link" not in x and x["module_dir"] not in (".", ""):   # moved row -> link its folder
        import urllib.parse
        br = next((l.rstrip("\r\n").split("\t")[6] for l in open(os.path.join(HERE, "inventory.tsv"), encoding="utf-8") if l.split("\t")[1:2] == [d["repo"]]), "HEAD")
        row["link"] = f"https://github.com/{d['repo']}/tree/{br}/" + urllib.parse.quote(x["module_dir"])
    if row["schematic"].startswith("path:"):
        row["schematic"] = f"https://github.com/{d['repo']}/blob/{branch[d['repo']]}/{quote(row['schematic'][5:], safe='/')}"
    if "files" in x and "bom" not in x:      # its folder holds several modules: a BOM there can belong to another one (p1069, 2026-12-27)
        row["bom"] = "y" if any(BOMF.search(os.path.basename(p)) or BOMDIR.search(p) for p in x["files"]) else "-"
    for need in ("module_name", "type", "type_basis", "creator"):
        if not row[need].strip(): bad.append(f"k={x['k']}: {need} empty")
    row["id"] = f"p{nid}"; nid += 1
    bad += public_text.check_module(row)
    new.append(row)
    if any(x.get(k) for k in module_files.FIELDS): said[row["id"]] = x
with open(os.path.join(HERE, "components-skips.tsv"), encoding="utf-8", newline="") as f: ruled_out = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
listed, wrong = module_files.add(module_files.read(), mods, new, said, module_files.in_repo(pin), ruled_out)
bad += wrong
if bad:
    print("NOT APPLIED:\n  " + "\n  ".join(bad))
    if wrong: print("The new modules would get these numbers: " + ", ".join(f"{r['id']} = {r['module_name']}" for r in new))
    sys.exit(1)
# Panel and photo columns (d 2026-09-26 16:52): filled for every new row by panel_photos.py
if new and "panel" in cols:
    files = {e["module"]: e["files"] for e in listed}
    inp = "".join("\t".join([r["id"], r["repo"], r.get("module_dir") or ".", "", re.sub(r"[\t\r\n]+", " ", r["module_name"]), files.get(r["id"], "")]) + "\n" for r in new)
    pp = subprocess.run(["python3", os.path.join(HERE, "panel_photos.py")], input=inp, capture_output=True, text=True, timeout=900)
    if pp.returncode: sys.exit(f"commit_chunk.py: nothing written - {pp.stderr.strip()[-300:]}")
    repofile.show_notes(pp.stderr); pp = pp.stdout
    got = {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in pp.splitlines() if l.strip()}
    for r in new:
        o = got.get(r["id"])
        if o: r["panel"], r["panel_basis"], r["photos"], r["photos_basis"], r["build"], r["build_basis"] = (v.replace('"', "'") for v in o[1:7])
if listed != module_files.read(): module_files.write(listed)
with open(mp, "a", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n"); w.writerows(new)
for name, rows, hdr in (("skips.tsv", skips, "repo\tmodule_dir\treason\n"),
                        ("needs-ruling.tsv", rulings, "repo\tmodule_dir\tquestion\tevidence\tdate\n"),
                        ("deferred.tsv", defers, "repo\tmodule_dir\treason\n")):
    if not rows: continue
    p = os.path.join(HERE, name)
    if not os.path.exists(p): open(p, "w").write(hdr)
    with open(p, "a", encoding="utf-8", newline="") as f:
        for r in rows: f.write("\t".join(v.replace("\t", " ").replace("\n", " ") for v in r) + "\n")
# a decided key leaves the deferred list (rows, skips, rulings; a new defer keeps it)
done = {(r[0], r[1]) for r in skips + rulings} | {(r["repo"], r["module_dir"]) for r in new} | {(drafts[x["k"]]["repo"], drafts[x["k"]]["module_dir"]) for x in dec if x["do"] == "row"}
dp = os.path.join(HERE, "deferred.tsv")
if os.path.exists(dp):
    L = open(dp, encoding="utf-8").read().splitlines()
    keep = [L[0]] + [l for l in L[1:] if tuple(l.split("\t")[:2]) not in done or any(tuple(d[:2]) == tuple(l.split("\t")[:2]) for d in defers)]
    last = {tuple(l.split("\t")[:2]): i for i, l in enumerate(keep)}          # a re-defer replaces the old reason
    keep = [l for i, l in enumerate(keep) if i == 0 or last[tuple(l.split("\t")[:2])] == i]
    if len(keep) != len(L): open(dp, "w", encoding="utf-8").write("\n".join(keep) + "\n")
subprocess.run(["python3", os.path.join(HERE, "runlist.py")], capture_output=True)
print(f"rows +{len(new)} ({new[0]['id']}..{new[-1]['id']})" if new else "rows +0", f"| skips +{len(skips)} | rulings +{len(rulings)} | deferred +{len(defers)}")
if new:
    ids = ",".join(r["id"] for r in new)
    print(f"next: 1. docker/run.sh python3 data/generate.py\n      2. python3 data/get_documents.py {ids}   (which documents have no copy here yet. Downloading them needs d's yes)\n"
          "      3. if something was downloaded, the first command again\n"
          "      4. python3 data/file_evidence.py --write   (the evidence for layout and schematic, from the files that the component program found)\n"
          "      5. python3 data/generate.py --table-only")
