#!/usr/bin/env python3
"""Bring the table up to date: eurorack-open-source.csv, enrichment-audit.md and data/to-look-at.tsv, from data/modules.tsv and the
results of the component program.

  docker/run.sh python3 data/generate.py     fill the input of the component program, run it, then build the table (about 4 minutes
                                             if nothing has changed, 11 from nothing), and say what has changed
  python3 data/generate.py --table-only      only build the table, from the results that are there. For changes that have nothing to
                                             do with components, such as a new type. Stops if the results don't fit modules.tsv
  --skip-recheck                             go on although new starred repos came in since the last recheck (this run only)

What is about components comes only from the program (data/component_results.py): the columns components, assembly grade and
generated BOM. Everything else is a projection of modules.tsv: the columns of the table, the evidence (type_basis, layout_basis ...) for
the audit and the website, and for_developers, which only we need. data/public_text.py says which text belongs where, and refuses our
internal wording in every column that visitors read. data/file_evidence.py writes the evidence for layout and schematic into
modules.tsv, and this script starts it in every run. data/to-look-at.tsv lists everything that d or an agent should look at. The website shows it in developer
mode. The first 13 columns of the header and legend are copied as bytes
from data/handwritten-origin.csv, the archive of the 26 rows the table started with (retired d 2026-10-24).
"""
import csv, io, re, shutil, subprocess, sys, os
if set(sys.argv[1:]) - {"--table-only", "--skip-recheck"}: sys.exit(__doc__)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The handwritten rows as last published (header, legend, 24 module rows), archived when they were retired
# (d 2026-10-24: retirement step 4). Only its first two lines - header and legend - still reach the CSV.
ARCHIVE = "data/handwritten-origin.csv"
# New starred repos -> first look again at the ones left out 'for now' (d 2026-12-20). data/recheck.py writes
# data/recheck-done.tsv (date, number of starred repos in the inventory) when every change it found is recorded.
# --skip-recheck bypasses the refusal for this one run only (d: 'give an option to bypass because it could slow down work').
def recheck_due():
    with open(os.path.join(REPO, "data", "inventory.tsv"), encoding="utf-8") as f:
        stars = sum(1 for l in f if l.split("\t")[0].isdigit())
    done = os.path.join(REPO, "data", "recheck-done.tsv")
    last = open(done, encoding="utf-8").read().splitlines()[1].split("\t") if os.path.exists(done) else ["never", "0"]
    return (stars - int(last[1]), last[0]) if stars > int(last[1]) else None
_due = recheck_due()
if _due:
    _msg = f"{_due[0]} starred repo(s) added since the last recheck ({_due[1]})"
    if "--skip-recheck" not in sys.argv:
        raise SystemExit(f"generate.py: {_msg}. Run the recheck first: python3 data/recheck.py\n"
                         "  (to go on without it, for this run only: python3 data/generate.py --skip-recheck)")
    print(f"REMINDER: recheck skipped for this run - {_msg}; still to do: python3 data/recheck.py")
sys.path.insert(0, os.path.join(REPO, "data")); import backup_files, component_results as results, file_evidence, public_text
COLS = ["creator","module_name","type","license","schematic","layout","components","link","notes","prototype","panel","photos","build"]
# 10th column (user, 2026-09-26): "prototype" - X when the repo clearly labels the build a prototype /
# untested, ? when the wording is ambiguous, blank otherwise. The legend row reads "X | ?".
PROTO_LEGEND = "X | ?"
# 11th and 12th columns (d, 2026-09-26 16:52): "Panel" - HP and the panel's source files
# ("12HP · kicad + gerbers", "1U 12HP · kicad", "HP ? · svg"; blank = no panel files) and "photo" -
# space-separated /blob/ links to photos and renders. Filled by data/panel_photos.py for every row.
EXTRA_HEAD = ["Panel", "photo", "build guide"]   # "build guide": d 2026-09-26 17:11
EXTRA_LEGEND = ["NHP · kicad | eagle | easyeda | gerbers | svg | dxf | ai | pdf | fpd | 3D", "links", "links"]
# 14th column (d 2026-12-28): what somebody who builds or buys the module has to know, such as known faults. Empty for most modules
NOTE_HEAD, NOTE_LEGEND = ["build notes"], ["known faults, traps, parts that you need from elsewhere"]
# 15th and 16th columns (d 2026-12-24, names and places 2026-12-25 'ok'): the assembly grade of each board, and one link to the
# BOMs that the component program made. The archive has no header for them, so they are added here.
PROGRAM_HEAD = ["assembly grade", "generated BOM"]
PROGRAM_LEGEND = ["parts-identified | cpl-ready | needs-cleanup | no-smd", "link"]
# bare "NHP" or "1U NHP": no panel files, HP stated in the module name/folder (0HP d 08:24; name d 09:06), or in a README or build guide (d 2026-12-28)
PANEL_RE = re.compile(r"^(1U )?\d{1,3}HP$|^((1U )?\d{1,3}HP|HP \?) · (kicad|eagle|easyeda|gerbers|svg|dxf|ai|pdf|fpd|3D)( \+ (kicad|eagle|easyeda|gerbers|svg|dxf|ai|pdf|fpd|3D))*$")

# d's hand-picked photos that are full URLs (data/photo-includes.tsv: id, path, basis) - the only photo links
# allowed outside a row's repo
PHOTO_URLS = {}
if os.path.exists(os.path.join(REPO, "data", "photo-includes.tsv")):
    for _l in open(os.path.join(REPO, "data", "photo-includes.tsv"), encoding="utf-8").read().splitlines()[1:]:
        _f = _l.split("\t")
        if len(_f) >= 2 and re.match(r"https?://", _f[1]): PHOTO_URLS.setdefault(_f[0], set()).add(_f[1])

# Web-sourced rows (retirement step 3, d 2026-10-23): a module whose design lives on a web page, not GitHub.
# repo = the page's host, module_dir = its path, sha = 'sha256:' + 12 hex of the bytes read, date = the day
# fetched - all copied from data/web-sources.tsv, written by data/web_fetch.py. Every URL in schematic /
# photos / build must be a link found on the row's page (data/web-links.tsv) and fetched too.
def _tsv(name):
    path = os.path.join(REPO, "data", name)
    return list(csv.DictReader(open(path, newline="", encoding="utf-8"), delimiter="\t")) if os.path.exists(path) else []
WEB_SRC = {r["url"]: r for r in _tsv("web-sources.tsv")}
WEB_LINKS = {}
for _r in _tsv("web-links.tsv"): WEB_LINKS.setdefault(_r["page"], set()).add(_r["link"])
def is_web(m): return m["sha"].startswith("sha256:")

# Type of Module must state a function; everything in this table is a eurorack module
GENERIC_TYPES = {"eurorack module", "module", "synth module", "synthesizer module",
                 "dev platform", "platform", "eurorack", "diy module"}


def _month(updated):
    """'Jul 19, 2024' -> '2024-07' (inventory dates are GitHub's display format)."""
    mm = re.match(r"\s*([A-Za-z]{3})\w* +\d+, +(\d{4})", updated or "")
    if not mm:
        return None
    months = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    return f"{mm.group(2)}-{months.index(mm.group(1).lower())+1:02d}"


def web_errs(m, errs):
    """a web row's link, sha and date are copied from web-sources.tsv; its file links were found on its page"""
    i, u = m["id"], m["link"]
    if u not in (f"https://{m['repo']}/{m['module_dir']}", f"http://{m['repo']}/{m['module_dir']}"):
        errs.append(f"{i}: web row link {u!r} is not https://<repo>/<module_dir>")
    src = WEB_SRC.get(u)
    if not src or src["status"] != "200" or src["found_on"]:
        errs.append(f"{i}: web row link {u!r} is not a fetched page in web-sources.tsv - run data/web_fetch.py"); return
    if m["sha"] != "sha256:" + src["sha256"][:12]:
        errs.append(f"{i}: sha {m['sha']!r} != web-sources.tsv sha256:{src['sha256'][:12]} for {u}")
    if m["date"] != src["fetched"]:
        errs.append(f"{i}: date {m['date']!r} != web-sources.tsv fetched {src['fetched']!r} for {u}")
    s = m["schematic"]
    for v in ([] if s in ("", "x", "n/a") else [s]) + (m.get("photos") or "").split() + (m.get("build") or "").split():
        if v != u and not (v in WEB_LINKS.get(u, ()) and WEB_SRC.get(v, {}).get("found_on") == u
                           and WEB_SRC[v]["status"] == "200"):
            errs.append(f"{i}: {v[:80]} is not a fetched link of {u} - run data/web_fetch.py --from")


def validate(mods):
    """Fail loudly rather than shipping a row that breaks a hard rule."""
    # Pinned SHAs are evidence, so they must come from the harvest, never be typed.
    with open("data/inventory.tsv") as f:
        head_sha = {r["repo"]: r["head_sha"] for r in csv.DictReader(f, delimiter="\t")}
    with open("data/inventory.tsv") as f:
        inv_month = {r["repo"]: _month(r["updated"]) for r in csv.DictReader(f, delimiter="\t")}
    errs = [s for m in mods for s in public_text.check_module(m)]
    seen_id, seen_key = {}, {}
    for m in mods:
        i = m["id"]
        # a row is one buildable variant: the same id, or the same module twice, is a bug
        if i in seen_id: errs.append(f"{i}: duplicate id")
        seen_id[i] = 1
        k = (m["repo"], m["module_dir"], m["module_name"])
        if k in seen_key: errs.append(f"{i}: duplicates {seen_key[k]} ({k})")
        seen_key[k] = i
        if m["date"] and inv_month.get(m["repo"]) and m["date"][:7] != inv_month[m["repo"]]:
            errs.append(f"{i}: date {m['date']!r} disagrees with inventory 'updated' "
                        f"({inv_month[m['repo']]}) for {m['repo']}")
        if is_web(m):
            web_errs(m, errs)
        elif not m["link"].startswith(f"https://github.com/{m['repo']}"):
            errs.append(f"{i}: link {m['link']!r} does not point into {m['repo']}")
        elif m["module_dir"] != "." and "/tree/" not in m["link"] and "/blob/" not in m["link"]:
            errs.append(f"{i}: link is the repo root but the module is in {m['module_dir']!r}")
        owner = m["repo"].split("/")[0]
        if "GitHub owner" in m["creator_basis"] and m["creator"].split(" + ")[-1] != owner:
            errs.append(f"{i}: creator falls back to the GitHub owner but reads "
                        f"{m['creator'].split(' + ')[-1]!r}, not {owner!r} - never prettify handles")
        if not is_web(m) and m["sha"] != head_sha.get(m["repo"]):
            errs.append(f"{i}: sha {m['sha']!r} != inventory head_sha "
                        f"{head_sha.get(m['repo'])!r} for {m['repo']}")
        # schematic?: a deep link to a standalone schematic file (PDF, else image) in the
        # row's repo; "x" only when the schematic is implicit (inside KiCad/Eagle/EasyEDA
        # sources or a zip) and has no path of its own; "n/a" or blank otherwise.
        s = m["schematic"]
        if s not in ("", "x", "n/a") and not is_web(m) and not s.startswith(f"https://github.com/{m['repo']}/blob/"):
            errs.append(f"{i}: schematic {s!r} is neither x / n/a / blank nor a /blob/ link into {m['repo']}")
        if bad := file_evidence.schematic_link_problem(m): errs.append(f"{i}: {bad}")
        t = (m["type"] or "").strip().lower()
        if t in GENERIC_TYPES:
            errs.append(f"{i}: Type of Module {m['type']!r} is generic - state a function")
        pr = m.get("prototype") or ""
        if pr not in ("", "X", "?"):
            errs.append(f"{i}: prototype {pr!r} not in X / ? / blank")
        if pr and not (m.get("prototype_basis") or "").strip():
            errs.append(f"{i}: prototype={pr!r} without a prototype_basis quote")
        pn = m.get("panel") or ""
        if pn and not PANEL_RE.match(pn): errs.append(f"{i}: panel {pn!r} does not read 'NHP · source + source' (or a bare 'NHP', '1U NHP')")
        if pn and not (m.get("panel_basis") or "").strip(): errs.append(f"{i}: panel without panel_basis")
        for u in (m.get("photos") or "").split():
            # an external URL is allowed only when d listed it for this row in data/photo-includes.tsv (d 2026-09-28)
            if not is_web(m) and not u.startswith(f"https://github.com/{m['repo']}/blob/") and u not in PHOTO_URLS.get(m["id"], ()):
                errs.append(f"{i}: photo link outside the row's repo: {u[:80]}")
        for u in (m.get("build") or "").split():
            if not is_web(m) and not re.match(rf"https://github\.com/{re.escape(m['repo'])}/(blob|tree)/", u): errs.append(f"{i}: build-guide link outside the row's repo: {u[:80]}")
        for c in COLS + ["build_notes", "for_developers"]:
            if "\t" in (m.get(c) or "") or "\n" in (m.get(c) or ""):
                errs.append(f"{i}: field {c} contains a tab or newline")
    ids = {m["id"] for m in mods}
    for n, l in enumerate(open("data/bom-links.tsv", encoding="utf-8"), 1):      # a broken line would drop a link without a word (p1160, 2026-12-27)
        if l.strip() and not l.startswith(("#", "id\t")) and (not re.match(r"p\d+\thttps?://\S+\t[^\t]+\t[^\t]*$", l) or l.split("\t")[0] not in ids):
            errs.append(f"bom-links.tsv line {n}: not an id of modules.tsv, an address, a kind and a basis: {l.strip()[:80]!r}")
    if errs:
        raise SystemExit("generate.py: refusing to write\n  " + "\n  ".join(errs))

os.chdir(REPO)
# Header and legend: the archive's first two lines, verbatim (neither holds a newline inside a field).
head = "\n".join(open(ARCHIVE, encoding="utf-8", newline="").read().split("\n")[:2]) + "\n"
_hl = list(csv.reader(io.StringIO(head)))
if len(_hl) != 2 or _hl[0][:2] != ["creator", "Module Name"] or len(_hl[0]) != len(COLS) or len(_hl[1]) != len(COLS):
    raise SystemExit(f"generate.py: {ARCHIVE} lines 1-2 are not the {len(COLS)}-column header and legend")
n_frozen = 2
def _line(row):
    b = io.StringIO(); csv.writer(b, lineterminator="\n").writerow(row); return b.getvalue()
head = "".join(l + "," + _line(x) for l, x in zip(head.splitlines(), (NOTE_HEAD + PROGRAM_HEAD, NOTE_LEGEND + PROGRAM_LEGEND)))

with open("data/modules.tsv") as f:
    mods = list(csv.DictReader(f, delimiter="\t"))
validate(mods)

# --- the component program: its results are the only source for everything about components ---
if "--table-only" not in sys.argv:
    if not shutil.which("pdftotext"):
        raise SystemExit("generate.py: STOPPED, nothing was changed. The component program needs the container: docker/run.sh python3 data/generate.py\n"
                         "  (to build only the table, from the results that are there: python3 data/generate.py --table-only)")
    _lists = results.lists_now(mods)
    for step in ("fill_input.py", "update.py"):
        if subprocess.run([sys.executable, os.path.join("data", "components", step)]).returncode:
            raise SystemExit(f"generate.py: STOPPED, the table wasn't changed: data/components/{step} ended with an error, see above")
    results.save_lists(_lists)
ANSWERS, GRADES, BOMS = results.answers(), results.grades(), results.boms()
_bad = results.problems(mods, ANSWERS)
if _bad:
    raise SystemExit(f"generate.py: STOPPED, the table wasn't changed. The results of the component program don't fit our tables ({len(_bad)}), so {results.RUN}\n  "
                     + "\n  ".join(_bad[:20]) + ("\n  ..." if len(_bad) > 20 else ""))
_new, _wrong = file_evidence.update()      # the evidence for layout and schematic belongs to this script, so nobody has to write it
for m in mods:
    m.update({c: _new[m["id"], c] for c in ("layout_basis", "schematic_basis") if (m["id"], c) in _new})
_refused = [s for m in mods for s in public_text.check_module(m)]
if _refused: raise SystemExit("generate.py: STOPPED, the table wasn't changed. file_evidence.py wrote internal wording:\n  " + "\n  ".join(_refused[:10]))
for m in mods:
    a = ANSWERS[m["id"]]
    m.update(components=a["answer"], grade=results.grade_cell(GRADES.get(m["id"], [])), generated_bom=results.bom_link(BOMS[m["id"]]))
# data/handwritten-map.tsv records which row replaced each handwritten row (hrow = its logical row in the
# archive). Since the switch (d 2026-10-24) the replacements are ordinary rows; the map is a record only.
_hw = {r["id"]: r for r in csv.DictReader(open("data/handwritten-map.tsv"), delimiter="\t")}
_unknown = set(_hw) - {m["id"] for m in mods}
if _unknown: raise SystemExit(f"generate.py: handwritten-map.tsv names ids not in modules.tsv: {sorted(_unknown)}")

# --- CSV: header and legend verbatim, then generated rows ---
TABLE = "eurorack-open-source.csv"
with open(TABLE, encoding="utf-8", newline="") as f: before = list(csv.DictReader(f))
new = head + "".join(_line([m.get(c) or "" for c in COLS + ["build_notes", "grade", "generated_bom"]]) for m in mods)
open(TABLE, "w", encoding="utf-8", newline="").write(new)

# --- audit table, same source ---
def basis(a):
    """what the THT/SMD answer rests on, in one sentence, from the fields of answers.tsv"""
    n = lambda k, w, c="": f"{a[k]} {w}" + (f" ({a[c]} chips)" if c and a[c] not in ("", "0") else "")
    own = "; ".join(x for x in (
        ", ".join([n("smd", "SMD", "smd_chips"), n("tht", "THT", "tht_chips"), n("panel_hardware", "panel hardware")] + ([n("unclear", "unclear")] if a["unclear"] != "0" else [])) if a["smd"] else "",
        f"from the {a['source']}: {', '.join(results.parts(a['documents']))}" if a["source"] else "", a["reason"]) if x)
    if a["by"] == "program": return own
    return f"{a['reason_by_hand'].rstrip('.')}. The program says {a['program_answer'] or 'nothing'}" + (f": {own}" if own else "")
def named(text, most=5):
    """the first files of a list, without automatic copies, hidden files and firmware"""
    p = [f for f in results.parts(text) if not (backup_files.COPY.search(f) or backup_files.FIRM.search(f))]; return ", ".join(p[:most]) + (f" and {len(p) - most} more" if len(p) > most else "")
def cell(s): return (s or "").replace("|","\\|")
lines = [
 "# Enrichment audit","",
 "Generated from `data/modules.tsv` and the results of the component program — the same sources as the CSV rows, so the two cannot disagree.",
 "Row numbers continue the CSV's own numbering. Every non-blank cell traces to a file path or a quoted line.","",
 "`components` comes from the component program (`data/components/`), or from somebody who worked it out by hand (`data/components-by-hand.tsv`). The cell says which. The numbers are those that the program's own answer rests on.","",
 "'For developers' is what only d and agents need: the column `for_developers`, and what the programs couldn't settle. Warnings for builders are in the table itself, in `build notes`.","",
 "| # | Module | Repo @ commit (date) | Type — basis | Layout / schematic | License — basis | Components — call · basis · who | Blanks & why | For developers | Panel — basis |",
 "|---|---|---|---|---|---|---|---|---|---|",
]
for i,m in enumerate(mods, start=n_frozen+1):
    blanks=[]; a = ANSWERS[m["id"]]
    if not m["license"]:    blanks.append(f'`License` — {m["license_basis"] or "not stated"}')
    if not m["components"]: blanks.append(f'`components` — {a["reason_by_hand"] or a["reason"]}')
    if not m["layout"]:     blanks.append(f'`layout` — {m["layout_basis"] or "nobody has written down why"}')
    if not m["schematic"]:  blanks.append(f'`schematic?` — {m["schematic_basis"] or "nobody has written down why"}')
    if not m["notes"]:      pass
    fu = m["for_developers"].replace(" | ", "; ")
    # What the component program couldn't use, or what somebody has to look at
    for k, w in (("new", "new board or schematic, nobody has checked that it belongs to the module"), ("unreadable", "the program can't read"), ("missing", "we have no copy of")):
        if named(a[k]): fu = (f"**{w}**: {named(a[k])}. " + fu).strip()
    if a["look"]: fu = (f"**look at the answer by hand**: {a['look']}. " + fu).strip()
    # Stacked / multi-board modules whose schematic is split over several files (user, 2026-09-26
    # 05:51): the column keeps one link (or x); the complication and every file go in the audit.
    if (m["schematic"].startswith("http") or m["schematic"] == "x") and \
            sum(1 for o in mods if o["repo"] == m["repo"] and o["module_dir"] == m["module_dir"]) == 1:
        tf = os.path.join("data", "trees", m["repo"].replace("/", "_") + ".txt")
        if os.path.exists(tf):
            d = m["module_dir"]
            sch = [x for x in open(tf, encoding="utf-8").read().splitlines()
                   if (d == "." or x.startswith(d + "/")) and re.search(r"\.(pdf|png|jpe?g|svg)$", x, re.I)
                   and (re.search(r"(sch|schem|circuit)", os.path.basename(x), re.I) or re.search(r"schem", os.path.dirname(x), re.I))]
            if len(sch) > 1 and (m["components"] or m["layout"]):
                fu = (f"**schematic split over {len(sch)} files** (stacked/sub-boards or revisions; column links one): "
                      f"{', '.join(os.path.basename(x) for x in sch[:8])}{' ...' if len(sch) > 8 else ''}. " + fu).strip()
    if m.get("prototype"):
        fu = (f"**prototype {m['prototype']}**: {m.get('prototype_basis') or ''}. " + fu).strip()
    if "GitHub owner" in m["creator_basis"]:
        fu = ("creator is the GitHub owner - no brand name found in repo. " + fu).strip()
    # A schematic is the basis for a BOM, so a missing BOM only matters when there is
    # no schematic or EDA source either. "blocks a parts order" was simply untrue.
    has_source = bool(m["schematic"]) or bool(m["layout"])
    if m["bom"] != "y" and not has_source:
        fu = ("**no BOM and no schematic/EDA source** — nothing to derive a BOM from. " + fu).strip()
    lines.append("| {} | {} · {} | `{}` @ `{}` ({}) | {} | {} / sch={} | {} | **{}** · {} · **{}** | {} | {} | {} |".format(
        i, cell(m["creator"]), cell(m["module_name"]), m["repo"], m["sha"], m["date"],
        cell(m["type_basis"]), cell((m["layout"] or "—") + (f" ({m['layout_basis']})" if m["layout"] and m["layout_basis"] else "")), cell((m["schematic"] or "—") + (f" ({m['schematic_basis']})" if m["schematic"] and m["schematic_basis"] else "")),
        cell(m["license_basis"] or "—"), cell(m["components"] or "blank"), cell(basis(a)), a["by"],
        cell("; ".join(blanks) if blanks else "none"), cell(fu),
        cell(((m.get("panel") or "") + " — " + (m.get("panel_basis") or "")) if m.get("panel") else "—")))
open("enrichment-audit.md","w").write("\n".join(lines)+"\n")

# --- everything that d or an agent should look at. The website only shows it, in developer mode (d 2026-12-28) ---
look = []                 # (kind, module, repo, folder, text). A question about possible new modules has no module
with open("data/needs-ruling.tsv", encoding="utf-8", newline="") as f:
    for q in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
        n = re.match(r"(?:Row )?((?:p\d+[ ,]*)+)", q["question"]); by_id = [i for i in re.findall(r"p\d+", n.group(1) if n else "") if i in ANSWERS] or [""]
        look += [("waits for d's decision", i, q["repo"], q["module_dir"], f"{q['question']} ({q['date']})") for i in by_id]
for m in mods:
    a, w = ANSWERS[m["id"]], (m["id"], m["repo"], m["module_dir"])
    look += [("nobody has checked it", *w, e[len("open "):]) for e in public_text.entries(m["for_developers"]) if e.startswith("open ")]
    if a["compared"] == "another answer": look.append(("the program says something else than the answer by hand", *w, f"by hand: {a['answer'] or 'blank'}. The program: {a['program_answer'] or 'no answer'}"))
    if a["look"]: look.append(("a document of an answer by hand has changed", *w, a["look"]))
    blank = "" if a["answer"] else "The THT/SMD answer is blank. "
    for k, kind in (("unreadable", "the program can't read a document"), ("missing", "a document of which we have no copy"), ("new", "a new board or schematic that nobody has assigned")):
        if named(a[k]): look.append((kind, *w, blank + named(a[k], 20)))
_by = {m["id"]: m for m in mods}
_known = {i for i, _, _ in _wrong}
_wrong += [(m["id"], c, f"nothing shows what the value in {n} rests on") for m in mods if m["id"] not in _known
           for c, n, v in (("layout_basis", "layout", m["layout"]), ("schematic_basis", "schematic?", m["schematic"] == "x")) if v and not m[c]]
look += [("a value and the maker's files don't fit together", i, _by[i]["repo"], _by[i]["module_dir"], t) for i, _, t in _wrong]
KINDS = ["waits for d's decision", "nobody has checked it", "the program says something else than the answer by hand", "a document of an answer by hand has changed", "a value and the maker's files don't fit together",
         "the program can't read a document", "a document of which we have no copy", "a new board or schematic that nobody has assigned"]
look.sort(key=lambda l: (KINDS.index(l[0]), not l[1], not l[4].startswith("The THT/SMD answer is blank")))      # a document could settle a blank, so these come first
with open("data/to-look-at.tsv", "w", encoding="utf-8") as f:
    f.write("kind\tmodule\trepo\tmodule_dir\ttext\n" + "".join("\t".join(re.sub(r"\s+", " ", x).replace('"', "'") for x in l) + "\n" for l in look))
print(f"to look at: {len(look)} (data/to-look-at.tsv)")
if _new: print(f"evidence for layout or schematic: {len(_new)} cells of data/modules.tsv brought up to date (file_evidence.py)")
print(f"header + legend from {ARCHIVE}; generated: {len(mods)} (of which replace handwritten rows: {len(_hw)})")
# What this run has changed in the three columns that come from the component program
def key(r): return r["link"], r["Module Name"]
_was = {key(r): r for r in before[1:]}
for c in ["components"] + PROGRAM_HEAD:
    if before and c not in before[0]: print(f"new column: {c}"); continue
    d = [(m["id"], _was[k][c], r[c]) for m, r in zip(mods, list(csv.DictReader(io.StringIO(new)))[1:]) if (k := key(r)) in _was and _was[k][c] != r[c]]
    if d: print(f"{c}: {len(d)} changed: " + ", ".join(f"{i}" + (f" {x or 'blank'} -> {y or 'blank'}" if c != "generated BOM" else "") for i, x, y in d[:40]) + (" ..." if len(d) > 40 else ""))
    else: print(f"{c}: nothing changed")
# How many files the answers rest on are not in the private backup (d 2026-12-22). A reminder: it never stops anything, and says
# nothing on a machine without the backup.
_b = backup_files.brief()
if _b: print(_b)
# Saved copies of the web pages (issue #10): evidence kept only on the computer that read them, never in git. A note, not an
# error: a fresh clone never has them.
sys.path.insert(0, os.path.join(REPO, "data")); import web_fetch
_gone = web_fetch.missing()
if _gone is None: print("note: saved web pages not checked: the main project folder can't be reached from here")
elif _gone:
    print(f"note: {len(_gone)} of {len(WEB_SRC)} saved web pages listed in data/web-sources.tsv are not in {web_fetch.cache_dir()}: "
          f"{', '.join(u[:70] for u, _ in _gone[:3])}{' ...' if len(_gone) > 3 else ''}. Normal in a fresh clone; "
          "otherwise look for the copies before fetching again (a page may have changed)")
