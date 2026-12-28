#!/usr/bin/env python3
"""Build the static site from data/modules.tsv into docs/.

    python3 site/build.py            # writes docs/

Raw data only: every value shown comes straight from data/modules.tsv or, for everything about components (mounting, part
counts, assembly grades, which BOMs, boards and schematics a module has, generated BOMs), from the results of the component
program in data/components/current/, read through data/component_results.py, or from data/components-by-hand.tsv.
Which column is for visitors and which for us: data/public_text.py. Visitors never see for_developers. Developer mode shows it:
site/developer.py.
Nothing is normalised or guessed here; a blank cell renders as "not determined" and gets its own filter bucket. The mapping
tables (type -> category, license -> family) are a later layer.

No dependencies beyond the standard library. Output is plain HTML + one
vanilla-JS filter script; the index embeds the table as JSON.
"""
import csv, hashlib, html, json, os, re, shutil, sys
from collections import Counter, defaultdict
from urllib.parse import quote
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "data"))
import component_results as results, public_text
sys.path.insert(0, os.path.join(ROOT, "site")); import developer
TSV = os.path.join(ROOT, "data", "modules.tsv")
TYPEMAP = os.path.join(ROOT, "data", "type-categories.tsv")
ALIASES = os.path.join(ROOT, "data", "maker-aliases.tsv")   # site-side only: alias -> maker
LICMAP = os.path.join(ROOT, "data", "license-map.tsv")      # raw license string -> grants

FAMILY_LABEL = {"none-found": "no license found", "none-named": "open source, no license named",
                "not-open": "not open source", "custom": "custom terms", "unclear": "unclear"}
TERMS_LABEL = {"permissive": "permissive", "copyleft": "copyleft / share-alike", "non-commercial": "non-commercial",
               "public-domain": "public domain", "custom": "custom terms", "none-named": "open source, no license named",
               "none-found": "no license found", "not-open": "not open source", "unclear": "unclear"}
SCOPE_LABEL = {"unstated": "whole repository (scope not stated)", "hardware": "hardware", "software": "software / firmware",
               "panel": "panel", "docs": "documentation", "hardware+software": "hardware and software"}
SCOPE_SHORT = {"hardware": "hw", "software": "sw", "panel": "panel", "docs": "docs", "hardware+software": "hw+sw"}
OUT = os.path.join(ROOT, "docs")
REPO_URL = "https://github.com/daaaaaaaaaniel/my-awesome-eurorack"
SITE_TITLE = "Open-source Eurorack modules"

# ---------------------------------------------------------------- data

def url_maker(r):
    """Maker used in a module page's URL: the last " + " part of the credit, as spelled in the data."""
    parts = [m.strip() for m in re.split(r"\s+\+\s+", r["creator"]) if m.strip()]
    return parts[-1] if parts else r["creator"]

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "x"

HAND = developer.by_hand()                               # module id -> its line in components-by-hand.tsv
ANSWERS, GRADES, GENERATED, DOCUMENTS = {}, {}, {}, {}   # module id -> results of the component program, filled by load()

def load():
    with open(TSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for r in rows:
        for k, v in r.items():
            r[k] = (v or "").strip()
    # slug: maker + module name; append id only on collision. With several makers ("Original + Porter")
    # the URL uses only the last one - the maker of this build (d, 2026-09-26 15:32); displayed fields keep the full credit.
    seen = Counter(slugify(url_maker(r) + " " + r["module_name"]) for r in rows)
    for r in rows:
        s = slugify(url_maker(r) + " " + r["module_name"])
        r["slug"] = s if seen[s] == 1 else f"{s}-{r['id']}"
    bad = results.problems(rows, hand=False)
    if bad:
        sys.exit("site/build.py: STOPPED, the results of the component program don't fit data/modules.tsv:\n  " + "\n  ".join(bad[:10]))
    ANSWERS.update(results.answers()); GRADES.update(results.grades()); GENERATED.update(results.boms()); DOCUMENTS.update(results.documents())
    for r in rows:
        r["components"] = ANSWERS[r["id"]]["answer"]
    return rows

def load_typemap():
    """type string -> (tags, status). Missing file = no Type facet."""
    if not os.path.exists(TYPEMAP):
        return {}
    with open(TYPEMAP, newline="", encoding="utf-8") as f:
        return {r["type"]: ([t.strip() for t in r["tags"].split(",") if t.strip()], r["status"])
                for r in csv.DictReader(f, delimiter="\t")}

def tags_of(r, typemap):
    tags, _ = typemap.get(r["type"], ([], "UNMAPPED"))
    return tags or ["not mapped"]

def load_licmap():
    """raw license string -> [grant dicts], from data/license-map.tsv (empty = no license facets)."""
    if not os.path.exists(LICMAP):
        return {}
    out = defaultdict(list)
    with open(LICMAP, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out[r["license"]].append({k: (v or "").strip() for k, v in r.items()})
    for k in out:
        out[k].sort(key=lambda g: int(g["seq"] or 0))
    return dict(out)

def grants_of(r, licmap):
    gs = licmap.get(r["license"])
    if gs is None:   # string not in the map yet
        return [dict(family="not mapped", version="", scope="unstated", scope_raw="", terms="not mapped", status="", note="")]
    return gs

def family_label(g):
    return FAMILY_LABEL.get(g["family"], g["family"])

def version_label(g):
    """As the repos write it: 'GPL v3', 'CERN-OHL-P v2', 'CC BY-SA 4.0'."""
    if not g["version"]:
        return ""
    return ("v" if g["family"] in ("GPL", "CERN-OHL-P", "CERN-OHL-S", "CERN-OHL-W") and "." not in g["version"] else "") + g["version"]

def grant_chip(g):
    lab = family_label(g) + (f' {version_label(g)}' if g["version"] else "")
    if g["scope"] in SCOPE_SHORT:
        lab += f' · {SCOPE_SHORT[g["scope"]]}'
    cls = "chip lic" + (" warn" if g["terms"] in ("not-open",) else " dim" if g["terms"] in ("none-found", "not mapped") else "")
    return f'<span class="{cls}">{e(lab)}</span>'

def load_aliases():
    if not os.path.exists(ALIASES):
        return {}
    with open(ALIASES, newline="", encoding="utf-8") as f:
        return {r["alias"].strip(): r["maker"].strip() for r in csv.DictReader(f, delimiter="\t") if r["alias"].strip()}

MAKER_ALIAS = load_aliases()

def counts_of(r):
    """How many components the program's answer rests on (answers.tsv), or None if it has no answer of its own: then the numbers
    are incomplete. The total includes panel hardware (d, 2026-09-28 00:37); the THT/SMD answer never uses it."""
    a = ANSWERS[r["id"]]
    if not a["smd"] or not a["program_answer"]:
        return None
    smd, smdic, tht, thtic, panel, unclear = (int(a[k]) for k in ("smd", "smd_chips", "tht", "tht_chips", "panel_hardware", "unclear"))
    names = results.parts(a["documents"]); src = a["source"].split(" | ")[0]
    kind = {d["document"]: d["kind"] for d in DOCUMENTS.get(r["id"], [])}
    names = [n for n in names if kind.get(n, src) == src] or names    # a board's schematic can stand beside it
    return dict(smd=smd, smd_ic=smdic, tht=tht, tht_ic=thtic, board=smd + tht, panel=panel, unclear=unclear, total=smd + tht + panel,
                files=len(names), names=names, source=src, unit="footprints" if src in ("board", "iBOM") else "parts")

def source_text(r):
    """what the mounting rests on, for the key facts"""
    a = ANSWERS[r["id"]]
    if a["by"] != "program":
        return "looked up by hand" + (" (see Evidence)" if a["reason_by_hand"] else "")
    return a["source"].replace(" | ", " and ") if a["answer"] else ""

def answer_text(r, own=False):
    """the Evidence line for the mounting, made from the columns of answers.tsv. An answer by hand has its own reason and documents: what
    the program says instead rests on other documents, so only developer mode shows it (own=True)"""
    a = ANSWERS[r["id"]]; out = []
    docs = results.parts(a["documents"]); src = a["source"].replace(" | ", " and ")
    if a["by"] == "program":
        out.append(f"{a['answer']}, read from the {src}: {', '.join(docs)}" if a["answer"] else f"no answer: {a['reason'] or 'no reason given'}")
        if not a["answer"] and docs:
            out.append(f"documents looked at ({src}): {', '.join(docs)}")
    elif not own:
        L = results.parts(HAND.get(r["id"], {}).get("documents"))
        return "\n".join([f"{a['answer'] or 'no answer'}, looked up by hand: {a['reason_by_hand']}"] + ([f"document{'s' * (len(L) > 1)}: {', '.join(L)}"] if L else []))
    else:
        out.append((a["program_answer"] or "no answer") + (f": {a['reason']}" if a["reason"] else "") + (f". From the {src}: {', '.join(docs)}" if docs else ""))
    if a["smd"]:
        out.append(f"counted: {a['smd']} SMD ({a['smd_chips']} of them chips), {a['tht']} THT ({a['tht_chips']} of them chips), "
                   f"{a['panel_hardware']} panel parts, {a['unclear']} unclear")
    for k, lab in (("unreadable", "can't be read"), ("left_out", "not counted")):
        L = results.parts(a[k])
        if L: out.append(f"{lab}: {', '.join(L[:8])}" + (f" and {len(L) - 8} more" if len(L) > 8 else ""))
    return "\n".join(out)

def is_web(r):
    """a row whose source is a web page, not a repository: repo = the host, sha = sha256 of the page, date = the day it was
    fetched (data/web_fetch.py). Its page must not speak of repositories or commits (2026-12-21; p1146, p1265)"""
    return r["sha"].startswith("sha256:")

def not_counted_reason(r):
    """Why a module page shows no part count (d 10:41 via the data session's 10:45 note): accurate per case."""
    a = ANSWERS[r["id"]]
    if a["smd"]:
        return "counted, but from incomplete evidence — see Evidence"
    if a["source"].startswith("gerbers"):
        return "not counted — the gerbers only show that there are no SMD pads"
    if a["by"] != "program" and a["answer"]:
        return "not counted — the mounting was looked up by hand (see Evidence)"
    return "not counted" + (f" — {a['reason']}" if a["reason"] else "")

def makers_of(r):
    """Split a joined creator string ("Sluisbrinkie + poetaster") into its makers,
    exact strings, deduplicated, order kept (d, 2026-09-26 13:26). The raw creator
    string is still what the card and page show."""
    out = []
    for m in re.split(r"\s+\+\s+", r["creator"]):
        m = MAKER_ALIAS.get(m.strip(), m.strip())
        if m and m not in out:
            out.append(m)
    return out

def credit_parts(r):
    """The creator string as shown, one [shown, maker] pair per " + " part: `shown` keeps the
    repo's spelling, `maker` is the alias-folded name the Maker filter uses (so the link lands)."""
    return [[m.strip(), MAKER_ALIAS.get(m.strip(), m.strip())] for m in re.split(r"\s+\+\s+", r["creator"]) if m.strip()]

def maker_href(m, prefix=""):
    return f"{prefix}?maker={quote(m, safe='')}"

def is_url(s):
    return s.startswith("http://") or s.startswith("https://")

def bucket_components(v):
    return v if v in ("SMD", "THT", "both") else "not determined"

def files_of(r):
    """Which kinds of files the row records. Raw column semantics:
    schematic: URL or 'x' = present; layout: free text naming EDA tool /
    gerbers; bom: 'y' / '-'."""
    out = []
    if r["schematic"] and r["schematic"] not in ("n/a",):
        out.append("schematic")
    lay = r["layout"].lower()
    if "kicad" in lay: out.append("kicad")
    if "eagle" in lay: out.append("eagle")
    if "gerber" in lay: out.append("gerbers")
    if lay and not any(t in lay for t in ("kicad", "eagle", "gerber")):
        out.append("other layout")
    if bom_files(r) or bom_links(r) or is_web(r) and r["bom"] == "y": out.append("bom")
    return out

# ---------------------------------------------------------------- html

CSS = r"""
:root{--bg:#fbfaf7;--fg:#1d1c1a;--mute:#6b6862;--line:#e3e0d8;--card:#fff;--acc:#b5451b;--chip:#f1eee6;--chip-on:#1d1c1a;--chip-on-fg:#fff}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#171614;--fg:#ebe8e1;--mute:#9b978e;--line:#2c2a26;--card:#1f1e1b;--acc:#f08a5b;--chip:#26241f;--chip-on:#ebe8e1;--chip-on-fg:#171614}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
a{color:inherit}a:hover{color:var(--acc)}
header.top{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:baseline;padding:14px 16px;border-bottom:1px solid var(--line)}
header.top h1{font-size:18px;margin:0;font-weight:650}header.top h1 a{text-decoration:none}
header.top .sub{color:var(--mute);font-size:13px}
header.top nav{margin-left:auto;font-size:13px}header.top nav a{margin-left:14px}
.wrap{max-width:1400px;margin:0 auto;padding:16px}
.layout{display:grid;grid-template-columns:230px minmax(0,1fr);gap:24px}
#out{overflow-x:auto}
@media(max-width:640px){.layout{grid-template-columns:1fr}}
aside{font-size:13px}aside details{border-top:1px solid var(--line);padding:6px 0}
aside summary{cursor:pointer;font-weight:600;padding:4px 0;list-style:none;display:flex;justify-content:space-between;align-items:center;gap:6px}
aside summary>span:first-child{flex:1}aside summary::-webkit-details-marker{display:none}
.moderow{font-size:11px;margin:2px 0 4px}
.moderow .mode{margin-right:8px}
.seg{display:inline-flex;vertical-align:middle;border:1px solid var(--mute);border-radius:6px;overflow:hidden;font-weight:400;font-size:11px;line-height:1}
.seg label{display:inline-flex;padding:0;margin:0;cursor:pointer}
.seg input{position:absolute;opacity:0;width:0;height:0;margin:0;-webkit-appearance:none;appearance:none}
.seg span{display:block;padding:3px 8px;color:var(--mute);background:var(--card);transition:background .12s,color .12s}
.seg label+label span{border-left:1px solid var(--mute)}
.seg input:checked+span{background:var(--chip-on);color:var(--chip-on-fg)}
.seg input:focus-visible+span{outline:2px solid var(--acc);outline-offset:-2px}
.seg.off{opacity:.45;pointer-events:none}

aside summary::after{content:"▾";color:var(--mute)}details[open]>summary::after{content:"▴"}
aside label{display:flex;gap:6px;align-items:center;padding:2px 0;cursor:pointer}
aside label .n{margin-left:auto;color:var(--mute);font-variant-numeric:tabular-nums}aside label.zero{opacity:.45}
aside input[type=search]{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);font:inherit;margin-bottom:10px}
.maker-list{max-height:260px;overflow:auto}
.toolbar{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin-bottom:12px;font-size:13px;color:var(--mute)}
.toolbar select,.toolbar button{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);cursor:pointer;-webkit-appearance:none;appearance:none}
.toolbar button[aria-pressed=true]{background:var(--chip-on);color:var(--chip-on-fg);border-color:var(--chip-on)}
.toolbar .clear{margin-left:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px;display:flex;flex-direction:column;gap:4px}
.card .name{font-weight:650;font-size:15px}.card .name a{text-decoration:none}
.card .maker{color:var(--mute);font-size:13px}.card .parts{float:right;color:var(--mute);font-size:12px;font-variant-numeric:tabular-nums}
.card .type{font-size:13px;margin:2px 0 6px}
.chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:auto}
.chip{font-size:11px;padding:2px 7px;border-radius:999px;background:var(--chip);color:var(--fg);white-space:nowrap}
.chip.warn{background:var(--acc);color:#fff}.chip.tag{background:transparent;border:1px solid var(--line)}.chip.lic{background:var(--chip);border:1px dashed var(--mute)}
table.grants{border-collapse:collapse;font-size:13px;width:100%;margin:6px 0 0}table.grants th,table.grants td{text-align:left;padding:4px 8px 4px 0;border-bottom:1px solid var(--line);vertical-align:top}table.grants th{color:var(--mute);font-weight:500}.chip.dim{color:var(--mute)}
table.list{width:100%;border-collapse:collapse;font-size:13px}
table.list th,table.list td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
table.list td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}table.list .chip.lic{display:inline-block;max-width:100%;white-space:normal;border-radius:8px;margin:1px 0}table.list td:nth-child(-n+4){overflow-wrap:anywhere}table.list td.mute:last-child{white-space:nowrap}table.list td.im{width:56px;padding:3px 6px 3px 0;vertical-align:middle}
table.list td.im img{display:block;max-width:56px;max-height:64px;border-radius:3px}table.list th[data-k=img]{cursor:default}table.list th[data-k=parts],table.list th[data-k=hp]{text-align:right}
aside label.solo{margin-top:4px;padding-top:6px;border-top:1px dashed var(--line)}.links li{margin:2px 0;word-break:break-word}
table.list th{position:sticky;top:0;background:var(--bg);cursor:pointer;white-space:nowrap}
table.list th[data-dir]::after{content:" ▴"}table.list th[data-dir=desc]::after{content:" ▾"}
.mute{color:var(--mute)}.small{font-size:13px}
.nd{color:var(--mute);font-style:italic}
/* detail page */
.detail h1{font-size:26px;margin:4px 0 2px}.detail .maker{font-size:16px;color:var(--mute);margin-bottom:16px}
.detail .cols{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:28px}
@media(max-width:800px){.detail .cols{grid-template-columns:minmax(0,1fr)}}
dl.spec{display:grid;grid-template-columns:max-content 1fr;gap:6px 18px;margin:0 0 20px;font-size:14px}
dl.spec dt{color:var(--mute)}dl.spec dd{margin:0;overflow-wrap:anywhere}
.box{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px;margin-bottom:14px;font-size:14px}
.box h2{font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute);margin:0 0 8px}
.box ul{margin:0;padding-left:18px}.box li{margin:3px 0;overflow-wrap:anywhere}
.ev dt{font-weight:600;font-size:13px;margin-top:8px}.ev dd{margin:2px 0 0;white-space:pre-wrap;overflow-wrap:anywhere;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;color:var(--fg)}
.more{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}
.thumb{display:block;min-height:60px}.thumb img{display:block;margin:0 auto;width:auto;height:auto;max-width:100%;max-height:360px;object-fit:contain;background:var(--chip);border-radius:4px}
.thumb.broken{display:flex;background:var(--chip);border-radius:4px;align-items:center;justify-content:center;padding:6px;font-size:12px;text-align:center;word-break:break-all}
/* photo gallery (d 04:28 on website-js, ported 06:14) */
.gal{position:relative;touch-action:pan-y}.gnav{position:absolute;top:50%;transform:translateY(-50%);width:34px;height:34px;padding:0;border:0;border-radius:50%;background:rgba(0,0,0,.45);color:#fff;font:22px/1 system-ui,sans-serif;cursor:pointer;display:flex;align-items:center;justify-content:center;opacity:.8}.gnav:hover,.gnav:focus-visible{opacity:1}.gnav:focus-visible{outline:2px solid var(--acc);outline-offset:2px}.gnav.prev{left:4px}.gnav[hidden]{display:none}.gnav.next{right:4px}
.gcap{margin:6px 0 0;display:flex;gap:6px;align-items:baseline;min-width:0}.gcap a{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:inherit}.gcount{white-space:nowrap;font-variant-numeric:tabular-nums}
.strip{position:relative;display:flex;gap:6px;overflow-x:auto;padding:8px 2px 6px;scroll-snap-type:x proximity;scrollbar-width:thin}.strip a{flex:0 0 auto;width:56px;height:56px;border-radius:5px;overflow:hidden;background:var(--chip);scroll-snap-align:center;opacity:.7;outline:2px solid transparent;outline-offset:-2px;transition:opacity .12s}.strip a:hover{opacity:1}.strip a.on{opacity:1;outline-color:var(--acc)}.strip a:focus-visible{opacity:1;outline-color:var(--fg)}.strip img{display:block;width:100%;height:100%;object-fit:cover}.gnote{font-size:11.5px;margin:2px 0 0}
#photos details{margin-top:8px}td.nw{white-space:nowrap}.kcbtn{padding:8px 14px;border:1px solid var(--line);border-radius:6px;background:var(--chip);color:var(--fg);font:inherit;font-size:14px;cursor:pointer;margin:2px 0 8px}.kcbtn:hover{border-color:var(--fg)}.kcview{margin-top:10px}.kcview kicanvas-embed{display:block;width:100%;height:min(78vh,720px);border-radius:6px;overflow:hidden}.kcfiles{margin:4px 0 6px;padding-left:18px}.kcfiles li{margin:2px 0}.kcfile.on{font-weight:600;color:var(--acc)}.kcfile.bad{text-decoration:line-through;color:var(--mute)}.kcerr{color:var(--acc)}.kcgh{text-decoration:none;margin-left:2px}.kcstatus:empty{display:none}.stlbtn{display:block;width:100%;text-align:left;margin:0 0 6px;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:transparent;color:var(--fg);font:inherit;font-size:13px;cursor:pointer;overflow-wrap:anywhere}.stlbtn.on{border-color:currentColor}.stlview{margin-top:6px;border-radius:6px;overflow:hidden;background:linear-gradient(#f3f1ec,#e3e0d8);touch-action:none}.stlview canvas{display:block}.stlstatus:empty{display:none}.stlhint{margin:6px 0 0}
details.evbox>summary{cursor:pointer;list-style:none;display:flex;gap:10px;align-items:baseline;font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute);font-weight:600}
details.evbox>summary::-webkit-details-marker{display:none}details.evbox>summary::before{content:"▸";text-transform:none}details.evbox[open]>summary::before{content:"▾"}details.evbox[open]>summary::after{content:none}
details.evbox>summary .small{text-transform:none;letter-spacing:0;font-weight:400}details.evbox .ev{margin-top:12px}.schem .url{word-break:break-all;margin:0 0 8px}.schem .view{background:#fff;border-radius:4px;overflow:hidden}
.schem img{display:block;max-width:100%;height:auto;margin:0 auto}.pdfpage{background:#fff}.pdfpage+.pdfpage{border-top:1px solid #d8d4ca}
.pdfpage canvas{display:block;width:100%;height:auto}.pdfframe{display:block;width:100%;height:min(85vh,1100px);min-height:480px;border:0;background:#525659}.pdfstatus{margin:0;padding:10px 12px;color:#6b6862;font-size:13px}
.box.bn{border-left:3px solid var(--acc)}
.notice{border-left:3px solid var(--acc);padding:8px 12px;font-size:13px;color:var(--mute);margin:20px 0}
footer{padding:24px 16px;border-top:1px solid var(--line);color:var(--mute);font-size:12.5px;text-align:center}
"""

BUILT = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')

def _h(text):
    """Short content hash for cache-busting asset URLs (site.css?v=..., site.js?v=...)."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
CSS_V = _h(CSS + developer.CSS)

# Module pages, layout D (d 2026-09-28 10:17): its own stylesheet, so the index and about pages are untouched.
MODULE_CSS = r"""
/* Module pages, layout D (d 2026-09-28 09:21-10:17): fluid sticky sidebar = quick look (identity, photo, key facts);
   main column = detail, in boxes. Loaded only by module pages; reuses site.css variables (light + dark). */
:root{--hair:1px solid var(--line)}
.wrap{max-width:none;padding:16px 28px 24px}
.dpage{display:grid;grid-template-columns:clamp(300px,26vw,460px) minmax(0,1fr);gap:0 clamp(28px,3vw,48px);align-items:start}
.dside{position:sticky;top:10px;max-height:calc(100vh - 20px);overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;
  padding:0 6px 32px 0;font-size:13px;-webkit-mask-image:linear-gradient(#000 calc(100% - 28px),transparent);mask-image:linear-gradient(#000 calc(100% - 28px),transparent)}
.dmain{min-width:0;font-variant-numeric:tabular-nums}
.dside>p.small{margin:0 0 8px;font-size:12.5px}
.dside h1{font-size:26px;line-height:1.1;font-weight:700;letter-spacing:-.01em;margin:2px 0 2px}
.dside .maker{font-size:15px;color:var(--mute);margin:0 0 6px}
.dside .maker a{text-decoration:none}.dside .maker a:hover{text-decoration:underline}
.dside .type{font-size:14px;margin:0 0 10px;line-height:1.35}
.dside .type .small{font-size:12px}
.dside h2{font-size:11.5px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--mute);margin:0 0 8px}
.dpkg{margin:0 0 12px;padding:10px 0 0;border-top:2px solid var(--fg)}
.dpkg>.box{border:0;background:none;padding:0;margin:0;border-radius:0}
.dpkg .thumb{min-height:0}
.dpkg .thumb img{max-height:clamp(200px,22vw,320px);border-radius:3px}
.dpkg .thumb.broken{min-height:100px}
.dpkg .gcap{font-size:11.5px}
.dpkg .strip a{width:44px;height:44px}
.dpkg .gnav{width:28px;height:28px;font-size:18px}
.dpkg .gnote,.dpkg p.small{font-size:11px;color:var(--mute);margin:4px 0 0}
details.facts>summary{cursor:pointer;list-style:none;font-size:11.5px;text-transform:uppercase;letter-spacing:.09em;color:var(--mute);font-weight:600;
  display:flex;justify-content:space-between;align-items:center;padding:0 0 6px}
details.facts>summary::-webkit-details-marker{display:none}
details.facts>summary::after{content:"▾";font-size:12px}details.facts[open]>summary::after{content:"▴"}
dl.facts{display:grid;grid-template-columns:clamp(112px,32%,150px) minmax(0,1fr);margin:0;font-size:12.5px;border-top:var(--hair);font-variant-numeric:tabular-nums}
dl.facts dt,dl.facts dd{margin:0;padding:4px 0;border-bottom:var(--hair);line-height:1.35}
dl.facts dt{font-variant-caps:all-small-caps;letter-spacing:.06em;color:var(--mute);padding-right:10px}
dl.facts dd{overflow-wrap:anywhere}
dl.facts dd b{font-weight:600}
dl.facts dd .small{font-size:12px}
.dmain .box{margin-bottom:14px}
.dmain .box h2 .count{text-transform:none;letter-spacing:0;font-weight:400}
.fbox .fcols{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:0 28px;align-items:start}
.fbox .fcols.r3{grid-template-columns:minmax(0,1fr) minmax(0,1.15fr) auto}
.fbox .fcols.r1{grid-template-columns:minmax(0,1fr)}
ul.files{padding:0;list-style:none;margin:0}
ul.files li{display:grid;grid-template-columns:max-content 1fr;column-gap:10px;padding:4px 0;border-bottom:var(--hair);align-items:baseline;margin:0}
ul.files .lab{font-variant-caps:all-small-caps;letter-spacing:.06em;color:var(--mute);white-space:nowrap}
ul.files .lab .n{letter-spacing:0;font-variant-caps:normal;font-size:11px}
ul.files li>span:last-child{min-width:0;overflow-wrap:anywhere}
ul.files li:last-child{border-bottom:0}   /* d 10:20: the whitespace below a column already ends it */
.dmain p,.dmain li{overflow-wrap:anywhere}
ul.files code{font-size:12.5px}
.fbox ul.pcol{border-left:var(--hair);padding-left:20px}
.ft{display:inline-block;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:9.5px;line-height:1;letter-spacing:.04em;text-transform:uppercase;
  padding:2px 4px;border:1px solid var(--mute);border-radius:2px;color:var(--mute);margin-right:5px;vertical-align:1px}
.ft.dir{border-style:dashed}
.prender{margin:0;padding-left:20px;border-left:var(--hair);text-align:center}
.prender img{display:block;width:auto;height:auto;max-width:180px;max-height:210px;border-radius:3px;margin:0 auto}
.prender figcaption{margin-top:4px}
.pbox .sub+.sub{margin-top:14px;padding-top:12px;border-top:var(--hair)}
.pbox h3{font-size:12px;font-variant-caps:all-small-caps;letter-spacing:.06em;color:var(--mute);margin:0 0 4px;font-weight:600}
.pbox .sub p{margin:0 0 6px}.pbox .sub p:last-child{margin-bottom:0}
ul.bparts{margin:.2em 0 0;padding-left:1.2em}
ul.bparts ul{margin:.15em 0;padding-left:1.2em}
ul.bparts li{margin:.15em 0}
#smt{scroll-margin-top:12px}
/* BOM box (d 17:51) */
.bomfiles{list-style:none;padding:0;margin:6px 0 4px;columns:2;column-gap:28px}
.bomfiles li{break-inside:avoid;margin:3px 0;overflow-wrap:anywhere}
.bomfile.on{font-weight:600;color:var(--acc)}.bomfile.bad{text-decoration:line-through;color:var(--mute)}
.bomhelp{margin:0 0 4px}.bomgen{margin:0 0 4px}.bomnotes{margin:8px 0 0}.bomnotes summary{cursor:pointer}.bomnotes p{margin:4px 0}.bomwarn{margin:0 0 6px;padding:6px 8px;border-left:3px solid var(--acc);background:var(--chip)}.bomstatus:empty{display:none}
.bomview:empty{display:none}.bomview{margin-top:10px}
.bomscroll{max-height:70vh;overflow:auto;border:var(--hair);border-radius:6px}
table.bomtable{border-collapse:collapse;font-size:12.5px;width:100%;font-variant-numeric:tabular-nums}
table.bomtable th{position:sticky;top:0;background:var(--card);text-align:left;font-weight:600;border-bottom:1px solid var(--mute)}
table.bomtable th,table.bomtable td{padding:4px 8px;border-bottom:var(--hair);vertical-align:top;overflow-wrap:break-word;word-break:normal}
table.bomtable td a{word-break:break-all}
.bomframe{display:block;width:100%;height:min(82vh,820px);border:var(--hair);border-radius:6px;background:#fff}
.bompage{display:block;width:100%;height:auto;background:#fff;margin-bottom:8px}
.bompre{max-height:70vh;overflow:auto;font-size:12px;background:var(--chip);padding:10px;border-radius:6px;white-space:pre-wrap}
.bomtabs{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}
.bomtabs button{font:inherit;font-size:12.5px;padding:3px 10px;border:1px solid var(--line);border-radius:14px;background:transparent;color:var(--fg);cursor:pointer}
.bomtabs button.on{border-color:var(--fg);font-weight:600}
.bomnote{margin:8px 0 4px}
.dmain .kc{padding:16px 18px;border-color:var(--mute)}
.dmain .kc h2,.dmain .schem h2{font-size:15px;text-transform:none;letter-spacing:0;color:var(--fg);font-weight:650}
.dmain .kcbtn{font-size:15px;padding:10px 16px;background:var(--chip-on);color:var(--chip-on-fg);border-color:var(--chip-on)}
.dmain .kcbtn:hover{opacity:.9}
.dmain .kcbtn:disabled{opacity:.6;cursor:default}
.dmain .kcfiles{columns:2;column-gap:28px;margin:6px 0 4px;padding-left:18px}
.dmain .kcfiles li{break-inside:avoid}
.dmain .kcfiles .kcerr:empty{display:none}
.dmain .kcview kicanvas-embed{height:min(82vh,800px)}
.dmain .schem{padding:16px 18px}
.dmain details.evbox{margin-bottom:14px}
.record p{margin:0}.record p:first-of-type{margin-bottom:2px}
.dmain .notice{margin:20px 0}
.related h2.small{margin:28px 0 8px}
.related p.small{margin:10px 0 0}
@media (max-width:900px){
  .fbox .fcols,.fbox .fcols.r3{grid-template-columns:1fr}
  .fbox ul.pcol{border-left:0;padding-left:0;margin-top:14px;padding-top:12px;border-top:2px solid var(--line)}
  .prender{border-left:0;padding-left:0;margin-top:12px;display:flex;gap:12px;align-items:center;text-align:left}
  .prender img{max-height:160px;margin:0}
}
@media(max-width:800px){
  .wrap{padding:16px}
  .dpage{grid-template-columns:minmax(0,1fr);gap:0}
  .dside{position:static;max-height:none;overflow:visible;padding:0;margin-bottom:14px;-webkit-mask-image:none;mask-image:none}
  .dpkg{margin:0 auto 12px;max-width:340px}
  .dpkg .thumb img{max-height:280px}
  .dpkg .gcap,.dpkg .gnote,.dpkg p.small{text-align:center;justify-content:center}
  .dpkg .strip{justify-content:center}
  details.facts{border:var(--hair);border-radius:8px;padding:8px 12px;background:var(--card)}
  details.facts>summary{padding:0}details.facts[open]>summary{padding-bottom:6px}
  dl.facts{grid-template-columns:max-content minmax(0,1fr);font-size:13px}
  dl.facts dt{padding-right:12px}
  .dmain .kcfiles{columns:1}.bomfiles{columns:1}
  .dmain details.evbox>summary{flex-wrap:wrap;gap:2px 10px}
}
@media(max-width:640px){.dmain .kcbtn{width:100%}}
@media(max-width:560px){
  dl.facts{grid-template-columns:96px minmax(0,1fr)}
  ul.files li{grid-template-columns:1fr}
  ul.files .lab{font-size:11px;padding-bottom:0}
}
"""
MODULE_HEAD = f'<link rel="stylesheet" href="../../module.css?v={_h(MODULE_CSS)}">'

def page(title, body, rel, desc="", stamp=False, head=""):
    """rel = relative path prefix back to docs/ root ('' or '../../').
    stamp: put the build time in the footer. Only the index and about pages get it, so an
    unchanged module page produces an identical file (and no new git object) on rebuild."""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="stylesheet" href="{rel}site.css?v={CSS_V}">{head}
<script src="{rel}developer.js?v={_h(developer.JS)}"></script>
</head><body>
<header class="top"><h1><a href="{rel or "./"}">{SITE_TITLE}</a></h1>
<span class="sub">a reference table of buildable DIY modules, every cell traced to a file in its repo</span>
<nav><a href="{rel}about.html">about</a><a href="{REPO_URL}">data on GitHub</a></nav></header>
<div class="wrap">{body}</div>
<footer>Generated{(" " + BUILT) if stamp else ""} from <a href="{REPO_URL}/blob/website/data/modules.tsv">data/modules.tsv</a>.</footer>
</body></html>"""

def e(s):
    return html.escape(s)

def linked(s):
    """a text for visitors, with its web addresses as links"""
    return re.sub(r"https?://[^\s<>()]*[^\s<>().,;:'\"]", lambda m: f'<a href="{m.group(0)}">{m.group(0)}</a>', html.escape(s, quote=False))

def nd(s, fallback="not determined"):
    return e(s) if s else f'<span class="nd">{fallback}</span>'

def short_url(s, n=70):
    s = re.sub(r"^https?://(www\.)?", "", s)
    return s if len(s) < n else s[:n-3] + "…"

def schem_name(u):
    return os.path.basename(u.split("?")[0]) or u

# ---- Panel / HP / photos / build guides (d, 2026-09-26 17:21), from the panel, photos, build columns
# (working branch 968cfd9 / d5953b8; rules in CLAUDE.md "The deliverable", evidence in *_basis).
def hp_of(r):
    """(number or None, display text): '12HP', '1U 22HP', '?' (panel files but HP not determined), '' (no panel files)."""
    p = (r.get("panel") or "").strip()
    m = re.match(r"(?:(1U)\s+)?(\d+(?:\.\d+)?)HP\b", p)
    if m:
        return float(m.group(2)), (m.group(1) + " " if m.group(1) else "") + m.group(2) + "HP"
    return (None, "?") if p else (None, "")

def panel_sources(r):
    p = r.get("panel") or ""
    return [x.strip() for x in p.split("·", 1)[1].split("+") if x.strip()] if "·" in p else []

def panel_files(r):
    """Panel file paths (repo-relative) listed in panel_basis, and the total the basis states."""
    # the list ends at the next " | " section (e.g. "| svg by panel outline: ...", added 2026-09-28)
    m = re.search(r"panel files \((\d+)\): (.*?)(?: \| |$)", r.get("panel_basis") or "")
    if not m:
        return [], 0
    # names exactly as listed: GroundGrown has " AC mixer v2 PANEL.brd" (leading space); stripping it 404s (2026-10-21)
    n, files = int(m.group(1)), [x for x in m.group(2).split(", ") if x.strip()]
    if len(files) > n:                       # a comma inside a filename: don't guess
        return [], n
    if len(files) < n and files and files[-1].endswith(("…", "...")):
        files = files[:-1]
    return files, n

def gh_blob(r, path):
    return f"https://github.com/{r['repo']}/blob/{repo_branch(r['repo'])}/{quote(path, safe='/')}"

def link_name(u):
    from urllib.parse import unquote
    return unquote(u.rstrip("/").split("/")[-1])

# ---- the documents of a module: the component program decides which files belong to it and which of them count
# (data/components/current/module-documents.tsv). This script only links them.
BOM_ORDER = ["iBOM", "HTML", "CSV", "TSV", "XLSX", "XLS", "ODS", "PDF", "MD", "TXT"]
_docs, _missing = {}, {}
def place_of(d):
    """(repo, path, name in the archive or '', first two parts of the path) of a line of module-documents.tsv"""
    repo, f = d["local_repo"], d["document"]; other = "/".join(f.split("/")[:2])
    if other != repo and other in _branches() and f.split("!")[0] not in repo_tree(repo):
        repo, f = other, f[len(other) + 1:]          # git submodules: the board is in a repo of its own (p29)
    path, _, inside = f.partition("!")
    return repo, path, inside, other

COPIES = re.compile(r"backup|(^|/)_autosave-|-bak$|(^|/)(old|obsolete|archive|archived|deprecated)/", re.I)
def bare_boards(r, linked):
    """boards on which nothing is soldered, usually the front panel: no answer rests on them, but whoever builds the module needs the
    file to order the board (2026-12-27). linked: html that already links some of them. Without backups, older versions and empty files"""
    out = {}
    for d in DOCUMENTS.get(r["id"], []):
        repo, path, inside, _ = place_of(d); m = r["module_dir"]
        rel = path[len(m) + 1:] if path.startswith(m + "/") else path
        if d["kind"] != "board" or d["used"] != "no" or d["why"] != "no components" or COPIES.search(rel) or COPIES.search(inside): continue
        if path not in repo_tree(repo): continue       # an empty board, see data/kicad_stubs.sh
        if e(file_url(repo, path)) not in linked: out.setdefault((repo, path), []).append(inside)
    return [(repo, path, [x for x in L if x]) for (repo, path), L in out.items()]

def documents_of(r, *kinds):
    """[dict(repo, path, inside, kind, note)]: the documents that count. inside = the file's name in an archive (path is the archive)"""
    if r["id"] not in _docs:
        out = []
        for d in DOCUMENTS.get(r["id"], []):
            if d["used"] == "no":
                continue
            repo, path, inside, other = place_of(d)
            kind = "schematic" if d["kind"] == "unknown" and path.lower().endswith((".fzz", ".schdoc", ".epro")) else d["kind"]   # a design file that the program can't open
            out.append(dict(repo=repo, path=path, inside=inside, kind=kind, note=d["placement_reason"], main=True))
            for s in results.parts(d.get("sheets") or ""):       # the other sheets of a schematic: the viewer needs them all
                s = s[len(other) + 1:] if repo == other else s
                if inside: continue
                if s in repo_tree(repo): out.append(dict(repo=repo, path=s, inside="", kind=kind, note="", main=False))
                else: _missing.setdefault(r["id"], {})[repo, s] = None      # the main sheet names it, but the maker didn't upload it (p1078)
        _docs[r["id"]] = out
    return [d for d in _docs[r["id"]] if d["kind"] in kinds]

def missing_sheets(r):
    """a line of html about sheets that the schematic names but the repo doesn't have, or ''"""
    documents_of(r); L = [os.path.basename(p) for _, p in _missing.get(r["id"], {})]
    if not L: return ""
    old = all(p.endswith(".kicad_sch") and p[:-len(".kicad_sch")] + ".sch" in repo_tree(repo) for repo, p in _missing[r["id"]])
    older = " The repo has them in the older KiCad 5 format." if old else ""
    return (f'<p class="small mute">The schematic is incomplete: {len(L)} of its sheets {"is" if len(L) == 1 else "are"} missing in the '
            f'maker\'s repo ({e(", ".join(L))}).{older}</p>')

def pin_of(r, repo):
    """the commit whose files the program has read"""
    for c in results.parts(ANSWERS[r["id"]]["commit"]):
        if c.rpartition("@")[0] == repo: return c.rpartition("@")[2]
    return r["sha"] if repo == r["repo"] else repo_branch(repo)

def file_url(repo, path, ref=None):
    return f"https://github.com/{repo}/blob/{ref or repo_branch(repo)}/{quote(path, safe='/')}"

def rel_path(r, d):
    """the path as shown: without the module's own folder, with the repo in front if it is another one"""
    m, p = r["module_dir"], d["path"]
    if d["repo"] != r["repo"]: return d["repo"] + "/" + p
    return p[len(m) + 1:] if m not in (".", "") and p.startswith(m + "/") else p

_trees, _branch = {}, {}

def repo_tree(repo):
    if repo not in _trees:
        f = os.path.join(ROOT, "data", "trees", repo.replace("/", "_") + ".txt")
        _trees[repo] = open(f, encoding="utf-8").read().splitlines() if os.path.exists(f) else []
    return _trees[repo]

def _branches():
    if not _branch:
        for l in open(os.path.join(ROOT, "data", "inventory.tsv"), encoding="utf-8"):
            f = l.rstrip("\r\n").split("\t")
            if len(f) >= 7 and f[1] != "repo":
                _branch[f[1]] = f[6] or "main"
    return _branch

def repo_branch(repo):
    return _branches().get(repo, "main")

# ---- Schematic sources for rows whose schematic is only inside design files (`x`; d, 2026-09-28 05:42: link "whatever
# filetype contains the schematic" instead of "present in repo").
def schematic_sources(r):
    """[(document, label)] for an `x` row: the files that hold its schematic, or [] when none can be located."""
    m = r["module_dir"]
    if m.lower().endswith(".zip") and m in repo_tree(r["repo"]):    # the module is a zip (Erica DIY kits, GMSN Pure)
        return [(dict(repo=r["repo"], path=m, inside="", kind="archive", note="", main=True), "zip")]
    out = []
    for d in documents_of(r, "schematic"):
        if any(d["repo"] == q["repo"] and d["path"] == q["path"] for q, _ in out): continue      # two sheets in one archive
        out.append((d, schematic_label(r, d)))
    out.sort(key=lambda x: (not x[0]["main"], x[0]["path"].count("/"), x[0]["path"].lower()))
    return out

def schematic_label(r, d):
    p = d["path"]; x, stem, folder = p.rsplit(".", 1)[-1].lower(), p.rsplit(".", 1)[0], os.path.dirname(p)
    names = set(repo_tree(d["repo"]))
    if x == "kicad_sch": return "KiCad 6+"
    if x == "sch":
        if stem + ".brd" in names: return "Eagle"
        if any(q.startswith(folder + "/" if folder else "") and q.endswith((".pro", ".kicad_pcb", ".kicad_pro", "-cache.lib")) and os.path.dirname(q) == folder for q in names): return "KiCad 5"
        lay = (r.get("layout") or "").lower()
        return "Eagle" if "eagle" in lay and "kicad" not in lay else "KiCad 5" if "kicad" in lay and "eagle" not in lay else ".sch"
    return {"schdoc": "Altium", "dch": "DipTrace", "fzz": "Fritzing", "epro": "EasyEDA Pro", "easyeda": "EasyEDA",
            "json": "EasyEDA", "zip": "zip"}.get(x, x)

def schematic_cell(r):
    if r["schematic"] != "x":
        return link_or_text(r["schematic"])
    src = schematic_sources(r)
    viewer = kicanvas_box(r) and any(d["path"].endswith(".kicad_sch") for d, _ in src)
    if not src:
        return 'inside the design files <span class="mute small">(no single schematic file located)</span>'
    if viewer:
        # d 21:47: the viewer box above already lists its files; list only what it doesn't show (KiCad 5 / other
        # formats, same-named sheets it had to skip). Nothing left -> "" and the page drops the Schematic box.
        listed = {(d["repo"], d["path"]) for d in kicanvas_listed(r)[0]}
        src = [(d, lab) for d, lab in src if (d["repo"], d["path"]) not in listed]
        if not src:
            return ""
    items = [f'<a href="{e(file_url(d["repo"], d["path"]))}">{e(d["path"] if d["repo"] == r["repo"] else rel_path(r, d))}</a> <span class="mute small">{e(lab)}</span>' for d, lab in src[:4]]
    more = f'<br><span class="mute small">+{len(src) - 4} more in the <a href="{e(r["link"])}">source folder</a></span>' if len(src) > 4 else ""
    head = ('inside the design files — <a href="#kicanvas">open in the viewer above</a><br>'   # the viewer box sits above Schematic (d 08:45)
            '<span class="mute small">Also in the repo, not shown in the viewer:</span>' if viewer
            else 'inside the design files (no PDF or image)') + "<br>"
    return head + "<br>".join(items) + more + ("" if viewer else missing_sheets(r))

def schematic_short(r):
    """Key-facts version of schematic_cell (d 10:22): for an `x` row, the head text and the source formats, no file links
    ('inside the design files (no PDF or image) · Eagle'); the Schematic box in the main column keeps the links."""
    u = r["schematic"]
    if is_url(u):   # d 10:23: file name + type, as in the mockup ('board.pdf PDF')
        n = schem_name(u)
        x = n.rsplit(".", 1)[1].upper() if "." in n and len(n.rsplit(".", 1)[1]) <= 4 else ""
        return f'<a href="{e(u)}">{e(n if x else short_url(u, 60))}</a>' + (f' <span class="mute small">{e(x)}</span>' if x else "")
    if u != "x":
        return schematic_cell(r)
    src = schematic_sources(r)
    if not src:
        return 'inside the design files <span class="mute small">(no single schematic file located)</span>'
    viewer = kicanvas_box(r) and any(d["path"].endswith(".kicad_sch") for d, _ in src)
    head = 'inside the design files — <a href="#kicanvas">open in the viewer</a>' if viewer else "inside the design files (no PDF or image)"   # sidebar: no direction
    labs = list(dict.fromkeys(lab for _, lab in src))
    return head + ' <span class="mute small">·</span> ' + e(", ".join(labs))

def bom_files(r):
    """the BOMs of this module, each file once: [document]"""
    out = {}
    for d in documents_of(r, "BOM", "iBOM"):
        if (d["repo"], d["path"]) in out: out[d["repo"], d["path"]]["inside"] += ", " + d["inside"]
        else: out[d["repo"], d["path"]] = dict(d)
    return sorted(out.values(), key=lambda d: (BOM_ORDER.index(bom_label(d)) if bom_label(d) in BOM_ORDER else 99, d["path"].lower()))

def bom_label(d):
    if d["inside"]: return "ZIP"
    if d["kind"] == "iBOM": return "iBOM"
    x = os.path.splitext(d["path"].lower())[1].lstrip(".").upper()
    return "HTML" if x == "HTM" else x

def bom_url(d, page=True):
    """page=False: always the GitHub file page (for an iBOM that shows its source code)."""
    blob = file_url(d["repo"], d["path"])
    if page and bom_label(d) == "iBOM":
        # GitHub shows HTML as source. htmlpreview renders it in the browser so the iBOM runs; githack was
        # dropped because it shows an "External Content Notice" interstitial on first visit (d 16:27).
        return "https://htmlpreview.github.io/?" + blob
    return blob

def same_file(d):
    """does an added link lead to this document? The link can name a branch or a commit"""
    from urllib.parse import unquote
    def test(u):
        u = unquote(re.sub(r"^https://htmlpreview\.github\.io/\?", "", u)).split("#")[0]
        m = re.match(r"https://github\.com/([^/]+/[^/]+)/blob/[^/]+/(.+)$", u)
        return bool(m) and (m.group(1), m.group(2)) == (d["repo"], d["path"])
    return test

_bomlinks = None
def bom_links(r):
    """data/bom-links.tsv (working branch): BOM tables inside other documents and off-GitHub iBOMs linked from
    the repo - things the filename rule cannot see (d, 2026-09-28 00:49). [(label, url, note)]"""
    global _bomlinks
    if _bomlinks is None:
        _bomlinks = {}
        f = os.path.join(ROOT, "data", "bom-links.tsv")
        if os.path.exists(f):
            for l in open(f, encoding="utf-8"):
                x = l.rstrip("\n").split("\t")
                if len(x) < 4 or l.startswith("#") or x[0] == "id" or x[2].startswith("generated from"):
                    continue
                label = x[2].upper() if x[2].lower() in ("md", "csv", "tsv", "txt", "pdf", "xls", "xlsx", "ods") else x[2].replace("ibom", "iBOM")
                note = link_name(x[1]) if x[1].startswith("https://github.com/") else x[1].split("//", 1)[-1].split("/", 1)[0]
                if x[2] == "md":
                    note += " (BOM table inside)"
                _bomlinks.setdefault(x[0], []).append((label, x[1], note))
    files = [same_file(d) for d in bom_files(r)]           # each file only once
    return [x for x in _bomlinks.get(r["id"], []) if not any(same(x[1]) for same in files)]

# ---- BOMs that the component program generated from the maker's boards and schematics, for modules without a usable BOM of the
# maker (data/components/current/generated-boms/<id>/). Label them as made by this project, never as the designer's BOM (d
# 2026-09-28 19:01-19:24), and warn where schematic and board disagree. The site serves its own copy, with the columns a builder
# needs; the link leads to the full file in the repo.
GEN_COLS = ["count", "references", "value", "footprint", "component_kind", "soldered", "manufacturer", "part_number", "lcsc", "mouser",
            "digikey", "tayda", "other_order_number", "description", "maker_notes", "tolerance", "voltage", "power", "marks"]
_generated = {}
def generated_boms(r):
    """[dict(path, source 'schematic'|'board', name, rows, only_schematic, only_board)]"""
    if r["id"] not in _generated:
        out = []
        for f in results.parts(GENERATED[r["id"]]["generated_by_program"]):
            with open(os.path.join(results.CURRENT, f), encoding="utf-8", newline="") as h: rows = list(csv.DictReader(h, delimiter="\t"))   # with CSV quotes
            split = lambda k: list(dict.fromkeys(x for q in rows for x in results.parts(q[k])))
            out.append(dict(path=f, source=rows[0]["kind"], name=rows[0]["document"], rows=rows, only_schematic=split("missing_on_boards"), only_board=split("missing_in_schematics")))
        out.sort(key=lambda d: (d["source"] != "schematic", d["name"].lower()))
        _generated[r["id"]] = out
    return _generated[r["id"]]

def generated_blob(d):
    return f"{REPO_URL}/blob/website/data/components/current/{quote(d['path'], safe='/')}"

def generated_disagree(r):
    """what the schematic and the board don't have in common: (only in the schematic, only on the board)"""
    G = generated_boms(r)
    return [list(dict.fromkeys(re.sub(r"\s*\[[^\]]*\]$", "", x) for d in G for x in d[k])) for k in ("only_schematic", "only_board")]

def generated_lines(r):
    warn = any(generated_disagree(r)); G = generated_boms(r); out = []
    for d in G:
        name = f' {e(os.path.basename(d["name"].split("!")[-1]))}' if sum(x["source"] == d["source"] for x in G) > 1 else ""
        out.append(f'<a href="{e(generated_blob(d))}">generated from the {d["source"]}{name}</a> <span class="mute small">made by this site from '
                   f'the maker\'s {d["source"]}, not the designer\'s BOM' + (' · <b>schematic and board differ</b>' if warn else "") + '</span>')
    return out

def bom_cell(r):
    extra = bom_links(r)
    files = bom_files(r)
    lines = []
    for d in files[:10]:
        lab, name = bom_label(d), rel_path(r, d) + (f' ({d["inside"]})' if d["inside"] else "")
        # iBOM: the label opens the interactive page (htmlpreview); "source" beside it is the GitHub file page, a fallback (d 16:21)
        src = f' <a class="small" href="{e(bom_url(d, page=False))}" title="GitHub file page (HTML source)">source</a>' if lab == "iBOM" else ""
        lines.append(f'<a href="{e(bom_url(d))}" title="{e(d["path"])}">{e(lab)}</a>{src} <span class="mute small">{e(name)}</span>')
    page = lambda lab, u: "https://htmlpreview.github.io/?" + u if lab.startswith("iBOM") and u.startswith("https://github.com/") else u
    lines += [f'<a href="{e(page(lab, u))}">{e(lab)}</a> <span class="mute small">{e(n)}</span>' for lab, u, n in extra]
    if len(files) > 10:
        lines.append(f'<span class="mute small">+{len(files) - 10} more in the <a href="{e(r["link"])}">source folder</a></span>')
    lines += generated_lines(r)
    if lines:
        return "<br>".join(lines)
    if is_web(r) and r["bom"] == "y": return "on the web page (not a machine-readable file)"
    return nd("none found" if r["bom"] in ("y", "-") else "")      # "y" without a known BOM is a mistake in our data: bom_mistakes names it

def bom_mistakes(rows):
    """modules whose `bom` says y although no BOM of the maker is known for them, neither from the program nor from bom-links.tsv"""
    return [r["id"] for r in rows if r["bom"] == "y" and not is_web(r) and not bom_files(r) and not bom_links(r)]

# ---- BOM box (d, 2026-09-28 17:51): every BOM file of the module, shown in the page on request (BOM_JS)
BOM_KIND = {"iBOM": "html", "HTML": "html", "CSV": "csv", "TSV": "tsv", "TXT": "txt", "MD": "md",
            "XLSX": "sheet", "XLS": "sheet", "ODS": "sheet", "PDF": "pdf"}

def gh_raw(u):
    return re.sub(r"^https://github\.com/([^/]+)/([^/]+)/blob/", r"https://raw.githubusercontent.com/\1/\2/", u)

def bom_items(r):
    """[(label, name, kind or '', fetch url, page url, host)] - kind '' = link only (zip, Mouser cart ...)."""
    out = []
    for d in bom_files(r):
        lab = bom_label(d)
        raw = f"https://raw.githubusercontent.com/{d['repo']}/{pin_of(r, d['repo'])}/{quote(d['path'], safe='/')}"
        out.append((lab, rel_path(r, d) + (f' ({d["inside"]})' if d["inside"] else ""), BOM_KIND.get(lab, ""), raw, bom_url(d, page=False), "GitHub"))
    for lab, u, note in bom_links(r):
        host = "GitHub" if u.startswith("https://github.com/") else u.split("//", 1)[-1].split("/", 1)[0]
        kind, raw = BOM_KIND.get(lab.split(" ")[0], ""), gh_raw(u)
        if lab.startswith("iBOM"):
            kind = "html"
        m = re.match(r"https://docs\.google\.com/spreadsheets/d/([\w-]+)", u)
        if m:       # a Google Sheet shared by link: its CSV export (one tab, the gid in the link; d 17:49)
            g = re.search(r"gid=(\d+)", u)
            kind, raw, host = "csv", f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv" + (f"&gid={g.group(1)}" if g else ""), "Google Sheets"
        if u.startswith("http://"):
            kind = ""        # a secure page can't fetch plain-http files (mixed content): link only
        name = link_name(u) if u.startswith("https://github.com/") else (host if host == "Google Sheets" else f"{lab} on {host}")
        tag = "sheet" if host == "Google Sheets" else lab.split(" ")[0] if not u.startswith("https://github.com/") else lab
        out.append((tag, name, kind, raw, u, host))
    for d in generated_boms(r):
        out.append(("TSV", f"Generated from the {d['source']} {os.path.basename(d['name'].split('!')[-1])}", "tsv", "../../" + quote(d["path"]), generated_blob(d), "GitHub"))
    return out

def generated_note(r):
    G = generated_boms(r)
    if not G:
        return ""
    note = ('<p class="small bomgen"><b>Generated BOM' + ("s" if len(G) > 1 else "") + ':</b> made by this site from the maker\'s own '
            'design files at the pinned commit, not a BOM published by the designer. Values, footprints and any part numbers are '
            'as the designer entered them in the files; prices or stock figures there may be out of date.</p>')
    a, b = generated_disagree(r); some = lambda L: ", ".join(L[:12]) + (f" and {len(L) - 12} more" if len(L) > 12 else "")
    if a or b:
        w = "; ".join(x for x in (f"only in the schematic: {some(a)}" if a else "", f"only on the board: {some(b)}" if b else "") if x)
        note += f'<p class="small bomwarn">⚠ <b>The schematic and the board differ</b> — {e(w)}.</p>'
    return note

def bom_box(r):
    items = bom_items(r)
    if not any(k for _, _, k, _, _, _ in items):
        return ""
    lis = "".join(
        f'<li><span class="ft">{e(lab)}</span>'
        + (f'<a class="bomfile" href="{e(page)}" data-kind="{k}" data-raw="{e(raw)}" data-host="{e(host)}">{e(name)}</a>'
           f' <a class="kcgh" href="{e(page)}" title="Open on {e(host)}">↗</a>' if k else
           f'<a href="{e(page)}">{e(name)}</a> <span class="mute small">(opens on {e(host)})</span>')
        + "</li>" for lab, name, k, raw, page, host in items)
    n = sum(1 for x in items if x[2])
    return (f'<section class="box bomb" id="bom" data-sheetjs="../../bom-sheet.js?v={_h(BOM_WORKER_JS)}"><h2>BOM <span class="count">({len(items)})</span></h2>'
            f'<button type="button" class="kcbtn bombtn">Show the BOM{"" if n == 1 else " (first file)"}</button>'
            f'<p class="small mute bomhelp">Loads the file from {"this site" if all(x[3].startswith("../../generated-boms/") for x in items) else "GitHub" if all(x[5] == "GitHub" and not x[3].startswith("../../generated-boms/") for x in items) else "its source"} and shows it here. '
            f'Click a file to switch; ↗ opens the original.</p>{generated_note(r)}<ul class="bomfiles">{lis}</ul>'
            f'<p class="bomstatus small"></p><div class="bomview"></div></section>'
            f'<script type="module" src="../../bom.js?v={_h(BOM_JS)}"></script>')

BOM_JS = r"""
// Module pages: the BOM box (d, 2026-09-28 17:51). Nothing is fetched until the reader asks. Each file is fetched from
// raw.githubusercontent.com (CORS allowed) or the maker's own host and shown by format:
//  - iBOM: the file's own HTML runs in a sandboxed iframe (srcdoc, scripts only: no access to this page or its storage)
//  - CSV / TSV / TXT / Markdown / HTML tables / Google Sheet (CSV export): drawn as a plain table, text only
//  - XLSX / XLS / ODS: read by SheetJS inside a Web Worker (bom-sheet.js), so a hostile file can't touch the page
//  - PDF: the browser's own viewer (blob iframe), or PDF.js page canvases on touch devices
// A file that fails is struck out and the reader can open it on GitHub instead.
const PDFJS = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/";
const MAXROWS = 3000, MAXCOLS = 60;
const box = document.getElementById("bom");
if (box) {
  const btn = box.querySelector(".bombtn"), view = box.querySelector(".bomview"), st = box.querySelector(".bomstatus");
  const files = [...box.querySelectorAll(".bomfile")];
  let seq = 0;
  const say = (html) => { st.innerHTML = html || ""; };
  const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const table = (rows, note) => {
    rows = rows.map(r => r.map(c => (c == null ? "" : String(c)).trim())).filter(r => r.some(c => c));
    if (!rows.length) throw new Error("empty");
    let w = Math.min(MAXCOLS, Math.max(...rows.map(r => r.length)));
    const keep = [...Array(w).keys()].filter(i => rows.some(r => r[i]));          // drop columns that are empty everywhere
    rows = rows.map(r => keep.map(i => r[i] || "")); w = keep.length;
    // the header is the first row that fills at least half the columns; title rows above it become a note
    let h = rows.slice(0, 10).findIndex(r => r.filter(c => c).length >= Math.max(2, Math.ceil(w / 2)));
    if (h < 0) h = 0;
    const titles = rows.slice(0, h).map(r => r.filter(c => c).join(" · ")).join(" — ");
    if (titles) note = note ? note + " — " + titles : titles;
    rows = rows.slice(h);
    const cut = rows.length > MAXROWS + 1;
    const head = rows[0], body = rows.slice(1, MAXROWS + 1);
    const t = document.createElement("table"); t.className = "bomtable";
    const th = t.createTHead().insertRow();
    for (let i = 0; i < w; i++) { const c = document.createElement("th"); c.textContent = head[i] || ""; th.appendChild(c); }
    const tb = t.createTBody();
    for (const r of body) {
      const tr = tb.insertRow();
      for (let i = 0; i < w; i++) {
        const td = tr.insertCell(), v = r[i] || "";
        if (/^https?:\/\/\S+$/.test(v)) { const a = document.createElement("a"); a.href = v; a.rel = "noopener nofollow"; a.target = "_blank"; a.textContent = v; td.appendChild(a); }
        else td.textContent = v;
      }
    }
    const wrap = document.createElement("div"); wrap.className = "bomscroll"; wrap.appendChild(t);
    const frag = document.createDocumentFragment();
    if (note) { const p = document.createElement("p"); p.className = "small mute bomnote"; p.textContent = note; frag.appendChild(p); }
    frag.appendChild(wrap);
    if (!body.length) { const p = document.createElement("p"); p.className = "small mute"; p.textContent = "The file has column headings but lists no parts."; frag.appendChild(p); }
    if (cut) { const p = document.createElement("p"); p.className = "small mute"; p.textContent = `First ${MAXROWS} rows of ${rows.length - 1}.`; frag.appendChild(p); }
    return frag;
  };
  // CSV/TSV with quotes; the delimiter is the one that gives the most consistent column count
  const parseDelim = (text, d) => {
    const rows = []; let row = [], cell = "", q = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (q) { if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch; continue; }
      if (ch === '"' && cell === "") q = true;
      else if (ch === d) { row.push(cell); cell = ""; }
      else if (ch === "\n" || ch === "\r") { if (ch === "\r" && text[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
      else cell += ch;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    return rows;
  };
  const guessDelim = (text) => {
    const lines = text.split(/\r?\n/).filter(l => l.trim()).slice(0, 30);
    let best = null, bestScore = 0;
    for (const d of ["\t", ",", ";", "|"]) {
      const freq = new Map();
      for (const l of lines) { const n = parseDelim(l, d)[0]?.length || 0; freq.set(n, (freq.get(n) || 0) + 1); }
      let mode = 0, hits = 0;
      for (const [n, k] of freq) if (n > 1 && k > hits) { mode = n; hits = k; }
      const score = hits * Math.min(mode, 8);
      if (hits >= Math.max(2, lines.length * 0.6) && score > bestScore) { best = d; bestScore = score; }
    }
    return best;
  };
  const mdTables = (text) => {
    const out = []; let cur = null;
    for (const l of text.split(/\r?\n/)) {
      if (/^\s*\|/.test(l) && (l.match(/\|/g) || []).length >= 2) {   // a table row (the closing pipe is optional)
        const cells = l.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
        if (cells.every(c => /^:?-+:?$/.test(c))) continue;                          // the |---|---| row
        (cur = cur || []).push(cells.map(c => c.replace(/\*\*|`/g, "").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/<br\s*\/?>/gi, " · ").replace(/<[^>]+>/g, "")));
      } else if (cur) { out.push(cur); cur = null; }
    }
    if (cur) out.push(cur);
    return out;
  };
  // Markdown BOMs written as lists, not tables (d 2026-09-28 21:28, svgeesus): "- 47k *2", "- (3:6) OPA4172ID ...",
  // "* 4x knobs", "*C4*<tab>47pF film" with indented continuation lines. One row per item under its heading; paragraphs
  // (the designer's explanations) are kept as notes below the table, so nothing in the file is dropped.
  const mdClean = (x) => x.replace(/\*\*|__|`/g, "").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/(^|\s)[*_]([^*_\s][^*_]*)[*_](?=\s|$|[.,;:)])/g, "$1$2").replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
  const mdList = (text) => {
    const rows = [["Section", "Qty", "Refs", "Part"]], notes = []; let sec = "", last = null;
    for (const raw of text.replace(/^﻿/, "").split(/\r?\n/)) {
      const l = raw.replace(/\s+$/, ""); let m, k;
      if (!l.trim()) { last = null; continue; }
      if ((m = l.match(/^\s{0,3}#{1,6}\s+(.*)$/))) { sec = mdClean(m[1]); last = null; continue; }
      if ((m = l.match(/^\s{0,3}(?:[-*+]|\d+[.)])\s+(.*)$/))) {
        let t = m[1], q = "";
        if ((k = t.match(/^\((\d+(?:\s*:\s*\d+)?)\)\s*(.*)$/))) { q = k[1].replace(/\s/g, ""); t = k[2]; }
        else if ((k = t.match(/^(\d+)\s*[x×]\s+(.*)$/i))) { q = k[1]; t = k[2]; }
        else if ((k = t.match(/^(.*?)\s+(?:\*|×|x(?=\s))\s*(\d+)\b\s*(.*)$/))) { q = k[2]; t = k[1] + (k[3] ? " " + k[3] : ""); }
        last = [sec, q, "", mdClean(t)]; rows.push(last); continue;
      }
      if ((m = l.match(/^\*([^*]+)\*\s*(.*)$/))) { last = [sec, "", m[1].trim(), mdClean(m[2])]; rows.push(last); continue; }
      if (last && /^\s/.test(raw)) { last[3] = (last[3] + " " + mdClean(l)).trim(); continue; }
      notes.push([sec, mdClean(l)]); last = null;
    }
    const keep = [0, 1, 2, 3].filter(i => rows.slice(1).some(r => r[i]));      // no Qty / Refs column when the file has none
    return { rows: rows.map(r => keep.map(i => r[i])), notes };
  };
  const mdNotes = (notes) => {
    const d = document.createElement("details"); d.className = "bomnotes small";
    const sm = document.createElement("summary"); sm.textContent = `Notes in the file (${notes.length})`; d.appendChild(sm);
    for (const [sec, t] of notes) {
      const p = document.createElement("p");
      if (sec) { const b = document.createElement("b"); b.textContent = sec + ": "; p.appendChild(b); }
      for (const part of t.split(/(https?:\/\/\S+)/)) {          // links stay clickable; everything else is text only
        if (/^https?:\/\//.test(part)) { const a = document.createElement("a"); a.href = part; a.rel = "noopener nofollow"; a.target = "_blank"; a.textContent = part; p.appendChild(a); }
        else if (part) p.appendChild(document.createTextNode(part));
      }
      d.appendChild(p);
    }
    return d;
  };
  const htmlTables = (text) => {
    const doc = new DOMParser().parseFromString(text, "text/html");   // parsed inert: scripts never run
    return [...doc.querySelectorAll("table")].map(t => [...t.rows].map(r => [...r.cells].map(c => c.textContent.replace(/\s+/g, " ").trim())))
      .filter(t => t.length > 1);
  };
  const frame = (html, title) => {
    const f = document.createElement("iframe");
    f.className = "bomframe"; f.title = title;
    f.setAttribute("sandbox", "allow-scripts allow-popups allow-modals");
    f.srcdoc = html; return f;
  };
  async function pdf(buf, name, token) {
    if (navigator.pdfViewerEnabled === true && !matchMedia("(pointer: coarse)").matches) {
      const f = document.createElement("iframe"); f.className = "bomframe"; f.title = "BOM: " + name;
      f.src = URL.createObjectURL(new File([buf], name, { type: "application/pdf" }));
      return f;
    }
    const lib = await import(PDFJS + "pdf.min.mjs");
    lib.GlobalWorkerOptions.workerSrc = PDFJS + "pdf.worker.min.mjs";
    const doc = await lib.getDocument({ data: new Uint8Array(buf) }).promise;
    const wrap = document.createElement("div");
    (async () => {                                   // pages appear one by one; the status line is already cleared
      for (let i = 1; i <= Math.min(doc.numPages, 20); i++) {
        if (token !== seq) return;
        try {
          const page = await doc.getPage(i), v1 = page.getViewport({ scale: 1 });
          const scale = Math.min(2 * Math.max(view.clientWidth, 300) / v1.width, Math.sqrt(16e6 / (v1.width * v1.height)));
          const vp = page.getViewport({ scale }), c = document.createElement("canvas");
          c.width = Math.floor(vp.width); c.height = Math.floor(vp.height); c.className = "bompage";
          wrap.appendChild(c);
          await page.render({ canvasContext: c.getContext("2d"), viewport: vp }).promise;
        } catch (err) { console.error(err); }
      }
    })();
    return wrap;
  }
  const sheet = (buf) => new Promise((ok, bad) => {
    const w = new Worker(box.dataset.sheetjs);
    const t = setTimeout(() => { w.terminate(); bad(new Error("spreadsheet took too long")); }, 20000);
    w.onmessage = (ev) => { clearTimeout(t); w.terminate(); ev.data.error ? bad(new Error(ev.data.error)) : ok(ev.data.sheets); };
    w.onerror = (ev) => { clearTimeout(t); w.terminate(); bad(new Error(ev.message || "worker failed")); };
    w.postMessage({ buf, maxRows: MAXROWS + 1, maxCols: MAXCOLS }, [buf]);
  });
  const sheetsView = (sheets) => {
    sheets = sheets.filter(s => s.rows.some(r => r.some(c => c !== "" && c != null)));
    if (!sheets.length) throw new Error("empty");
    const out = document.createElement("div");
    const pane = document.createElement("div");
    const show = (i) => { pane.replaceChildren(table(sheets[i].rows)); tabs && [...tabs.children].forEach((b, k) => b.classList.toggle("on", k === i)); };
    let tabs = null;
    if (sheets.length > 1) {
      tabs = document.createElement("div"); tabs.className = "bomtabs";
      sheets.forEach((s, i) => { const b = document.createElement("button"); b.type = "button"; b.textContent = s.name; b.onclick = () => show(i); tabs.appendChild(b); });
      out.appendChild(tabs);
    }
    out.appendChild(pane); show(0);
    return out;
  };
  async function load(a) {
    const token = ++seq;
    files.forEach(x => x.classList.toggle("on", x === a));
    btn.hidden = true;
    say("Loading " + esc(a.textContent) + "…");
    view.replaceChildren();
    const kind = a.dataset.kind, src = a.dataset.raw, name = a.textContent;
    try {
      const res = await fetch(src);
      if (!res.ok) throw new Error("HTTP " + res.status);
      let node;
      if (kind === "sheet") node = sheetsView(await sheet(await res.arrayBuffer()));
      else if (kind === "pdf") node = await pdf(await res.arrayBuffer(), name, token);
      else {
        const text = await res.text();
        if (kind === "html") {
          // iBOM opens with the board above the table (d 2026-09-28 20:28). No storage in the sandbox, so iBOM reads
          // config.bom_view (all 164 iBOMs on the site say "left-right"); its own layout buttons still switch.
          if (/pcbdata|InteractiveHtmlBom/i.test(text)) node = frame(text.replace(/("bom_view"\s*:\s*)"left-right"/, '$1"top-bottom"'), "Interactive BOM: " + name);
          else { const ts = htmlTables(text); if (!ts.length) throw new Error("no table"); node = table(ts.sort((x, y) => y.length - x.length)[0]); }
        } else if (kind === "md") {
          const ts = mdTables(text);
          const ls = ts.length ? null : mdList(text);
          if (ts.length) { node = document.createDocumentFragment(); ts.forEach(t => node.appendChild(table(t))); }
          else if (ls.rows.length >= 3) {
            node = document.createDocumentFragment(); node.appendChild(table(ls.rows));
            if (ls.notes.length) node.appendChild(mdNotes(ls.notes));
          }
          else { node = document.createElement("pre"); node.className = "bompre"; node.textContent = text; }
        } else {
          const d = kind === "tsv" ? "\t" : kind === "csv" ? guessDelim(text) || "," : guessDelim(text);
          if (d) node = table(parseDelim(text, d));
          else { node = document.createElement("pre"); node.className = "bompre"; node.textContent = text; }
        }
      }
      if (token !== seq) return;
      view.replaceChildren(node); say("");
    } catch (err) {
      if (token !== seq) return;
      console.error(err);
      a.classList.add("bad");
      say('Couldn’t show ' + esc(name) + ' here. <a href="' + esc(a.getAttribute("href")) + '">Open it on ' + esc(a.dataset.host || "GitHub") + '</a>.');
    }
  }
  const first = files.find(x => x.dataset.kind) || null;
  btn.addEventListener("click", () => first && load(first));
  files.forEach(a => a.addEventListener("click", (ev) => {
    if (!a.dataset.kind || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    ev.preventDefault(); load(a);
  }));
}
"""
BOM_WORKER_JS = r"""
// BOM spreadsheets (d, 2026-09-28 17:51): SheetJS reads the file inside this worker, away from the page. Only plain
// cell text goes back (first maxRows x maxCols of every sheet).
importScripts("sheetjs/xlsx.full.min.js");
onmessage = (ev) => {
  try {
    const wb = XLSX.read(new Uint8Array(ev.data.buf), { type: "array", cellFormula: false, cellHTML: false, cellStyles: false, dense: true });
    const sheets = wb.SheetNames.map(n => {
      const rows = XLSX.utils.sheet_to_json(wb.Sheets[n], { header: 1, raw: false, defval: "", blankrows: false });
      return { name: String(n), rows: rows.slice(0, ev.data.maxRows).map(r => r.slice(0, ev.data.maxCols).map(c => String(c))) };
    });
    postMessage({ sheets });
  } catch (err) { postMessage({ error: String(err && err.message || err) }); }
};
"""

IMG_EXT = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")

def schem_raw(u):
    """github.com/<o>/<r>/blob/<ref>/<path> -> raw.githubusercontent.com/<o>/<r>/<ref>/<path>, the file itself
    (served with CORS *, so PDF.js can fetch it; images load in <img>). None if not a GitHub blob URL
    or not a PDF/image."""
    m = re.match(r"https://github\.com/([^/]+)/([^/]+)/blob/(.+)$", u or "")
    if not m:
        return None, None
    kind = "pdf" if m.group(3).lower().endswith(".pdf") else "img" if m.group(3).lower().endswith(IMG_EXT) else None
    return (f"https://raw.githubusercontent.com/{m.group(1)}/{m.group(2)}/{m.group(3)}", kind) if kind else (None, None)

# ---- KiCanvas test (d, 2026-09-28 02:15; branch kicanvas-test only). KiCanvas (MIT, theacodes/kicanvas) renders
# KiCad 6+ schematics and boards in the browser. Built from source with one patch (site/kicanvas/*.patch: boards open
# fitted to their outline). KiCad 4/5 boards are left out: their footprints do not draw and some crash the viewer.
# data/kicad-versions.tsv = the "(version N)" in each .kicad_pcb header, read with a range request.
KC_MIN = 20211014          # KiCad 6.0 file format
KC_MAX = 20260206          # newest board format the viewer draws; 20260901 boards open black (Encore, 2026-12-22)
_kcver = {}
def kicad_version(repo, path):
    if not _kcver:
        fn = os.path.join(ROOT, "data", "kicad-versions.tsv")
        if os.path.exists(fn):
            for l in open(fn, encoding="utf-8"):
                f = l.rstrip("\r\n").split("\t")
                if len(f) == 3 and f[0] != "repo":
                    _kcver[(f[0], f[1])] = int(f[2]) if f[2].isdigit() else 0
        _kcver.setdefault(("", ""), 0)
    return _kcver.get((repo, path))

def kicad_files(r):
    """(schematics, boards the viewer can draw, boards it cannot): the documents that count and are KiCad files of their own"""
    mine = lambda kind, x: [d for d in documents_of(r, kind) if d["path"].endswith(x) and not d["inside"]]
    pcb, sch = mine("board", ".kicad_pcb"), mine("schematic", ".kicad_sch")
    stems = {d["path"][:-len(".kicad_pcb")] for d in pcb}
    sch.sort(key=lambda d: (not d["main"], d["path"][:-len(".kicad_sch")] not in stems, d["path"].count("/"), d["path"].lower()))   # main sheet first
    pcb.sort(key=lambda d: d["path"].lower())
    ok = [d for d in pcb if KC_MIN <= (kicad_version(d["repo"], d["path"]) or 0) <= KC_MAX]
    return sch[:16], ok[:3], [d for d in pcb if d not in ok]

def why_old(r, old):
    v = {kicad_version(d["repo"], d["path"]) for d in old}
    if None in v or 0 in v or (min(v) < KC_MIN and max(v) > KC_MAX): return "the viewer can't show this board file."
    if max(v) > KC_MAX: return "saved by a newer KiCad version than the viewer can read."
    return "KiCad 5 or older board file; the viewer reads KiCad 6 and newer."

def kicanvas_listed(r):
    """The files the viewer box lists. KiCanvas keys loaded files by basename: a second file with the same name
    would collide, so only the first is kept."""
    sch, ok, old = kicad_files(r)
    seen, files = set(), []
    for d in sch + ok:
        if os.path.basename(d["path"]) not in seen:
            seen.add(os.path.basename(d["path"])); files.append(d)
    return files, old

def kicanvas_box(r):
    files, old = kicanvas_listed(r)
    if not files:
        return ""
    # the commit that the program has read, not the branch: a maker can move or delete files later
    raw = lambda d: f"https://raw.githubusercontent.com/{d['repo']}/{pin_of(r, d['repo'])}/{quote(d['path'], safe='/')}"
    page_ = lambda d: file_url(d["repo"], d["path"], pin_of(r, d["repo"]))
    ns, nb = sum(d["path"].endswith(".kicad_sch") for d in files), sum(d["path"].endswith(".kicad_pcb") for d in files)
    what = " and ".join(x for x in [f"{ns} schematic sheet{'s' if ns != 1 else ''}" if ns else "",
                                     f"{nb} board{'s' if nb != 1 else ''}" if nb else ""] if x)
    items = "".join(f'<li><a class="kcfile small" href="{e(page_(d))}" data-raw="{e(raw(d))}">{e(d["path"])}</a> '
                    f'<a class="kcgh small mute" href="{e(page_(d))}" title="Open on GitHub">↗</a><span class="kcerr small"></span></li>' for d in files)
    skip = (f'<p class="small mute">Not shown: {", ".join(e(os.path.basename(d["path"])) for d in old[:4])}{" …" if len(old) > 4 else ""}'
            f' — {why_old(r, old)}</p>') if old else ""
    return (f'<div class="box kc" id="kicanvas"><h2>Schematic &amp; board viewer</h2>'
            f'<button type="button" class="kcbtn">Open {what} in KiCanvas</button>'
            f'<p class="small mute">KiCanvas is an open-source KiCad viewer; opening it loads the viewer (≈480 KB) and the design files from GitHub. '
            f'Click a file below to show it; ↗ opens it on GitHub.</p>'
            f'<ul class="links kcfiles">{items}</ul>{skip}{missing_sheets(r)}<p class="kcstatus small mute"></p>'
            f'<div class="kcview" hidden></div></div>'
            f'<script type="module" src="../../kc-embed.js?v={_h(KC_JS)}"></script>')

KC_JS = r"""
// KiCanvas test (d, 2026-09-28 02:15; file links drive the viewer, d 03:16).
// The viewer script is imported only when needed. File links switch the main pane through KiCanvas's own
// "context-request" protocol (how its panels reach the project) and the project's public set_active_page(),
// so KiCanvas itself is not patched for this.
function kcProject(embed) {
  let project = null;
  const ev = new Event("context-request", { bubbles: true, composed: true, cancelable: true });
  ev.context_name = "project";
  ev.callback = (ctx) => { ev.stopPropagation(); project = ctx; };
  embed.dispatchEvent(ev);
  return project;
}
// KiCanvas names a fetched file by its URL's last segment, still percent-encoded ("AddaTone%20components.kicad_sch")
const dec = (x) => { try { return decodeURIComponent(x); } catch (e) { return x; } };
const base = (u) => dec(u.split("/").pop());
const wait = (ms) => new Promise((r) => setTimeout(() => r(false), ms));
document.querySelectorAll(".kc").forEach((box) => {
  const btn = box.querySelector(".kcbtn"), view = box.querySelector(".kcview"), st = box.querySelector(".kcstatus");
  const links = [...box.querySelectorAll(".kcfile")];
  let ready = null;
  const mark = (a) => links.forEach((l) => l.classList.toggle("on", l === a));
  async function open() {
    btn.disabled = true; btn.textContent = "Loading KiCanvas…"; st.textContent = "";
    try { await import(new URL("kicanvas.js", import.meta.url).href); }
    catch (err) { btn.textContent = "Could not load the viewer (" + err.message + ")"; return null; }
    // a file that is gone (renamed or deleted on GitHub) would stop the whole viewer from loading: check first
    const res = await Promise.all(links.map((a) => fetch(a.dataset.raw, { method: "HEAD" }).then((r) => r.ok ? "" : "HTTP " + r.status, (e) => "unreachable")));
    const good = links.filter((a, i) => { if (res[i]) { a.nextElementSibling.nextElementSibling.textContent = " — could not load (" + res[i] + ")"; a.classList.add("bad"); } return !res[i]; });
    if (!good.length) { btn.textContent = "None of the files could be loaded"; return null; }
    const el = document.createElement("kicanvas-embed");
    el.setAttribute("controls", "full"); el.setAttribute("theme", "kicad");  // ignored by this KiCanvas build (viewers use Witch Hazel); left in case a later build honours it. d 08:45: no workaround
    for (const a of good) { const s = document.createElement("kicanvas-source"); s.setAttribute("src", a.dataset.raw); el.append(s); }
    view.replaceChildren(el); view.hidden = false; btn.hidden = true;
    st.textContent = "Reading " + good.length + " file" + (good.length > 1 ? "s" : "") + "…";
    const project = kcProject(el);
    // "context-request" is KiCanvas-internal: if a future KiCanvas drops it, the viewer still works, only our links don't
    if (!project) { st.textContent = "The file links can't switch this viewer; use the folder icon in its right-hand bar."; return null; }
    const ok = await Promise.race([project.loaded.then(() => true), wait(45000)]);
    if (!ok) {   // a failed download or a file KiCanvas cannot parse: let the reader try again
      st.textContent = "The viewer could not load these files (a network hiccup, or a file it can't read). Try again, or use the GitHub links.";
      view.hidden = true; view.replaceChildren(); btn.hidden = false; btn.disabled = false; btn.textContent = "Try again"; ready = null;
      return null;
    }
    st.textContent = "";
    return { el, project };
  }
  async function show(a) {
    ready ||= open();
    const v = await ready;
    if (!v) return null;
    if (a.classList.contains("bad")) return false;
    const page = [...v.project.pages()].find((p) => dec(p.filename) === base(a.dataset.raw));
    if (!page) { a.nextElementSibling.nextElementSibling.textContent = " — the viewer could not read this file"; return false; }
    v.project.set_active_page(page); mark(a); return true;
  }
  // open on the first schematic (root sheet first); if KiCanvas could not read it, the next file that works
  btn.addEventListener("click", async () => {
    const order = [...links.filter((a) => a.dataset.raw.endsWith(".kicad_sch")), ...links.filter((a) => !a.dataset.raw.endsWith(".kicad_sch"))];
    for (const a of order) if ((await show(a)) !== false) break;   // shown, or the viewer itself failed
  });
  links.forEach((a) => a.addEventListener("click", (ev) => {
    if (ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;   // new tab etc. still goes to GitHub
    ev.preventDefault(); show(a).then(() => view.scrollIntoView({ behavior: "smooth", block: "nearest" }));
  }));
});
"""

def schem_box(r):
    raw, kind = schem_raw(r["schematic"])
    if not raw:
        return ""
    u = r["schematic"]
    head = f'<div class="box schem" id="schematic"><h2>Schematic</h2><p class="url small"><a href="{e(u)}">{e(u)}</a></p>'
    if kind == "img":
        return head + f'<div class="view"><a href="{e(u)}"><img src="{e(raw)}" loading="lazy" alt="Schematic: {e(schem_name(u))}"></a></div></div>'
    return head + (f'<div class="view pdfview" data-src="{e(raw)}" data-href="{e(u)}"><p class="pdfstatus">Loading PDF…</p>'
                   f'<noscript><p class="pdfstatus">Showing the PDF here needs JavaScript; use the link above.</p></noscript></div></div>'
                   f'<script type="module" src="../../schem.js?v={_h(SCHEM_JS)}"></script>')

# ---- 3D view of STL panel files (d, 2026-09-28 02:04). three.js from jsdelivr, loaded only on click;
# the model is fetched from raw.githubusercontent.com (Git LFS pointers retried on media.githubusercontent.com).
THREE_V = "0.170.0"
STL_HEAD = ('<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@' + THREE_V + '/build/three.module.min.js",'
            '"three/addons/":"https://cdn.jsdelivr.net/npm/three@' + THREE_V + '/examples/jsm/"}}</script>')

def stl_files(r):
    return [f for f in panel_files(r)[0] if f.lower().endswith(".stl")]

def stl_box(r):
    fs = stl_files(r)[:4]
    if not fs:
        return ""
    br, rp = repo_branch(r["repo"]), r["repo"]
    btns = "".join(f'<button type="button" class="stlbtn" data-name="{e(link_name(gh_blob(r, f)))}" data-href="{e(gh_blob(r, f))}" '
                   f'data-raw="{e(f"https://raw.githubusercontent.com/{rp}/{br}/{quote(f, safe=chr(47))}")}" '
                   f'data-media="{e(f"https://media.githubusercontent.com/media/{rp}/{br}/{quote(f, safe=chr(47))}")}">'
                   f'View in 3D: {e(link_name(gh_blob(r, f)))}</button>' for f in fs)
    return (f'<div class="box stl" id="stl"><h2>3D model</h2>{btns}<p class="stlstatus small mute"></p>'
            f'<div class="stlview" hidden></div><p class="stlhint small mute" hidden>drag to rotate · scroll or pinch to zoom · right-drag to pan</p></div>'
            f'<script type="module" src="../../stl.js?v={_h(STL_JS)}"></script>')

STL_JS = r"""
// STL panel viewer (d, 2026-09-28 02:04): three.js is fetched only when a button is clicked.
let lib;
const libs = () => lib ||= Promise.all([import("three"), import("three/addons/loaders/STLLoader.js"), import("three/addons/controls/OrbitControls.js")]);
async function getStl(raw, media) {
  let r = await fetch(raw);
  if (!r.ok) throw new Error("HTTP " + r.status);
  let b = await r.arrayBuffer();
  if (b.byteLength < 400 && new TextDecoder().decode(b).startsWith("version https://git-lfs")) {   // Git LFS pointer
    r = await fetch(media);
    if (!r.ok) throw new Error("Git LFS file, HTTP " + r.status);
    b = await r.arrayBuffer();
  }
  return b;
}
function show(view, [THREE, { STLLoader }, { OrbitControls }], buf) {
  if (view._dispose) view._dispose();
  const g = new STLLoader().parse(buf);
  g.computeBoundingBox();
  let s = g.boundingBox.getSize(new THREE.Vector3());
  // a panel is a plate: turn its thinnest axis toward the viewer, then stand its long side upright
  if (s.x <= s.y && s.x <= s.z) g.rotateY(Math.PI / 2); else if (s.y <= s.x && s.y <= s.z) g.rotateX(Math.PI / 2);
  g.computeBoundingBox(); s = g.boundingBox.getSize(new THREE.Vector3());
  if (s.x > s.y) g.rotateZ(Math.PI / 2);
  g.center(); g.computeBoundingBox(); s = g.boundingBox.getSize(new THREE.Vector3());
  const w = view.clientWidth, h = Math.max(260, Math.min(460, Math.round(w * 1.3)));
  const ren = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  ren.setPixelRatio(Math.min(devicePixelRatio, 2)); ren.setSize(w, h);
  view.replaceChildren(ren.domElement);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, w / h, 0.1, 100000);
  const fit = Math.max(s.y, s.x * h / w) / 2 / Math.tan(Math.PI * 15 / 180) * 1.15 + s.z;
  cam.position.set(fit * 0.25, fit * 0.12, fit);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x445066, 1.6));
  const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(0.6, 0.8, 1); cam.add(key); scene.add(cam);
  scene.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0xb9bdc4, metalness: 0.25, roughness: 0.55, side: THREE.DoubleSide })));
  const ctl = new OrbitControls(cam, ren.domElement);
  const draw = () => ren.render(scene, cam);
  ctl.addEventListener("change", draw); draw();
  const ro = new ResizeObserver(() => { const w2 = view.clientWidth; if (w2 && w2 !== ren.domElement.width / ren.getPixelRatio()) { ren.setSize(w2, h); cam.aspect = w2 / h; cam.updateProjectionMatrix(); draw(); } });
  ro.observe(view);
  view._dispose = () => { ro.disconnect(); ctl.dispose(); g.dispose(); ren.dispose(); };
}
document.querySelectorAll(".stl").forEach(box => box.querySelectorAll(".stlbtn").forEach(btn => btn.addEventListener("click", async () => {
  const view = box.querySelector(".stlview"), st = box.querySelector(".stlstatus"), hint = box.querySelector(".stlhint");
  box.querySelectorAll(".stlbtn").forEach(b => b.classList.toggle("on", b === btn));
  st.textContent = "Loading " + btn.dataset.name + "…"; view.hidden = false;
  try {
    const [three, buf] = await Promise.all([libs(), getStl(btn.dataset.raw, btn.dataset.media)]);
    show(view, three, buf); st.textContent = ""; hint.hidden = false;
  } catch (err) {
    view.hidden = true; hint.hidden = true;
    st.textContent = "Could not show the model here (" + err.message + "). ";
    const a = document.createElement("a"); a.href = btn.dataset.href; a.textContent = "Open it on GitHub"; st.append(a);
  }
})));
"""

def link_or_text(s):
    if is_url(s):
        return f'<a href="{e(s)}">{e(short_url(s))}</a>'
    return nd(s)

def chips(r):
    out = []
    c = r["components"]
    out.append(f'<span class="chip{"" if c else " dim"}">{e(c) if c else "mounting n/d"}</span>')
    for f in files_of(r):
        out.append(f'<span class="chip">{e(f)}</span>')
    if r["prototype"] == "X":
        out.append('<span class="chip warn">prototype</span>')
    elif r["prototype"] == "?":
        out.append('<span class="chip warn">prototype?</span>')
    return "".join(out)

# ---------------------------------------------------------------- index

SCHEM_JS = r"""
// Module pages: show a PDF schematic inline (d, 2026-09-26 15:59).
// GitHub serves raw PDFs as octet-stream with X-Frame-Options: deny, so they can't be iframed directly. The raw
// host allows CORS, so we fetch the bytes and:
//  - desktop browsers with a built-in PDF viewer: wrap them as an application/pdf File, iframe its blob: URL
//    (native zoom / search / pages). The blob URL is made fresh on every page view and dies with the page.
//  - touch devices, or no built-in viewer: draw each page to a canvas with PDF.js, lazily.
const PDFJS = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/";
const box = document.querySelector(".pdfview");
if (box) {
  const st = box.querySelector(".pdfstatus");
  const fail = () => { st.innerHTML = 'Couldn’t show this PDF here. <a href="' + box.dataset.href + '">Open it on GitHub</a>.'; };
  const near = (el, fn) => { const io = new IntersectionObserver(es => { if (es.some(x => x.isIntersecting)) { io.disconnect(); fn(); } }, { rootMargin: "800px" }); io.observe(el); };
  const native = navigator.pdfViewerEnabled === true && !matchMedia("(pointer: coarse)").matches;
  near(box, async () => {
    try {
      const res = await fetch(box.dataset.src);
      if (!res.ok) throw new Error("HTTP " + res.status);
      const buf = await res.arrayBuffer();
      if (native) {
        const name = decodeURIComponent(box.dataset.src.split("/").pop());
        const url = URL.createObjectURL(new File([buf], name, { type: "application/pdf" }));
        const f = document.createElement("iframe");
        f.className = "pdfframe"; f.title = "Schematic: " + name; f.src = url;
        st.remove(); box.appendChild(f);
        return;
      }
      await canvases(buf);
    } catch (err) { console.error(err); fail(); }
  });
  async function canvases(buf) {
    const lib = await import(PDFJS + "pdf.min.mjs");
    lib.GlobalWorkerOptions.workerSrc = PDFJS + "pdf.worker.min.mjs";
    const doc = await lib.getDocument({ data: new Uint8Array(buf) }).promise;
    const first = (await doc.getPage(1)).getViewport({ scale: 1 });
    st.textContent = doc.numPages > 1 ? doc.numPages + " pages" : "";
    if (!st.textContent) st.remove();
    for (let i = 1; i <= doc.numPages; i++) {
      const wrap = document.createElement("div"); wrap.className = "pdfpage";
      wrap.style.aspectRatio = first.width + " / " + first.height;
      box.appendChild(wrap);
      near(wrap, async () => {
        try {
          const page = await doc.getPage(i), v1 = page.getViewport({ scale: 1 });
          wrap.style.aspectRatio = v1.width + " / " + v1.height;
          // sharp enough to read part values: 2x the shown width, capped at ~16 Mpx (iOS canvas limit)
          let scale = wrap.clientWidth * Math.max(2, window.devicePixelRatio || 1) / v1.width;
          scale = Math.min(scale, Math.sqrt(16e6 / (v1.width * v1.height)));
          const vp = page.getViewport({ scale }), c = document.createElement("canvas");
          c.width = Math.floor(vp.width); c.height = Math.floor(vp.height);
          c.setAttribute("aria-label", "Schematic page " + i);
          wrap.appendChild(c);
          await page.render({ canvasContext: c.getContext("2d"), viewport: vp }).promise;
        } catch (err) { console.error(err); wrap.remove(); }
      });
    }
  }
}
"""

JS = r"""
(function(){
const rows=window.__ROWS__;
const $=s=>document.querySelector(s), $$=(s,el=document)=>[...el.querySelectorAll(s)];
const FACETS=["tags","lic","terms","mount","files","smt","license","proto","maker"];
const state={q:"",tags:new Set(),lic:new Set(),terms:new Set(),mount:new Set(),files:new Set(),smt:new Set(),license:new Set(),proto:new Set(),maker:new Set(),mode:{},fsort:{},pmode:"hide",panelOnly:false,view:"table",sort:"name",dir:"asc"};
// --- read URL
const sp=new URLSearchParams(location.search);
for(const k of FACETS){for(const v of sp.getAll(k))state[k].add(v);if(sp.get(k+"_mode")==="all")state.mode[k]="all";const fs=sp.get(k+"_sort");if(fs==="name"||fs==="count")state.fsort[k]=fs;}
if(sp.get("proto_mode")==="show")state.pmode="show";if(sp.get("panel")==="1")state.panelOnly=true;if(sp.get("q"))state.q=sp.get("q");if(sp.get("view"))state.view=sp.get("view");if(sp.get("sort"))state.sort=sp.get("sort");if(sp.get("dir"))state.dir=sp.get("dir");
function writeURL(){const p=new URLSearchParams();if(state.q)p.set("q",state.q);for(const k of FACETS){for(const v of state[k])p.append(k,v);if(state.mode[k]==="all")p.set(k+"_mode","all");if(state.fsort[k])p.set(k+"_sort",state.fsort[k]);}
 if(state.pmode==="show")p.set("proto_mode","show");if(state.panelOnly)p.set("panel","1");if(state.view!=="table")p.set("view",state.view);if(state.sort!=="name")p.set("sort",state.sort);if(state.dir!=="asc")p.set("dir",state.dir);
 history.replaceState(null,"",location.pathname+(p.toString()?"?"+p:""));}
// --- facets
const facetDefault={maker:"name"};
// fixed value order (d 05:54): SMT grades in the audit's order; part-number kinds a-z, never by count (they rank equal)
const SMTSHORT={"Placement-ready":"placement-ready","Parts identified":"parts identified","Needs cleanup":"needs cleanup","No parts for a factory":"none for a factory","SMD parts optional":"SMD optional","No SMD parts":"no SMD"};
const FIXED={smt:window.__SMT__};   // SMT_ORDER in build.py
function facetHTML(name,key,counts){const by=state.fsort[name]||facetDefault[name]||"count";
 const vals=FIXED[name]?[...FIXED[name].filter(v=>counts.has(v)),...[...counts.keys()].filter(v=>!FIXED[name].includes(v)).sort()]:[...counts.keys()].sort((a,b)=>by==="name"?a.localeCompare(b):counts.get(b)-counts.get(a)||a.localeCompare(b));
 return vals.map(v=>`<label><input type="checkbox" value="${esc(v)}" ${state[key].has(v)?"checked":""}><span>${esc(v)}</span><span class="n">${counts.get(v)}</span></label>`).join("");}
const REG=[];   // live counts (d 06:43): every filter recounts from the modules matching all the OTHER filters
function facet(name,key,getter){const box=$("#f-"+name);const counts=new Map();
 for(const r of rows){for(const v of getter(r))counts.set(v,(counts.get(v)||0)+1);}
 const reg={name,key,getter,box,cur:counts};REG.push(reg);
 box.innerHTML=facetHTML(name,key,counts);
 box.addEventListener("change",ev=>{const v=ev.target.value;ev.target.checked?state[key].add(v):state[key].delete(v);render();});
 const fs=$(`.fsort[data-f=${name}]`);if(fs){$$("input",fs).forEach(i=>i.checked=(state.fsort[name]||facetDefault[name]||"count")===i.value);
  fs.addEventListener("change",ev=>{state.fsort[name]=ev.target.value;box.innerHTML=facetHTML(name,key,reg.cur);recount();
   const q=$("#maker-q");if(name==="maker"&&q&&q.value){q.dispatchEvent(new Event("input"));}writeURL();});}}
function makerLinks(r){return r.mk.map(([s,m])=>`<a class="mk" href="?maker=${encodeURIComponent(m)}">${esc(s)}</a>`).join(" + ");}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
const G={tags:r=>r.tags,lic:r=>r.lic||[],terms:r=>r.terms||[],mount:r=>[r.mount],files:r=>r.files,smt:r=>[r.smt],license:r=>[r.license||"not determined"],proto:r=>r.proto==="X"?["prototype"]:r.proto==="?"?["prototype?"]:[],maker:r=>r.makers};
if($("#f-tags"))facet("tags","tags",G.tags);if($("#f-lic"))facet("lic","lic",G.lic);if($("#f-terms"))facet("terms","terms",G.terms);facet("mount","mount",G.mount);facet("files","files",G.files);facet("smt","smt",G.smt);if($("#f-license"))facet("license","license",G.license);facet("proto","proto",G.proto);facet("maker","maker",G.maker);
$("#maker-q").addEventListener("input",ev=>{const q=ev.target.value.toLowerCase();$$("#f-maker label").forEach(l=>l.style.display=l.textContent.toLowerCase().includes(q)?"":"none");});
// --- filter
function match(r,ignoreProto,skip){
 if(state.q){const q=state.q.toLowerCase();if(!(r.name+" "+r.creator+" "+r.type+" "+r.notes+" "+(r.bn||"")+" "+r.license).toLowerCase().includes(q))return false;}
 if(state.panelOnly&&!r.pnl&&skip!=="panel")return false;
 if(!ignoreProto&&skip!=="proto"&&!state.proto.size&&state.pmode==="hide"&&r.proto)return false;
 for(const k of FACETS){if(k!==skip&&state[k].size){const vs=G[k](r);const ok=state.mode[k]==="all"?[...state[k]].every(v=>vs.includes(v)):vs.some(v=>state[k].has(v));if(!ok)return false;}}
 return true;}
function sorted(list){const k=state.sort,d=state.dir==="asc"?1:-1;
 const key=r=>k==="name"?r.name.toLowerCase():k==="maker"?r.creator.toLowerCase():k==="date"?(r.date||(d>0?"9999":"")):k==="type"?r.type.toLowerCase():k==="mount"?r.mount:k==="parts"?(r.parts==null?(d>0?1e9:-1):r.parts):k==="hp"?(r.hp==null?(d>0?1e9:-1):r.hp):k==="smt"?r.so:r.name.toLowerCase();
 return list.sort((a,b)=>{const x=key(a),y=key(b);return x<y?-d:x>y?d:a.name.localeCompare(b.name);});}
// --- render
function chip(r){let s=r.tags.filter(t=>t!=="not mapped").map(t=>`<span class="chip tag">${esc(t)}</span>`).join("");s+=r.licchips||"";s+=`<span class="chip${r.components?"":" dim"}">${r.components?esc(r.components):"mounting n/d"}</span>`;
 for(const f of r.files)s+=`<span class="chip">${esc(f)}</span>`;
 if(r.proto==="X")s+='<span class="chip warn">prototype</span>';else if(r.proto==="?")s+='<span class="chip warn">prototype?</span>';return s;}
function card(r){const meta=[r.hpt&&r.hpt!=="?"?r.hpt:"",r.parts==null?"":r.parts+" parts"].filter(Boolean).join(" · ");return `<div class="card">${meta?`<div class="parts">${esc(meta)}</div>`:""}<div class="name"><a href="m/${r.slug}/">${esc(r.name)}</a></div><div class="maker">${makerLinks(r)}</div><div class="type">${r.type?esc(r.type):'<span class="nd">type not determined</span>'}</div><div class="chips">${chip(r)}</div></div>`;}
const TH=(p,d)=>"https://wsrv.nl/?url="+encodeURIComponent(/^https?:/.test(p)?p:"https://raw.githubusercontent.com/"+p)+(/\.(svg|ai)$/i.test(p)?"&trim=10&bg=d6d2c8":"")+"&w=56&h=64&fit=inside"+(/\.(svg|ai)$/i.test(p)?"":"&we")+"&output=webp&q=75"+(d>1?"&dpr=2":"");
function pic(r){return r.ph?`<a href="m/${r.slug}/" tabindex="-1"><img loading="lazy" decoding="async" alt="" src="${TH(r.ph,1)}" srcset="${TH(r.ph,1)} 1x, ${TH(r.ph,2)} 2x" onerror="this.remove()"></a>`:"";}
function table(list){const h=[["img",""],["name","Module"],["maker","Maker"],["type","Type"],["mount","Mounting"],["smt","SMT"],["hp","HP"],["parts","Parts"],["files","Files"],["license","License"],["date","Date"]];
 return `<table class="list"><thead><tr>${h.map(([k,l])=>`<th data-k="${k}" ${state.sort===k?`data-dir="${state.dir}"`:""}>${l}</th>`).join("")}</tr></thead><tbody>${list.map(r=>`<tr><td class="im">${pic(r)}</td><td><a href="m/${r.slug}/">${esc(r.name)}</a>${r.proto?` <span class="chip warn">${r.proto==="X"?"prototype":"prototype?"}</span>`:""}</td><td>${makerLinks(r)}</td><td>${esc(r.type)}</td><td>${r.components?esc(r.components):'<span class="nd">n/d</span>'}</td><td class="small nw" title="${esc(r.smt+(r.pn.length?" ("+r.pn[0]+" part numbers)":"")+(r.smt==="Not checked"?": the program found nothing that settles it":""))}">${r.smt==="Not checked"?'<span class="nd">not checked</span>':esc(SMTSHORT[r.smt]||r.smt)}</td><td class="num">${r.hpt&&r.hpt!=="?"?esc(r.hpt):r.hpt==="?"?'<span class="nd" title="panel files present, HP not determined">?</span>':'<span class="nd">—</span>'}</td><td class="num" title="${r.parts==null?"":r.pp==null?"board parts only; panel hardware not counted":"includes "+r.pp+" panel parts"}">${r.parts==null?'<span class="nd">—</span>':r.parts+(r.pooled?'<span class="mute" title="summed over the boards of the module">*</span>':'')}</td><td>${r.files.join(", ")}</td><td>${r.licchips||(r.license?esc(r.license):'<span class="nd">n/d</span>')}</td><td class="mute">${r.pg?`<span title="from a web page (fetched ${esc(r.pg)}): no commit date">—</span>`:esc(r.date)||"—"}</td></tr>`).join("")}</tbody></table>`;}
// values of the same filter don't narrow each other ("any"); a filter set to "all" does narrow itself
function recount(){for(const f of REG){const skip=state.mode[f.name]==="all"?null:f.name;const c=new Map();
  for(const r of rows){if(!match(r,false,skip))continue;for(const v of f.getter(r))c.set(v,(c.get(v)||0)+1);}
  f.cur=c;$$("label",f.box).forEach(l=>{const i=l.querySelector("input"),n=l.querySelector(".n");if(!i||!n)return;const k=c.get(i.value)||0;n.textContent=k;l.classList.toggle("zero",!k&&!i.checked);});}
 const po=$("#panel-only");if(po){const n=po.parentNode.querySelector(".n");if(n){const k=rows.filter(r=>r.pnl&&match(r,false,"panel")).length;n.textContent=k;po.parentNode.classList.toggle("zero",!k&&!po.checked);}}}
function render(){recount();const list=sorted(rows.filter(r=>match(r)));const hid=(!state.proto.size&&state.pmode==="hide")?rows.filter(r=>r.proto&&match(r,true)).length:0;
 $("#count").textContent=`${list.length} of ${rows.length} modules`+(hid?` · ${hid} prototypes hidden`:"");
 const pm=$(".pmode");if(pm)pm.classList.toggle("off",state.proto.size>0);
 const out=$("#out");out.innerHTML=state.view==="grid"?`<div class="grid">${list.map(card).join("")}</div>`:table(list);
 if(state.view==="table")$$("#out th").forEach(th=>th.addEventListener("click",()=>{const k=th.dataset.k;if(k==="files"||k==="img")return;if(state.sort===k)state.dir=state.dir==="asc"?"desc":"asc";else{state.sort=k;state.dir="asc";}$("#sort").value=state.sort;render();}));
 $$(".toolbar [data-view]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.view===state.view));writeURL();}
$("#q").value=state.q;$("#q").addEventListener("input",ev=>{state.q=ev.target.value.trim();render();});
$("#sort").value=state.sort;$("#sort").addEventListener("change",ev=>{state.sort=ev.target.value;state.dir=ev.target.value==="date"?"desc":"asc";render();});
$$(".toolbar [data-view]").forEach(b=>b.addEventListener("click",()=>{state.view=b.dataset.view;render();}));
$$(".mode").forEach(m=>{const k=m.dataset.f;const sync=()=>$$("input",m).forEach(i=>i.checked=(state.mode[k]||"any")===i.value);sync();
 m.addEventListener("change",ev=>{state.mode[k]=ev.target.value;render();});});
const po=$("#panel-only");if(po){po.checked=state.panelOnly;po.addEventListener("change",ev=>{state.panelOnly=ev.target.checked;render();});}
const pm=$(".pmode");if(pm){$$("input",pm).forEach(i=>i.checked=state.pmode===i.value);pm.addEventListener("change",ev=>{state.pmode=ev.target.value;render();});}
$("#clear").addEventListener("click",()=>{state.q="";state.mode={};state.pmode="hide";state.panelOnly=false;$$(".pmode input").forEach(i=>i.checked=i.value==="hide");$$(".mode input").forEach(i=>i.checked=i.value==="any");for(const k of FACETS)state[k].clear();$("#q").value="";$$("aside input[type=checkbox]").forEach(c=>c.checked=false);render();});
if(matchMedia("(max-width:640px)").matches)$$("aside details").forEach(d=>d.open=false);
if(matchMedia("(max-width:640px)").matches)$$("aside details").forEach(d=>d.open=false);
render();
})();
"""

# ---- SMT assembly readiness (d 05:54, via the working-branch session's note 2026-09-28-0557): the grade of the whole module from
# answers.tsv, and the grade of each board from grades.tsv.
# The order, from best to worst (d, 2026-12-28): cpl-ready, parts-identified, needs-cleanup. Part numbers never change a grade, so the
# sentence about them stands by itself. What a KiCad file doesn't mark as SMD gets a warning and no lower grade.
# d's wording rules: part-number kinds rank equal (no LCSC-first order, no "JLCPCB-ready"); never say "assembly-ready"; no-smd is neutral; rows the program could not read are "not checked", never a negative.
# Every sentence about the assembly comes from the tables below, chosen by everything that decides whether it is true: the grade, the
# THT/SMD answer, and what the grade rests on. A case that isn't in them stops the build (smt_problems) and never gets a general
# sentence (d, 2026-12-27: 'why is so much of the text wrong?'). What each grade means: spec-post-beta.md, 'Assembly grade'.
# site/smt_test.py goes through all situations that the component program allows, also those that no module has today.
SMT_ORDER = ["Placement-ready", "Parts identified", "Needs cleanup", "No parts for a factory", "SMD parts optional", "No SMD parts", "Not checked"]
SMT_WHERE = {   # what the grade rests on -> how the positions are known. {b}, {p}: 's' if there are several board or placement files
    "board": "a placement (CPL) file can be made from the board file{b}", "placement": "the designer's placement file{p} {show} where the SMD parts go",
    "both": "the board files or the designer's placement file{p} {show} where the SMD parts go", "no board": "the designer's placement file{p} {show} where the parts go",
    # the placement file doesn't name all SMD parts, but the board file has the positions of the others
    "together": "the board file{b} and the designer's placement file{p} together show where the SMD parts go"}
SMT_NUMBERS = {     # do the parts for the factory have a part number? -> how many of them do: all, some, none, or it is only one part
    "all": ". Every one of the {n} parts for the factory has a part number", "some": ". {having} of the {n} parts for the factory {have} a part number",
    "none": ". None of the {n} parts for the factory has a part number", "one": ". The only part for the factory has a part number", "not one": ". The only part for the factory has no part number"}
# The program compares the placement files with the board file. It can't tell why a part is missing in one of them: a design file can hold
# several circuit boards (p191), the maker can leave parts out on purpose, or a file is older. So no sentence gives a reason or blames anybody.
SMT_ABSENT = {
    "some": ". The placement file{p} {dont} name {absent} of the {of} SMD parts in {boards}, so look at {them} before you order",
    "all": ". The placement file{p} {dont} name any of the SMD parts in {boards}"}
# What keeps a grade from being higher ('lacking' in grades.tsv), what doesn't change it ('remarks'), and where the placement files and the
# board file differ ('contradictions'). The keys are the program's own words (data/components/grades.py). An unknown one stops the build.
SMT_LACKING = {      # each of these texts has to fit one part and several
    "no reference": "no reference in the board file", "same reference twice": "another part has the same reference",
    "not in the placement file": "not in the placement file", "another value": "another document gives another value", "another package": "another document gives another package",
    "another side": "on the other side in a placement file", "another mark": "marked as 'not fitted' or 'not in BOM' in only some of the documents"}
SMT_UNSURE = {      # why the documents don't settle which parts a module without a readable board needs
    "no reference": "no reference", "same reference twice": "the same reference stands there more than once", "no value": "no exact value and no part number", "nobody knows whether it is SMD": "SMD or through-hole isn't stated"}
SMT_REMARKS = {"no number": "no part number", "not marked as SMD": "", "another value": "another document gives another value", "another package": "another document gives another package"}
SMT_EXPORT = {      # the warning about parts that a KiCad file doesn't mark as SMD: one part, or several
    1: "The board file doesn't mark this SMD part as SMD, so KiCad can leave it out. When you export a placement file, make sure that it contains this part:",
    2: "The board file doesn't mark these SMD parts as SMD, so KiCad can leave them out. When you export a placement file, make sure that it contains them:"}
SMT_DIFFERS = {
    "not in the placement file": "not in the placement file", "not on the board": "in {file}, but not in the board file",
    "another value": "{own} in the board file, {theirs} in {file}", "another package": "{own} in the board file, {theirs} in {file}",
    "another side": "on the {own} in the board file, on the {theirs} in {file}", "another mark": "marked as '{own}' in the board file, but named in {file}", "another mark, file": "marked as '{theirs}' in {file}, but not in the board file"}
SMD_NEEDED, OPEN = ("SMD", "both"), ("",)      # the answers. A blank one is open
SMT_LISTED = "the maker's {source} {say} which SMD parts the module needs, but the program found no board file or placement file that it can use, and a factory also needs the positions of the parts"
SMT_UNCLEAR = "in a board file, at least one SMD part has no reference or the same one as another part, so a factory can't tell which part is meant"
SMT_TEXTS = [   # grade, answers, label, sentence
    ("cpl-ready", SMD_NEEDED + OPEN, "Placement-ready", "{where}{absent}{numbers}"),
    ("parts-identified", SMD_NEEDED + OPEN, "Parts identified", SMT_LISTED + "{numbers}"),
    ("needs-cleanup", SMD_NEEDED + OPEN, "Needs cleanup", SMT_UNCLEAR + "{absent}{numbers}"),
    ("cpl-ready", ("THT",), "SMD parts optional", "{optional}. If a factory solders the SMD parts: {where}{absent}{numbers}"),
    ("parts-identified", ("THT",), "SMD parts optional", "{optional}. If a factory solders the SMD parts: " + SMT_LISTED + "{numbers}"),
    ("needs-cleanup", ("THT",), "SMD parts optional", "{optional}. If a factory solders the SMD parts: " + SMT_UNCLEAR + "{absent}{numbers}"),
    ("no-smd", ("THT",), "No SMD parts", "the {files} {have} none for a factory"),
    ("no-smd", SMD_NEEDED, "No parts for a factory", "the module needs some SMD soldering, but the {files} {have} no SMD part for a factory"),
    ("no-smd", OPEN, "No parts for a factory", "the {files} {have} no SMD part for a factory, but the mounting isn't settled")]
SMT_BOARD = {"cpl-ready": "Placement-ready", "parts-identified": "Parts identified", "needs-cleanup": "Needs cleanup", "no-smd": "No SMD parts for a factory"}
SMT_NOT = {     # why there is no grade -> sentence
    "THT": "from Mounting: every part is through-hole",
    "unreadable": "a board file can't be read: {names}",
    "left out": "a board file is too large for the program: {names}",
    "missing": "a board file is named, but there is no copy to read: {names}",
    "nothing says whether the components are SMD": "the documents don't say which parts are SMD",
    "the documents don't say enough about every part": "the program found no board file or placement file that it can use, and the maker's other documents don't settle which SMD parts the module needs",
    "the parts list is also for other modules": "the program found no board file or placement file that it can use, and the maker's list of parts is also for other modules",
    "web page": "the documents are only on a web page",
    "gerbers": "the maker publishes gerbers, but the program can't read from them which part goes where",
    "design files": "the program can't open the maker's design files ({names})",
    "archive": "no board file, gerbers or placement file found, and the program can't open an archive of the maker ({names})",
    "empty board": "the board file has no components on it",
    "not usable": "the program found no board file or placement file that it can use for this module",
    "nothing": "no board file, gerbers or placement file found"}
# THT although SMD parts were counted: the module can be built without them (spec-post-beta.md, 'What if the SMD components are optional?')
SMT_OPTIONAL = "the maker lists {n} SMD part{s}, but the module can be built without SMD soldering"
SMT_OPTIONAL_0 = "the maker's files have SMD parts for a factory, but the module can be built without SMD soldering"     # the program's own THT doesn't count optional parts
DESIGN = (".fzz", ".pcbdoc", ".schdoc", ".epro", ".dip", ".dch", ".lay6")     # formats that the program can't open

_left_out = None
def left_out():
    """the documents that people have ruled out: older versions, templates, boards of other modules"""
    global _left_out
    if _left_out is None:
        with open(os.path.join(ROOT, "data", "components-skips.tsv"), encoding="utf-8", newline="") as f: _left_out = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    return _left_out

def smt_why_not(r):
    """[(key of SMT_NOT, names)] for a module without a grade: one for each reason, because two boards can lack a grade for different ones"""
    w = ANSWERS[r["id"]]["grade_reason"]; L = DOCUMENTS.get(r["id"], []); used = [d for d in L if d["used"] == "yes"]
    if r["components"] == "THT": return [("THT", "")]
    if w and w != "not available":          # 'board: reason | board: reason', or a reason alone
        why = defaultdict(list)
        for board, _, reason in (x.rpartition(": ") for x in results.parts(w)): why[reason] += [os.path.basename(board)] if board else []
        return [("web page" if k == "the documents are only on a web page" else k, ", ".join(n[:3]) + (f" and {len(n) - 3} more" if len(n) > 3 else "")) for k, n in why.items()]
    return [smt_no_board(r, L, used)]

def smt_no_board(r, L, used):
    """(key of SMT_NOT, names): why the program has nothing to grade"""
    if any(d["kind"] == "gerbers" for d in used): return "gerbers", ""         # d, 2026-12-27 on p721: gerbers are a board file too
    boards = [d for d in L if d["kind"] == "board"]
    if boards and all(d["why"] == "no components" for d in boards): return "empty board", ""      # often the empty board of a new KiCad project
    ext = sorted({os.path.splitext(d["document"])[1].lower() for d in used if d["kind"] == "unknown"} & set(DESIGN)); shut = [os.path.basename(d["document"]) for d in used if d["kind"] == "archive" and d["status"] != "readable"]
    if ext and not boards: return "design files", ", ".join(ext)
    if (boards or any(d["kind"] in ("gerbers", "placement file") for d in L) or re.search("kicad|eagle|easyeda|gerber", r["layout"], re.I)
        or any(x["repo"] == r["repo"] and x["path"].endswith((".kicad_pcb", ".brd")) for x in left_out())): return "not usable", ""
    return ("archive", ", ".join(shut)) if shut else ("nothing", "")

def smt_entries(text):
    """[(references, the program's words, details)] of a list in grades.tsv, such as 'R1 (2x), R2: no number · not in the placement file; R3: …'"""
    known = "|".join(map(re.escape, {**SMT_LACKING, **SMT_UNSURE, **SMT_REMARKS, **SMT_DIFFERS})); at = list(re.finditer(rf"(?:^|; )((?:(?!; ).)+?): (?={known})", text))
    return [(m[1].split(", "), text[m.end():n].split(" · ")) for m, n in zip(at, [m.start() for m in at[1:]] + [len(text)])]

def smt_count(refs): return sum(int(m[1]) if (m := re.search(r" \((\d+)x\)$", x)) else 1 for x in refs)

def smt_absent(b):
    """how many SMD parts of this board its placement files don't name"""
    return sum(smt_count(refs) for refs, words in smt_entries(b["contradictions"]) if words[0] == "not in the placement file")

def smt_placed(b):
    """does a placement file say where at least some of the SMD parts of this board go?"""
    return bool(b["placement_files"]) and not (b["board"] and int(b["smd"] or 0) and smt_absent(b) >= int(b["smd"]))

def smt_file(path, others):
    """the name of a file, with as many of its folders as it takes to tell it from the others (p376 has three files called positions.csv)"""
    parts = lambda x: re.split("[/!]", x)
    own = parts(path); n = next((n for n in range(1, len(own)) if not any(x != path and parts(x)[-n:] == own[-n:] for x in others)), len(own))
    name = re.search(r"[^/!]*(?:[/!][^/!]*){%d}$" % (n - 1), path)[0]
    return re.sub("!(.*)", r" (\1)", name)

def smt_words(G, np):
    """the numbers for the sentence. G: the boards with SMD parts. np: how many placement files the page lists"""
    n = sum(int(b["smd"] or 0) + (0 if b["board"] else int(b["unclear"] or 0)) for b in G); having = sum(int(b["identified"] or 0) for b in G)
    P = [b for b in G if b["board"] and b["placement_files"]]; B = [b["board"] for b in G if b["board"]]
    # the page also has the number of all SMD parts, so the sentence names the board file that it means (p367, p369)
    boards = "the board file" if len(B) == 1 else "the board files" if len(P) == len(B) else " and ".join(smt_file(b["board"], B) for b in P)
    absent, of = sum(map(smt_absent, P)), sum(int(b["smd"]) for b in P)
    w = dict(n=n, having=having, have="has" if having == 1 else "have", absent=absent, of=of, them="it" if absent == 1 else "them", boards=boards, p="s" if np > 1 else "", dont="don't" if np > 1 else "doesn't")
    return dict(w, numbers=SMT_NUMBERS[("one" if having else "not one") if n == 1 else "all" if having == n else "some" if having else "none"].format(**w),
                absent=SMT_ABSENT["all" if absent >= of else "some"].format(**w) if absent else ""), absent

def smt_unknown(G):
    """words of the program in grades.tsv that this page has no text for"""
    return [w for b in G for field, known in (("lacking", SMT_LACKING if b["grade"] else SMT_UNSURE), ("remarks", SMT_REMARKS), ("contradictions", SMT_DIFFERS)) for _, words in smt_entries(b[field]) for w in (words[:1] if field == "contradictions" else words) if w not in known]         + [b[f] for b in G for f in ("lacking", "remarks", "contradictions") if b[f] and not smt_entries(b[f])]

def smt_differs(words, files):
    """what a placement file says and what the board file says, in one sentence. files: all placement files of the page"""
    kind = words[0]; w = dict(own="", theirs="", file="a placement file"); short = lambda paths: ", ".join(smt_file(x, files) for x in paths.split(" | "))
    if m := re.fullmatch(r"(.*?) on the board · (.*?) in (.*)", " · ".join(words[1:])): w = dict(own=m[1] or "no value", theirs=m[2] or "no value", file=short(m[3]))
    elif len(words) > 1: w["file"] = short(words[1])
    if kind == "another side": w.update({k: "back" if w[k][:1].lower() == "b" else "front" for k in ("own", "theirs")})
    return SMT_DIFFERS["another mark, file" if kind == "another mark" and w["own"] == "none" else kind].format(**w)

def smt_lists(b, files, several):
    """what somebody has to look at before a factory gets this board, all by name: the parts that nobody can tell apart, the parts that KiCad can leave
    out of a placement file, the parts without a part number, and the differences between the placement files and the board file.
    If no part of the board has a part number, one sentence says so instead of a list. several: the page has several boards"""
    def names(refs):
        return e(", ".join(refs)) if len(refs) <= 15 else f'<details style="display:inline"><summary style="display:inline;cursor:pointer">{e(", ".join(refs[:10]))} and {len(refs) - 10} more</summary> {e(", ".join(refs[10:]))}</details>'
    lack = smt_entries(b["lacking"]); shown = {x for refs, words in lack if "not in the placement file" in words for x in refs}
    differ = [([x for x in refs if words[0] != "not in the placement file" or x not in shown], words) for refs, words in smt_entries(b["contradictions"])]
    out = ""; n = int(b["smd"] or 0) + (0 if b["board"] else int(b["unclear"] or 0)); remarks = smt_entries(b["remarks"])
    unmarked = [x for refs, words in remarks if words == ["not marked as SMD"] for x in refs]; without = [(refs, words) for refs, words in remarks if words[0] == "no number"]
    if unmarked: out += f'<p class="small" style="margin:4px 0 0"><b>Check:</b> {SMT_EXPORT[min(2, smt_count(unmarked))]} {names(unmarked)}.</p>'
    if n and not int(b["identified"] or 0):
        without = [(refs, words) for refs, words in without if len(words) > 1]
        # with a single board, the sentence at the top already says it
        if several: out += '<p class="small mute" style="margin:4px 0 0">' + ("The only SMD part has no part number." if n == 1 else f"None of the {n} SMD parts has a part number.") + "</p>"
    for title, L in (("Has to be settled before a factory can place the parts:", [(refs, "; ".join(SMT_LACKING[w] for w in words)) for refs, words in lack]),
                     ("Parts without a part number:", [(refs, "; ".join(SMT_REMARKS[w] for w in words)) for refs, words in without]),
                     ("Differences between the placement files and the board file:", [(refs, smt_differs(words, files)) for refs, words in differ if refs])):
        if L: out += f'<p class="small mute" style="margin:4px 0 0">{title}</p><ul class="links small">' + "".join(f"<li>{names(refs)}: <span class=\"mute\">{e(t)}</span></li>" for refs, t in L) + "</ul>"
    return out

_smt = {}
def smt(r):
    """dict(label for the filter, says, src, basis), or None if the tables have no sentence for this module"""
    if r["id"] not in _smt:
        a = ANSWERS[r["id"]]; g, n = a["grade"], int(a["smd"] or 0); G = [b for b in GRADES.get(r["id"], []) if b["grade"]]
        optional = ""
        if r["components"] == "THT" and (n or any(int(b["smd"] or 0) for b in G)):
            why = a["reason_by_hand"].rstrip(". ")       # it says how to do without the SMD parts
            optional = (SMT_OPTIONAL.format(n=n, s="s" if n > 1 else "") if n else SMT_OPTIONAL_0) + (f". {why}" if why else "")
        if optional and g in ("", "no-smd"):
            _smt[r["id"]] = dict(label="SMD parts optional", says=optional, src="", basis="")
        elif not g:
            W = smt_why_not(r)
            _smt[r["id"]] = None if any(k not in SMT_NOT for k, _ in W) else dict(label="No SMD parts" if W[0][0] == "THT" else "Not checked", says="; ".join(SMT_NOT[k].format(names=names) for k, names in W), src="", basis="")
        else:
            G = [b for b in G if b["grade"] != "no-smd"] or G; placed = {smt_placed(b) for b in G}
            basis = "list" if g == "parts-identified" else "no board" if not any(b["board"] for b in G) else "both" if len(placed) > 1 else "placement" if placed == {True} else "board"
            T = [(lab, says) for k, answers, lab, says in SMT_TEXTS if k == g and r["components"] in answers]
            n = len([b for b in G if b["board"]]); np = len(documents_of(r, "placement file")); word = dict(b="s" if n > 1 else "", p="s" if np > 1 else "", show="show" if np > 1 or basis == "both" else "shows")
            words, absent = smt_words(G, np); word.update(words)
            where = "together" if absent and basis in ("placement", "both") else "board" if basis == "list" else basis      # the sentence for a list doesn't use it
            files = "board file" + word["b"] if basis not in ("no board", "list") else "maker's files"
            source = sorted({d["kind"] for d in DOCUMENTS.get(r["id"], []) if d["used"] != "no" and d["status"] == "readable" and d["kind"] in ("BOM", "iBOM", "schematic")}) or ["documents"]
            word.update(source=" and ".join(filter(None, [", ".join(source[:-1]), source[-1]])), say="say" if len(source) > 1 or source == ["documents"] else "says")
            first = files if basis not in ("no board", "list") else a["source"].replace(" | ", " and ") or word["source"]
            _smt[r["id"]] = None if len(T) != 1 or smt_unknown(G) else dict(label=T[0][0], says=T[0][1].format(where=SMT_WHERE[where].format(**word), numbers=words["numbers"], absent=words["absent"], source=word["source"], say=word["say"], files=files, have="has" if files == "board file" else "have", optional=optional), basis=basis,
                src=f"from the {first}" + (f" and the designer's placement file{word['p']}" if basis not in ("board", "list") else ""))
    return _smt[r["id"]]

def smt_problems(rows):
    return [f'{r["id"]}: grade {ANSWERS[r["id"]]["grade"] or "none, " + (ANSWERS[r["id"]]["grade_reason"] or "no reason")}, mounting {r["components"] or "blank"}' for r in rows if smt(r) is None]

def pn_kind(r):
    """which kind of part number the parts for a factory have, if all of them have one. The kinds rank equal (d, 2026-09-28 05:48)"""
    if ANSWERS[r["id"]]["grade"] not in ("cpl-ready", "parts-identified"): return ""
    L = [g for g in GRADES.get(r["id"], []) if g["grade"] not in ("", "no-smd")]
    n, lcsc = (sum(int(g[k] or 0) for g in L) for k in ("identified", "lcsc"))
    if n < sum(int(g["smd"] or 0) + (0 if g["board"] else int(g["unclear"] or 0)) for g in L): return ""
    return "" if not n else "LCSC" if lcsc >= n else "mixed" if lcsc else "MPN or SKU"

def smt_cell(r):
    s = smt(r); pn = pn_kind(r)
    if s["label"] == "Not checked": return nd("not checked — " + s["says"])
    if s["label"] in ("No SMD parts", "No parts for a factory") or s["label"] == "SMD parts optional" and not s["src"]:    # no box without SMD parts (d 08:48), so the sentence stands here
        return f'{e(s["label"])} <span class="mute small">· {e(s["says"])}</span>'
    return f'{e(s["label"])}{f" ({e(pn)} part numbers)" if pn else ""} <span class="mute small">· {e(s["src"])} · <a href="#smt">details</a></span>'

def smt_box(r):
    boards = [b for b in GRADES.get(r["id"], []) if b["board"] or b["grade"]]
    if not any(b["grade"] not in ("", "no-smd") for b in boards):   # d 08:48: nothing to say without SMD parts
        return ""
    s = smt(r); pn = pn_kind(r); pl = documents_of(r, "placement file"); alone = s["basis"] in ("no board", "list")
    out = [f'<p style="margin:0 0 6px"><b>{e(s["label"])}</b>{f" ({e(pn)} part numbers)" if pn else ""}: <span class="mute">{e(s["says"])}.</span></p>']
    B = [b for b in boards if int(b["smd"] or 0)]; smd = sum(int(b["smd"]) for b in B); u = sum(int(b["unclear"] or 0) for b in B if not b["board"])
    unclear = f'. For {u} more, the documents don\'t say whether {"it is" if u == 1 else "they are"} SMD' if u else ""
    if smd:
        # not 'on 1 board': one file can hold several circuit boards (p191)
        out.append(f'<p class="small" style="margin:0 0 6px">{smd} SMD part{"s" if smd != 1 else ""} that a factory could place, ' + (("in the maker's documents" if s["basis"] == "list" else "in these files; the program has no board file that it can use") if alone else f'in {len(B)} board file{"s" if len(B) != 1 else ""}') + unclear + '.</p>')
    files = [d["document"] for d in DOCUMENTS.get(r["id"], []) if d["kind"] == "placement file" and d["used"] != "no"]
    say = lambda b: e(SMT_BOARD[b["grade"]]) if b["grade"] else nd(b["reason"])
    li = [f'<li>{e(b["board"])}: {say(b)}{smt_lists(b, files, True)}</li>' for b in boards] if len(boards) > 1 else []
    if not li: out.append(smt_lists(boards[0], files, False))
    if li:
        out.append(f'<ul class="links" style="margin-top:6px">{"".join(li)}</ul>')
    if pl:
        why = lambda d: f' <span class="mute small">not used: {e(d["note"])}</span>' if d["note"] and not alone else ""
        out.append('<p class="small mute" style="margin:6px 0 2px">The designer ships these placement files for machine assembly:</p><ul class="links">'
                   + "".join(f'<li><a href="{e(file_url(d["repo"], d["path"], pin_of(r, d["repo"])))}">{e(d["path"] + (" (" + d["inside"] + ")" if d["inside"] else ""))}</a>{why(d)}</li>' for d in pl) + "</ul>")
    out.append('<p class="small mute" style="margin:8px 0 0">Read from the design files only: part stock, rotations and '
               'assembler rules are not checked. Source: <code>data/components/current/grades.tsv</code>.</p>')
    return f'<div class="box" id="smt"><h2>SMT assembly</h2>{"".join(out)}</div>'

def build_index(rows, typemap, licmap):
    data = [dict(tags=tags_of(r, typemap), makers=makers_of(r), mk=credit_parts(r), parts=(counts_of(r) or {}).get("total"), pp=(counts_of(r) or {}).get("panel"), pooled=(lambda c: bool(c) and c["files"] > 1 and c["source"] == "board")(counts_of(r)),   # in other documents, a part counts once
        lic=[family_label(g) for g in grants_of(r, licmap)], terms=[TERMS_LABEL.get(g["terms"], g["terms"]) for g in grants_of(r, licmap)],
        licchips=" ".join(grant_chip(g) for g in grants_of(r, licmap)) if licmap else "",   # spaces: wrap between chips (d 21:24)
        id=r["id"], slug=r["slug"], name=r["module_name"], creator=r["creator"], type=r["type"],
        license=r["license"], components=r["components"], mount=bucket_components(r["components"]),
        files=files_of(r), proto=r["prototype"], date="" if is_web(r) else r["date"], notes=r["notes"], **({"bn": r["build_notes"]} if r["build_notes"] else {}),
        **({"pg": r["date"]} if is_web(r) else {}),   # web page: the day it was fetched says nothing about the design
        hp=hp_of(r)[0], hpt=hp_of(r)[1], pnl=bool(panel_sources(r)),   # ships panel files; a bare "0HP" (d 08:24) has none
        ph=front_raw(r),
        smt=smt(r)["label"], so=SMT_ORDER.index(smt(r)["label"]), pn=[pn_kind(r)] if pn_kind(r) else [],
    ) for r in rows]
    n_pnl = sum(1 for d in data if d["pnl"])
    MULTI = {"tags", "lic", "terms", "files", "maker"}   # a module can carry several values -> any/all makes sense
    SORTABLE = {"maker", "tags"}                                   # facets with a name/count sort switch
    def facet(name, label, extra="", after=""):
        sw = ""
        if name in MULTI:
            sw += (f'<span class="mute">match</span> <span class="seg mode" data-f="{name}" title="Checked values: match any of them, or all of them">'
                   f'<label><input type="radio" name="mode-{name}" value="any" checked><span>any</span></label>'
                   f'<label><input type="radio" name="mode-{name}" value="all"><span>all</span></label></span>')
        if name in SORTABLE:
            sw += (f' <span class="mute">sort</span> <span class="seg fsort" data-f="{name}" title="Order the list by name or by number of modules">'
                   f'<label><input type="radio" name="sort-{name}" value="name"{" checked" if name == "maker" else ""}><span>a–z</span></label>'
                   f'<label><input type="radio" name="sort-{name}" value="count"{"" if name == "maker" else " checked"}><span>count</span></label></span>')
        if name == "proto":
            sw = (f'<span class="mute">prototypes</span> <span class="seg pmode" title="Hide prototype-marked modules, or show them alongside the rest. Ignored while a mark is checked.">'
                  f'<label><input type="radio" name="pmode" value="hide" checked><span>hide</span></label>'
                  f'<label><input type="radio" name="pmode" value="show"><span>show</span></label></span>')
        if sw:
            sw = f'<div class="moderow">{sw}</div>'
        return f'<details open><summary><span>{label}</span></summary>{sw}{extra}<div id="f-{name}" class="{"maker-list" if name=="maker" else ""}"></div>{after}</details>'
    aside = (
        '<input id="q" type="search" placeholder="Search name, maker, type, notes…" aria-label="Search">'
        + (facet("tags", "Type <span class=\"mute\" style=\"font-weight:400\">(draft tags)</span>") if typemap else "")
        + facet("files", "Files in repo")
        + facet("mount", "Mounting")
        + facet("smt", "SMT assembly", after='<p class="small mute" style="margin:4px 0 0">What a factory can solder by machine, best first. "Placement-ready" = the position of every SMD part is known. "Parts identified" = the maker\'s documents say which SMD parts there are, but not where they sit. "Needs cleanup" = two SMD parts share a reference, or one has none. Missing part numbers don\'t change this. Through-hole (THT) modules count as "no SMD parts", or as "SMD parts optional" if they can be built without the SMD parts; "not checked" = the program found nothing that settles it.</p>')

        + (facet("terms", "License terms <span class=\"mute\" style=\"font-weight:400\">(draft)</span>") if licmap else facet("license", "License (as recorded)"))
        # the per-family "License" facet is hidden (d, 2026-09-26 14:17); ?lic=<family> in the URL still filters
        + facet("maker", "Maker", '<input id="maker-q" type="search" placeholder="filter makers" aria-label="Filter makers">')
        # panel checkbox lives in Build status (d, 2026-09-26 17:49)
        + facet("proto", "Build status", after=f'<label class="solo" title="Modules that ship panel files: kicad, eagle, easyeda, gerbers, svg, dxf, ai, pdf, Front Panel Designer or 3D"><input type="checkbox" id="panel-only"><span>only modules with panel source files</span><span class="n">{n_pnl}</span></label>')
    )
    body = f"""<div class="layout"><aside>{aside}</aside><main>
<div class="toolbar"><span id="count"></span>
<label>sort <select id="sort"><option value="name">name</option><option value="maker">maker</option><option value="type">type</option><option value="mount">mounting</option><option value="hp">HP (narrowest)</option><option value="date">date (newest)</option><option value="parts">parts (fewest)</option></select></label>
<span><button data-view="table" aria-pressed="true">table</button> <button data-view="grid">grid</button></span>
<button id="clear" class="clear">clear filters</button></div>
<div id="out"></div></main></div>
<script>window.__SMT__={json.dumps(SMT_ORDER)};window.__ROWS__={json.dumps(data, ensure_ascii=False, separators=(",", ":"))};</script>
<script src="site.js?v={_h(JS)}"></script>"""
    return page(SITE_TITLE, body, "", f"{len(rows)} buildable open-source Eurorack modules, filterable by mounting, files, license and maker.", stamp=True)

# ---------------------------------------------------------------- detail

BASIS = [("type_basis", "Type"),
         ("creator_basis", "Creator"), ("license_basis", "License"), ("prototype_basis", "Prototype mark"),
         ("schematic_basis", "Schematic"), ("layout_basis", "Layout files"),
         ("panel_basis", "Panel / HP"), ("photos_basis", "Photos"), ("build_basis", "Build guide")]

def hp_cell(r):
    """Just the value (d, 2026-09-28 08:06): how it was measured or stated is in the Evidence box (panel_basis)."""
    _, t = hp_of(r)
    if t and t != "?":
        return f'<b>{e(t)}</b>'
    if t == "?":
        return nd("not determined")
    return nd("no panel files found")

def build_status(r):
    """the prototype mark with what it rests on, so that a warning of the maker stands where a builder looks (p355, 2026-12-27)"""
    says = {"X": "<span class='chip warn'>prototype</span> — the maker's files show that it is a prototype, untested or unfinished",
            "?": "<span class='chip warn'>prototype?</span> — the maker's files leave open whether this version works, or name a known fault"}.get(r["prototype"])
    if not says: return "no prototype mark"
    why = r["prototype_basis"].rstrip(". ")
    return says + (f":<br>{e(why)}" if why else "")

def panel_links(r):
    """[(file-type tag, link html)] for the panel files: design files first, gerber layers one link per folder, then a
    '+N more' line (tag '')."""
    files, n = panel_files(r)
    out = []
    if files:
        LAYER = re.compile(r"\.(gbr|gtl|gbl|gts|gbs|gto|gbo|gtp|gbp|gko|gm\d*|gml|drl|xln|txt)$", re.I)
        items, folders = [], {}
        for f in files:
            if LAYER.search(f):
                folders.setdefault(os.path.dirname(f), []).append(f)
            else:
                items.append((ftag(f), f'<a href="{e(gh_blob(r, f))}">{e(f)}</a>'))
        for d, fs in folders.items():
            if len(fs) == 1:
                items.append((ftag(fs[0]), f'<a href="{e(gh_blob(r, fs[0]))}">{e(fs[0])}</a>'))
            else:
                u = f"https://github.com/{r['repo']}/tree/{repo_branch(r['repo'])}/{quote(d, safe='/')}" if d else r["link"]
                items.append(("dir", f'<a href="{e(u)}">{e(d or "(repo root)")}/</a> <span class="mute small">{len(fs)} gerber layers</span>'))
        out = items[:8]
        if len(items) > 8 or n > len(files):
            more = (len(items) - 8 if len(items) > 8 else 0) + (n - len(files))
            out.append(("", f'<span class="mute small">+{more} more in the <a href="{e(r["link"])}">source folder</a></span>'))
    return out

def ftag(path):
    """Short file-type tag for the Files & links lists: extension, 'pcb'/'sch' for KiCad, 'dir' for folders."""
    if path.endswith("/") or "/tree/" in path:
        return "dir"
    x = path.rsplit("/", 1)[-1].rsplit(".", 1)
    x = x[1].lower() if len(x) == 2 else ""
    return {"kicad_pcb": "pcb", "kicad_sch": "sch", "kicad_pro": "pro"}.get(x, x[:5])

def panel_cell(r):
    src = panel_sources(r)
    if not src:
        return nd("none found")
    files, n = panel_files(r)
    out = e(" · ".join(src))
    if files:
        # design files first; individual gerber layers collapse into one link per folder
        LAYER = re.compile(r"\.(gbr|gtl|gbl|gts|gbs|gto|gbo|gtp|gbp|gko|gm\d*|gml|drl|xln|txt)$", re.I)
        items, folders = [], {}
        for f in files:
            if LAYER.search(f):
                folders.setdefault(os.path.dirname(f), []).append(f)
            else:
                items.append(f'<a href="{e(gh_blob(r, f))}" class="small">{e(f)}</a>')
        for d, fs in folders.items():
            if len(fs) == 1:
                items.append(f'<a href="{e(gh_blob(r, fs[0]))}" class="small">{e(fs[0])}</a>')
            else:
                u = f"https://github.com/{r['repo']}/tree/{repo_branch(r['repo'])}/{quote(d, safe='/')}" if d else r["link"]
                items.append(f'<a href="{e(u)}" class="small">{e(d or "(repo root)")}/</a> <span class="mute small">{len(fs)} gerber layers</span>')
        out += "<br>" + "<br>".join(items[:8])
        shown = len(files) if len(items) <= 8 else None
        if len(items) > 8 or n > len(files):
            more = (len(items) - 8 if len(items) > 8 else 0) + (n - len(files))
            out += f'<br><span class="mute small">+{more} more in the <a href="{e(r["link"])}">source folder</a></span>'
    return out

def link_box(title, urls, fmt, fold=12):
    if not urls:
        return ""
    items = [f"<li>{fmt(u)}</li>" for u in urls]
    body = f'<ul class="links">{"".join(items[:fold])}</ul>'
    if len(items) > fold:
        body += f'<details><summary class="small">all {len(items)}</summary><ul class="links">{"".join(items[fold:])}</ul></details>'
    return f'<div class="box"><h2>{title} <span class="mute" style="text-transform:none;letter-spacing:0">({len(urls)})</span></h2>{body}</div>'

def build_link(u):
    if "/tree/" in u:
        return f'<a href="{e(u)}">{e(link_name(u))}/</a> <span class="mute small">folder of build-step photos</span>'
    return f'<a href="{e(u)}">{e(link_name(u))}</a>'

def photo_link(u):
    return f'<a href="{e(u)}">{e(link_name(u))}</a>'

# Photo thumbnail (d, 2026-09-26 18:00; one per module, the front view if the name says so - d 18:01): resized
# on request by wsrv.nl (open-source image proxy, Cloudflare-cached) from the raw GitHub file - nothing stored.
# Originals total 1.9 GB (p90 3.9 MB each), so they are never loaded as thumbnails. Other photos stay links.
FRONT_PLUS = {"front": 10, "frontpanel": 10, "faceplate": 8, "panel": 3, "assembled": 3, "finished": 3, "built": 2,
              "module": 1, "render": 1, "rendering": 1, "f": 2, "photo": 1}
FRONT_MINUS = {"back": 10, "rear": 10, "bottom": 8, "side": 8, "pcb": 6, "board": 5, "boards": 5, "inside": 6,
               "internal": 6, "top": 3, "detail": 4, "closeup": 4, "solder": 5, "soldering": 5, "soldered": 5, "bb": 5, "breadboard": 6,
               "proto": 3, "prototype": 3, "tutorial": 4, "handbuch": 4, "seite": 4, "screen": 5, "scope": 6,
               "result": 3, "b": 2, "power": 2, "usb": 2, "din": 2}

def front_photo(urls, name="", basis=""):
    # photos picked by hand (data/photo-includes.tsv, first in the list) are used as given (d, 2026-09-28 01:45)
    if "added by hand: " in basis:
        return urls[0]
    return _front_photo(urls, name)

def _front_photo(urls, name=""):
    """Pick the photo most likely to show the module's front: scored on filename words, ties keep list order.
    An (SMD)/(THT) row prefers photos of its own variant."""
    other = {"smd": "tht", "tht": "smd"}.get(next((v for v in ("smd", "tht") if f"({v})" in name.lower()), ""), "")
    def score(u):
        words = re.findall(r"[a-z]+", link_name(u).lower().rsplit(".", 1)[0])
        return (sum(FRONT_PLUS.get(w, 0) for w in words) - sum(FRONT_MINUS.get(w, 0) for w in words)
                - (6 if other and other in words else 0))
    return urls[max(range(len(urls)), key=lambda i: (score(urls[i]), -i))]

def fallback_thumb(r):
    """No photo: a panel drawing instead (d, 2026-09-28 00:49) - the first .svg among the recorded panel files
    (hand additions such as Lights' drawing live in data/panel-includes.tsv on the working branch, d 00:57).
    Returns a github.com /blob/ URL or ''."""
    # .ai panel files too (d, 2026-09-28 07:38): Illustrator's PDF-compatible .ai renders through wsrv like a PDF - all 61
    # on the site tested in a browser, 07:34; SVG first when a module has both
    fs = panel_files(r)[0]
    svg = [p for p in fs if p.lower().endswith(".svg")] + [p for p in fs if p.lower().endswith(".ai")]
    return gh_blob(r, svg[0]) if svg else ""

# Readable copies of hairline panel drawings (d, 2026-09-28 05:30): site/drawing_copies.py writes them to site/drawings/,
# main() publishes them in docs/drawings/, and only the THUMBNAIL of such a drawing is made from the copy - links and
# the "Files" lists still point at the original in its repo. Copy names carry a content hash, so wsrv never serves a
# stale thumbnail after a copy changes.
SITE_URL = "https://daaaaaaaaaniel.github.io/my-awesome-eurorack/"
DRAWINGS = os.path.join(ROOT, "site", "drawings")
def load_drawing_copies():
    f = os.path.join(DRAWINGS, "index.tsv")
    if not os.path.exists(f):
        return {}
    out = {}
    for l in open(f, encoding="utf-8"):
        x = l.rstrip("\n").split("\t")
        if len(x) >= 3 and not l.startswith("#") and x[0] != "slug" and os.path.exists(os.path.join(DRAWINGS, x[2])):
            out[x[1]] = SITE_URL + "drawings/" + x[2]
    return out
DRAWING_COPY = load_drawing_copies()   # original github.com blob URL -> published copy URL

def front_raw(r):
    """Index image column (d, 2026-09-26 19:42): 'owner/repo/branch/path' of the module's front photo, or ''."""
    urls = (r.get("photos") or "").split()
    if not urls:
        fb = fallback_thumb(r)
        if fb in DRAWING_COPY:
            return DRAWING_COPY[fb]
        return re.sub(r"^https://github\.com/([^/]+)/([^/]+)/blob/", r"\1/\2/", fb) if fb else ""
    return re.sub(r"^https://github\.com/([^/]+)/([^/]+)/blob/", r"\1/\2/", front_photo(urls, r["module_name"], r.get("photos_basis") or ""))

def thumb_src(u, w=400, h=360, dpr=1):
    u = DRAWING_COPY.get(u, u)   # a readable copy of a hairline drawing, when there is one
    # SVG drawings sit on light grey #d6d2c8 (d 2026-09-28 04:55, from website-js): transparent drawings stay readable in both
    # themes - the page background hid black lines in dark mode, white hid white print (Bit Reactor's jack circles).
    # SVG panel drawings are often an A4 Inkscape page with the panel in one corner: trim=10 crops the blank
    # page (wsrv trims before resizing, so the panel then fills the box). SVGs may be enlarged; photos never are.
    raw = re.sub(r"^https://github\.com/([^/]+)/([^/]+)/blob/", r"https://raw.githubusercontent.com/\1/\2/", u)
    return f"https://wsrv.nl/?url={quote(raw, safe='')}{'&trim=10&bg=d6d2c8' if raw.lower().endswith(('.svg', '.ai')) else ''}&w={w}&h={h}&fit=inside{'' if raw.lower().endswith(('.svg', '.ai')) else '&we'}&output=webp&q=78" + (f"&dpr={dpr}" if dpr > 1 else "")

def drawing_box(u):
    n = link_name(u)
    return (f'<div class="box" id="photos"><h2>Panel drawing</h2><a class="thumb" href="{e(u)}" title="{e(n)}"><img loading="lazy" '
            f'decoding="async" alt="{e(n)}" src="{e(thumb_src(u))}" srcset="{e(thumb_src(u))} 1x, {e(thumb_src(u, dpr=2))} 2x" '
            f'onerror="this.parentNode.classList.add(\'broken\');this.replaceWith(document.createTextNode(this.alt))"></a>'
            f'<p class="small mute" style="margin:4px 0 0">{e(n)} · no photo in the repo, so the panel drawing is shown</p></div>')

# ---- Photo gallery (d, 2026-09-28 04:28 on website-js, ported 06:14): the main photo with prev/next arrows, a strip of
# small square thumbnails of every photo below it (the one shown is highlighted) and the file name as a muted
# "3 / 31 · name" caption. Order: the front photo first, then the repo's order. Arrows, strip clicks, <-/-> and touch
# swipes change the photo (PHOTOS_JS); Cmd/Ctrl-clicks on the strip and clicks on the photo open the original. Without
# JavaScript the strip thumbnails are plain links to the originals and the arrows stay hidden. The frame is the image
# itself (d 04:11/04:14: fitted to the image, 360px cap; no flex/fit-content frame, which drew wide images squished).
def strip_src(u, dpr=1):
    """Square strip thumbnail: 64px, cropped to the most interesting part (wsrv a=attention); SVGs on grey like thumb_src."""
    raw = re.sub(r"^https://github\.com/([^/]+)/([^/]+)/blob/", r"https://raw.githubusercontent.com/\1/\2/", u)
    svg = raw.lower().endswith((".svg", ".ai"))
    return (f"https://wsrv.nl/?url={quote(raw, safe='')}{'&trim=10&bg=d6d2c8' if svg else ''}&w=64&h=64&fit=cover&a=attention"
            f"{'' if svg else '&we'}&output=webp&q=70" + (f"&dpr={dpr}" if dpr > 1 else ""))

def photo_cap(i, n, u):
    return ((f'<span class="gcount">{i + 1} / {n}</span> · ' if n > 1 else "")
            + f'<a href="{e(u)}" title="Open the original on GitHub">{e(link_name(u))}</a>')

def photo_box(urls, name="", fold=12, basis=""):
    if not urls:
        return ""
    main = front_photo(urls, name, basis)
    lst = [main] + [u for u in urls if u != main]
    n, nm = len(lst), link_name(main)
    img = (f'<a class="thumb" href="{e(main)}" title="{e(nm)}"><img loading="lazy" decoding="async" alt="{e(nm)}" '
           f'src="{e(thumb_src(main))}" srcset="{e(thumb_src(main))} 1x, {e(thumb_src(main, dpr=2))} 2x" '
           f'onerror="this.parentNode.classList.add(\'broken\');this.replaceWith(document.createTextNode(this.alt))"></a>')
    nav = ('<button type="button" class="gnav prev" aria-label="Previous photo" hidden>‹</button>'
           '<button type="button" class="gnav next" aria-label="Next photo" hidden>›</button>') if n > 1 else ""
    strip = ""
    if n > 1:
        strip = '<div class="strip">' + "".join(
            f'<a href="{e(u)}" data-i="{i}" title="{e(link_name(u))}" aria-label="Photo {i + 1} of {n}: {e(link_name(u))}"'
            + ("" if i else ' class="on" aria-current="true"')
            + f'><img loading="lazy" decoding="async" alt="" src="{e(strip_src(u))}" srcset="{e(strip_src(u))} 1x, {e(strip_src(u, 2))} 2x" onerror="this.remove()"></a>'
            for i, u in enumerate(lst)) + "</div>"
    return (f'<div class="box" id="photos"><h2>Photos <span class="mute" style="text-transform:none;letter-spacing:0">({n})</span></h2>'
            f'<div class="gal">{img}{nav}</div><p class="gcap small mute">{photo_cap(0, n, main)}</p>{strip}'
            f'<p class="gnote mute">thumbnails via wsrv.nl · click the photo for the original</p></div>'
            + (f'<script type="module" src="../../photos.js?v={_h(PHOTOS_JS)}"></script>' if n > 1 else ""))

# The gallery's behaviour. thumb() mirrors thumb_src() and cap() mirrors photo_cap(), so a photo shown after a click is
# the same thumbnail the page would have built for it.
PHOTOS_JS = r"""
const box = document.getElementById("photos"), strip = box && box.querySelector(".strip");
if (strip) {
  const e = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#x27;");
  const linkName = u => u.replace(/\/+$/, "").split("/").pop().replace(/(%[0-9A-Fa-f]{2})+/g, m => { try { return decodeURIComponent(m); } catch { return m; } });
  const thumb = (u, dpr = 1) => {
    const raw = u.replace(/^https:\/\/github\.com\/([^/]+)\/([^/]+)\/blob\//, "https://raw.githubusercontent.com/$1/$2/");
    const svg = /\.(svg|ai)$/i.test(raw);
    const q = encodeURIComponent(raw).replace(/[!'()*]/g, c => "%" + c.charCodeAt(0).toString(16).toUpperCase());
    return `https://wsrv.nl/?url=${q}${svg ? "&trim=10&bg=d6d2c8" : ""}&w=400&h=360&fit=inside${svg ? "" : "&we"}&output=webp&q=78` + (dpr > 1 ? `&dpr=${dpr}` : "");
  };
  const cap = (i, n, u) => `<span class="gcount">${i + 1} / ${n}</span> · <a href="${e(u)}" title="Open the original on GitHub">${e(linkName(u))}</a>`;
  const list = [...strip.children].map(a => a.getAttribute("href")), N = list.length;
  const gal = box.querySelector(".gal"), capEl = box.querySelector(".gcap");
  let cur = 0;
  const show = i => {
    cur = (i + N) % N;
    const u = list[cur], n = linkName(u), old = box.querySelector("a.thumb"), h = old.offsetHeight;
    old.outerHTML = `<a class="thumb" href="${e(u)}" title="${e(n)}"><img loading="lazy" decoding="async" alt="${e(n)}" src="${e(thumb(u))}" srcset="${e(thumb(u))} 1x, ${e(thumb(u, 2))} 2x" onerror="this.parentNode.classList.add('broken');this.replaceWith(document.createTextNode(this.alt))"></a>`;
    const t = box.querySelector("a.thumb"), img = t.querySelector("img");
    t.style.minHeight = h + "px";                                 // hold the height while the next image loads
    if (img) ["load", "error"].forEach(k => img.addEventListener(k, () => { t.style.minHeight = ""; }, { once: true }));
    capEl.innerHTML = cap(cur, N, u);
    [...strip.children].forEach((a, k) => { a.classList.toggle("on", k === cur); if (k === cur) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); });
    const a = strip.children[cur];                                // keep the highlighted thumbnail in view, inside the strip only
    strip.scrollTo({ left: a.offsetLeft - (strip.clientWidth - a.offsetWidth) / 2, behavior: "smooth" });
    for (const k of [cur + 1, cur - 1]) (new Image()).src = thumb(list[(k + N) % N], devicePixelRatio > 1 ? 2 : 1);
  };
  box.querySelectorAll(".gnav").forEach(b => { b.hidden = false; });
  box.querySelector(".gnav.prev").addEventListener("click", () => show(cur - 1));
  box.querySelector(".gnav.next").addEventListener("click", () => show(cur + 1));
  strip.addEventListener("click", ev => {
    const a = ev.target.closest("a[data-i]");
    if (!a || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    ev.preventDefault(); show(+a.dataset.i);
  });
  box.addEventListener("keydown", ev => {
    if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") { ev.preventDefault(); show(cur + (ev.key === "ArrowRight" ? 1 : -1)); }
  });
  let x0 = null, swiped = false;                                  // touch/pen swipe on the main photo
  gal.addEventListener("pointerdown", ev => { x0 = ev.pointerType === "mouse" ? null : ev.clientX; });
  gal.addEventListener("pointerup", ev => {
    if (x0 === null) return;
    const dx = ev.clientX - x0; x0 = null;
    if (Math.abs(dx) > 40) { swiped = true; show(cur + (dx < 0 ? 1 : -1)); }
  });
  gal.addEventListener("click", ev => { if (swiped) { swiped = false; ev.preventDefault(); } }, true);
}
"""


def mini(r):
    return f'<div class="card"><div class="name"><a href="../{r["slug"]}/">{e(r["module_name"])}</a></div><div class="maker">{e(r["creator"])}</div><div class="type small">{nd(r["type"], "type not determined")}</div><div class="chips">{chips(r)}</div></div>'

COUNTED_IN = {"board": "board", "iBOM": "iBOM", "BOM": "BOM", "schematic": "schematic", "layout drawing": "layout drawing"}
def counted_in(c, n=None):
    n = c["files"] if n is None else n
    return f'{n} {COUNTED_IN.get(c["source"], c["source"])}{"s" if n != 1 else ""}'

def board_parts_short(c):
    """Key-facts line (d 10:17): '1 board · 65 footprints (49 SMD, 16 panel parts, 0 other THT)'."""
    unclear = f', {c["unclear"]} more unclear' if c["unclear"] else ""
    return f'{counted_in(c)} · {c["total"]} {c["unit"]} ({c["smd"]} SMD, {c["panel"]} THT panel parts, {c["tht"]} other THT{unclear})'

def board_parts_list(r, c):
    """Parts & assembly box, Board parts (d 10:13): the full count as bullets."""
    first = (f'<b>{c["total"]}</b> {c["unit"]} <span class="mute small">· panel parts included · counted in {e(", ".join(c["names"]))}'
             + (f' · summed over {counted_in(c)}' if c["files"] > 1 and c["source"] == "board" else "") + "</span>")
    items = [first, f'{c["panel"]} THT panel parts (such as jacks, pots, switches, LEDs, headers)',
             f'{c["board"]} other parts<ul><li>SMD {c["smd"]} ({c["smd_ic"]} of them chips; SMD panel parts such as LEDs are in here)</li>'
             f'<li>THT {c["tht"]} ({c["tht_ic"]} of them chips)</li></ul>']
    if c["unclear"]:
        items.append(f'{c["unclear"]} more <span class="mute small">unclear: the files don\'t say if they are SMD or THT, or if the module needs them</span>')
    return '<ul class="bparts">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>"

def build_detail(r, by_maker, typemap, licmap):
    """Module page, layout D (d 2026-09-28 09:21-10:17): a sticky sidebar for the quick look (name, maker, type, photo,
    key facts) and a main column for the detail (files & links with a panel column, parts & assembly, viewer, schematic,
    3D, licence, evidence, record). Mockups: branch layout-mockups."""
    tags = [t for t in tags_of(r, typemap) if t != "not mapped"]
    grants = grants_of(r, licmap) if licmap else []
    title = f"{r['module_name']} — {r['creator']}"
    c = counts_of(r)
    not_counted = nd(not_counted_reason(r))
    ptypes = panel_sources(r)
    web = is_web(r)
    no_lic = "no license stated on the page" if web else "no LICENSE file or README statement found in the files checked"
    facts = [   # order: d 09:56
        ("Mounting", nd(r["components"])),
        ("HP", hp_cell(r)),
        ("Panel files", e(" · ".join(ptypes)) if ptypes else nd("none found")),          # types only; links on the right (d 09:53)
        ("Schematic", schematic_short(r)),
        ("Layout files", nd(r["layout"])),
        ("BOM", bom_cell(r)),
        ("Board parts", board_parts_short(c) if c else not_counted),
        ("Basis for the mounting", nd(source_text(r))),
        ("SMT assembly", smt_cell(r)),
        ("License (as recorded)", nd(r["license"], "blank — " + no_lic)),
        ("Build status", build_status(r)),
        ("Page fetched" if web else "Last commit seen", nd(r["date"])),
    ]
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)

    # ---- sidebar picture: photos, else the panel drawing
    photos = (r.get("photos") or "").split()
    side_draw = "" if photos else fallback_thumb(r)
    pic = photo_box(photos, r["module_name"], basis=r.get("photos_basis") or "") or (drawing_box(side_draw) if side_draw else "")

    # ---- Files & links: everything but the panel | the panel | a panel rendering
    row = lambda lab, tag, h: (f'<li><span class="lab">{lab}</span><span>'
                               + (f'<span class="ft{" dir" if tag == "dir" else ""}">{e(tag)}</span>' if tag else "") + f"{h}</span></li>")
    left = [row("Source", "dir" if "/tree/" in r["link"] else "repo", f'<a href="{e(r["link"])}">{e(short_url(r["link"], 90))}</a>'),
            row("Repository", "git", f'<a href="https://github.com/{e(r["repo"])}">{e(r["repo"])}</a> at <code>{e(r["sha"])}</code>'
                + (f' (folder <code>{e(r["module_dir"])}</code>)' if r["module_dir"] else ""))]
    if web:
        left = [row("Web page", "", f'<a href="{e(r["link"])}">{e(short_url(r["link"], 90))}</a> · fetched {e(r["date"])}')]
    bom = bom_cell(r)
    if "<a " in bom:
        left += [row("BOM" if i == 0 else "", "", x) for i, x in enumerate(bom.split("<br>"))]
    guide = (r.get("build") or "").split()
    left += [row(f'Build guide <span class="n">({len(guide)})</span>' if i == 0 else "", ftag(u), build_link(u)) for i, u in enumerate(guide)]
    pl = panel_links(r)
    right = []
    if ptypes or pl:
        right = [row("HP", "", hp_cell(r)), row("Panel files", "", e(" · ".join(ptypes)) if ptypes else nd("none found"))]
        right += [row("", t, h) for t, h in pl]
    bare = bare_boards(r, "".join(h for _, h in pl))
    if bare: right.append(row("Other boards", "", '<span class="mute">without components, often the front panel</span>'))
    for repo, path, inside in bare[:8]:
        right.append(row("", ftag(path), f'<a href="{e(file_url(repo, path))}">{e(path)}</a>' + (f' <span class="mute small">{e(", ".join(inside))}</span>' if inside else "")))
    if len(bare) > 8: right.append(row("", "", f'<span class="mute small">+{len(bare) - 8} more in the <a href="{e(r["link"])}">source folder</a></span>'))
    render = ""
    if not side_draw:          # d 10:13: no rendering when the sidebar already shows the panel drawing
        drw = [f for f in panel_files(r)[0] if f.lower().endswith((".svg", ".ai"))]
        drw = sorted(drw, key=lambda f: not f.lower().endswith(".svg"))
        if drw:
            u, n = gh_blob(r, drw[0]), link_name(gh_blob(r, drw[0]))
            render = (f'<figure class="prender"><a href="{e(u)}" title="{e(n)}"><img loading="lazy" decoding="async" alt="panel: {e(n)}" '
                      f'src="{e(thumb_src(u, 180, 420))}" srcset="{e(thumb_src(u, 180, 420))} 1x, {e(thumb_src(u, 180, 420, 2))} 2x" '
                      f'onerror="this.closest(\'figure\').remove()"></a><figcaption class="small mute">{e(n)}</figcaption></figure>')
    cls = " r3" if render else "" if right else " r1"
    files_box = (f'<section class="box fbox"><h2>Files &amp; links</h2><div class="fcols{cls}"><ul class="files">{"".join(left)}</ul>'
                 + (f'<ul class="files pcol">{"".join(right)}</ul>' if right else "") + render + "</div></section>")

    # ---- Parts & assembly (d 09:59): board parts + SMT assembly, id="smt" so the key-facts "details" link lands here
    sb = smt_box(r)
    smt_sub = (re.sub(r'^<div class="box" id="smt"><h2>SMT assembly</h2>', "", sb)[:-len("</div>")] if sb
               else "<p>" + re.sub(r' · <a href="#smt">details</a>', "", smt_cell(r)) + "</p>")
    parts_box = (f'<section class="box pbox" id="smt"><h2>Parts &amp; assembly</h2>'
                 f'<div class="sub"><h3>Board parts</h3>{board_parts_list(r, c) if c else "<p>" + not_counted + "</p>"}</div>'
                 f'<div class="sub"><h3>SMT assembly</h3>{smt_sub}</div></section>')

    # ---- schematic below the viewer; without a PDF/image the box still says where the schematic is (d 10:02)
    schem = schem_box(r)
    if not schem and r["schematic"] and r["schematic"] != "n/a":
        sc = schematic_cell(r)      # "" when the viewer above already lists every schematic file (d 21:47)
        schem = f'<div class="box schem" id="schematic"><h2>Schematic</h2><p>{sc}</p></div>' if sc else ""

    ev = f"<dt>Components (mounting)</dt><dd>{e(answer_text(r))}</dd>" + "".join(f"<dt>{lab}</dt><dd>{e(r[k].replace(" | ", chr(10)))}</dd>" for k, lab in BASIS if r[k])
    ev_box = f'<div class="ev"><h2>Evidence — why the cells say what they say</h2><dl>{ev}</dl></div>' if ev else ""
    lic_box, src_word = "", "web page" if web else "repository"
    if grants:
        trs = "".join(f'<tr><td>{e("web page (scope not stated)" if web and g["scope"] == "unstated" else SCOPE_LABEL.get(g["scope"], g["scope"]))}</td><td>{e(family_label(g))}{(" " + e(version_label(g))) if g["version"] else ""}</td><td>{e(TERMS_LABEL.get(g["terms"], g["terms"]))}</td><td class="mute">{e(no_lic if web and not r["license"] else g["note"].replace("qualifier: ", "").replace("scope text: ", ""))}{(" <b>source: " + e(g["source"]) + "</b>") if g.get("source") and g["source"] != "repo" else ""}</td></tr>' for g in grants)
        draft = ' <span class="count">(draft categorisation)</span>' if any(g["status"] != "ok" for g in grants) else ""
        lic_box = f'<div class="box"><h2>License{draft}</h2><table class="grants"><tr><th>covers</th><th>license</th><th>terms</th><th></th></tr>{trs}</table><p class="small mute" style="margin:8px 0 0">Terms describe the license family, not this {src_word}. Check the {src_word} before relying on any of it.</p></div>'
    notes = (f'<div class="box bn"><h2>Build notes</h2>{linked(r["build_notes"])}</div>' if r["build_notes"] else "") \
        + (f'<div class="box"><h2>Notes</h2>{linked(r["notes"])}</div>' if r["notes"] else "")
    more_box = (f'<details class="box evbox"><summary><span>Evidence</span><span class="mute small">why the cells say what they say</span></summary>'
                f'{ev_box}</details>') if ev_box else ""
    more = ""
    for m in makers_of(r):
        others = [o for o in by_maker[m] if o["id"] != r["id"]]
        if not others:
            continue
        more += f'<h2 class="small mute">More by {e(m)} ({len(others)})</h2><div class="more">{"".join(mini(o) for o in others[:12])}</div>'
        if len(others) > 12:
            more += f'<p class="small"><a href="{e(maker_href(m, "../../"))}">all {len(others)+1} by {e(m)}</a></p>'
    typ = nd(r["type"]) + (f' <span class="mute small">· tags (draft): {e(", ".join(tags))}</span>' if tags else "")
    body = f"""<div class="detail dpage" data-module="{e(r["id"])}"><aside class="dside"><p class="small"><a href="../../">← all modules</a></p>
<h1>{e(r["module_name"])}</h1><div class="maker">{" + ".join(f'<a href="{e(maker_href(m, "../../"))}">{e(m)}</a>' for m in makers_of(r))}</div>
<p class="type">{typ}</p>
{f'<div class="dpkg">{pic}</div>' if pic else ""}
<details class="facts" open><summary>Key facts</summary><dl class="facts">{dl}</dl></details>
</aside><div class="dmain">
{notes}{files_box}{stl_box(r)}{parts_box}{bom_box(r)}
{kicanvas_box(r)}{schem}
{lic_box}{more_box}
<div class="box record"><h2>Record</h2><p>row <code>{e(r["id"])}</code> · <a href="{REPO_URL}/blob/website/data/modules.tsv">data/modules.tsv</a> · <a href="{REPO_URL}/blob/website/data/components/current/answers.tsv">answers.tsv</a> (components)</p>
<p class="mute small">Blank cells are blank on purpose: the {'page' if web else 'repo'} didn't state it, so we don't either.</p></div>
<div class="notice">This is a third-party design. Check the {src_word} (and its license) before ordering parts or selling boards.</div>
{f'<div class="related">{more}</div>' if more else ""}</div></div>"""
    desc = f"{r['module_name']} by {r['creator']}" + (f" — {r['type']}" if r["type"] else "") + (f", {r['components']}" if r["components"] else "")
    return page(title, body, "../../", desc, head=MODULE_HEAD + (STL_HEAD if stl_files(r) else ""))


# ---------------------------------------------------------------- about

def build_about(rows):
    n_repo = len({r["repo"] for r in rows if not is_web(r)}); n_web = len({r["repo"] for r in rows if is_web(r)})
    n_mk = len({m for r in rows for m in makers_of(r)})
    cnt = [counts_of(r) for r in rows]
    n_cnt_board = sum(1 for c in cnt if c and c["unit"] == "footprints"); n_cnt_other = sum(1 for c in cnt if c and c["unit"] != "footprints")
    n_cnt_weak = sum(1 for r, c in zip(rows, cnt) if not c and not_counted_reason(r).startswith("counted, but"))
    body = f"""<div class="detail" style="max-width:760px"><h1>About</h1>
<p>{len(rows)} buildable open-source Eurorack modules from {n_repo} GitHub repositories{f" and {n_web} websites" if n_web > 1 else " and 1 website" if n_web else ""} by {n_mk} makers.
The table behind this site is <a href="{REPO_URL}/blob/website/data/modules.tsv">data/modules.tsv</a> in
<a href="{REPO_URL}">daaaaaaaaaniel/my-awesome-eurorack</a>; the site is regenerated from it and from the <a href="{REPO_URL}/tree/website/data/components/current">results of the component program</a>, and adds nothing.</p>
<h2>What the fields mean</h2>
<dl class="spec">
<dt>Type</dt><dd>The raw type string from the repo, plus <b>tags</b> from <a href="{REPO_URL}/blob/website/data/type-categories.tsv">data/type-categories.tsv</a> (multi-function modules get several). Tags marked <i>draft</i> are keyword-rule proposals awaiting review.</dd>
<dt>Maker</dt><dd>As recorded in the repo. A clone or port is credited "Original + Porter" (e.g. "Mutable Instruments + Sluisbrinkie"); the Maker filter lists each name separately, so the module appears under both. Spelling variants of one maker are folded together by <a href="{REPO_URL}/blob/website/data/maker-aliases.tsv">data/maker-aliases.tsv</a>; the credit line keeps the repo's spelling.</dd>
<dt>Mounting</dt><dd><b>SMD</b>, <b>THT</b> or <b>both</b>, worked out by a program from the maker's boards, BOMs, schematics, gerbers and layout drawings, or looked up by hand where the program can't tell. Blank means the documents don't settle it — it is <i>not</i> a guess. "Basis for the mounting" says which kinds of documents the answer rests on, and Evidence names them.</dd>
<dt>Board parts</dt><dd>Part counts: footprints from the board files or an interactive BOM ({n_cnt_board} modules), or parts from a BOM, a schematic or a layout drawing ({n_cnt_other} modules). For another {n_cnt_weak} modules, the count is incomplete; it is not shown, and the module page says so rather than claiming there is nothing to count. The number <b>includes panel parts</b> (jacks, pots, switches, LEDs, headers; not mounting holes). It never feeds the THT / SMD / both call, which ignores through-hole panel hardware. A <b>*</b> after the number means that the module has several boards and the number is their sum (the module page says how many). Pin counts are not recorded.</dd>
<dt>Generated BOM</dt><dd>Where the maker has published no usable BOM, this site offers one made from the maker's own board and schematic. It is always marked as generated, never shown as the designer's.</dd>
<dt>HP</dt><dd>Panel width. <b>Measured</b> from the panel outline when it is 3U (127.5–129.5 mm) or 1U high and the width is a whole number of HP (5.08 mm each, minus up to 1 mm); otherwise <b>stated</b> in a panel file name or the README. <b>?</b> = panel files exist but no width could be settled (no measurable outline, or measured and stated disagree). The module page says which.</dd>
<dt>Panel files</dt><dd>The panel's source files: KiCad, Eagle, EasyEDA, gerbers, SVG, DXF, Illustrator, PDF, Front Panel Designer or 3D (STL/STEP/…). Photos of a panel don't count. "Only modules with panel source files" keeps the modules that have any.</dd>
<dt>Photos, Build guide</dt><dd>Links to photos and renders in the module's folder, and to build/assembly documents or a folder of build-step photos. Schematics, diagrams and screenshots are left out.</dd>
<dt>Files in repo</dt><dd>Which design files exist: a schematic (linked when it's a PDF or a picture), KiCad / Eagle / other layout sources, gerbers, a BOM.</dd>
<dt>License</dt><dd>The raw statement is kept as recorded. On top of it, <a href="{REPO_URL}/blob/website/data/license-map.tsv">data/license-map.tsv</a> splits each statement into <b>grants</b> — a module can carry one license for hardware and another for firmware — each with a version-free family (filterable by <code>?lic=</code> in the URL) and a <b>terms</b> class that describes the license family, never the module (the <b>License terms</b> filter). Versions are shown only when the repo states one. A blank cell means <b>no license found</b> in the files checked, which is not the same as the repo saying there is none. Rules in <a href="{REPO_URL}/blob/website/data/licenses.md">data/licenses.md</a>.</dd>
<dt>Build status</dt><dd><b>prototype</b> when the maker's files show that the module is a prototype, untested or unfinished; <b>prototype?</b> when they leave open whether this version works, or name a known fault. The module page shows what the mark rests on. Never inferred from a version number.</dd>
<dt>Build notes</dt><dd>What you should know before you build or buy the module: known faults, traps, and parts that you need from elsewhere. Most modules have none. It doesn't mean that a module has no faults.</dd>
<dt>Notes</dt><dd>The relatives of a module: what it is based on, its other versions, the system it belongs to, expanders, and firmware in another repository.</dd>
<dt>Evidence</dt><dd>Each module page quotes the file path or README line that a value rests on, or says why a cell is blank. For schematic and layout, it names the files. Where no document shows something, but the editor of this table knows it, the page says so.</dd>
</dl>
<h2>Rules the data follows</h2>
<ul><li>Never invent a value. A blank cell is correct; a plausible guess would be acted on when ordering parts.</li>
<li>Every non-blank cell traces to a file path in the repository tree or a quoted line of text.</li>
<li>One row per buildable module variant, not per repository.</li></ul>
<p class="small mute">Modelled loosely on <a href="https://signalfunctionset.com/builds/">signalfunctionset.com/builds</a>, whose catalogue is curated by hand; this one is extracted from the repos and shows its working.</p></div>"""
    return page("About — " + SITE_TITLE, body, "", "How the module table is built and what its fields mean.", stamp=True)

# ---------------------------------------------------------------- main

def main():
    rows = load()
    bad = smt_problems(rows)
    if bad: sys.exit("site/build.py: STOPPED, nothing was built. SMT_TEXTS and SMT_NOT have no sentence for these cases:\n  " + "\n  ".join(bad[:10]))
    typemap = load_typemap()
    licmap = load_licmap()
    bad = [s for r in rows for s in public_text.check_module(r)] + [s for L in licmap.values() for g in L for s in public_text.sentence(f"license-map.tsv, {g['license']}", "note", g["note"])]
    if bad: sys.exit("site/build.py: STOPPED, nothing was built. Visitors would read our internal wording:\n  " + "\n  ".join(bad[:10]))
    dev = developer.dump(developer.entries(rows, ANSWERS, lambda r: answer_text(r, own=True)))
    by_maker = defaultdict(list)
    for r in rows:
        for m in makers_of(r):
            by_maker[m].append(r)
    for k in by_maker:
        by_maker[k].sort(key=lambda r: r["module_name"].lower())

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "m"))
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    if DRAWING_COPY:
        os.makedirs(os.path.join(OUT, "drawings"))
        for u in DRAWING_COPY.values():
            shutil.copyfile(os.path.join(DRAWINGS, u.rsplit("/", 1)[1]), os.path.join(OUT, "drawings", u.rsplit("/", 1)[1]))
    with open(os.path.join(OUT, "site.css"), "w", encoding="utf-8") as f: f.write(CSS.strip() + "\n" + developer.CSS + "\n")
    with open(os.path.join(OUT, "module.css"), "w", encoding="utf-8") as f: f.write(MODULE_CSS.strip() + "\n")
    with open(os.path.join(OUT, "site.js"), "w", encoding="utf-8") as f: f.write(JS.strip() + "\n")
    with open(os.path.join(OUT, "developer.js"), "w", encoding="utf-8") as f: f.write(developer.JS.strip() + "\n")
    with open(os.path.join(OUT, "developer.json"), "w", encoding="utf-8") as f: f.write(dev)
    with open(os.path.join(OUT, "developer.html"), "w", encoding="utf-8") as f:
        f.write(page("Everything to look at — " + SITE_TITLE, developer.list_body(rows), "", "For developers.", stamp=True, head='<meta name="robots" content="noindex">'))
    with open(os.path.join(OUT, "schem.js"), "w", encoding="utf-8") as f: f.write(SCHEM_JS.strip() + "\n")
    with open(os.path.join(OUT, "stl.js"), "w", encoding="utf-8") as f: f.write(STL_JS.strip() + "\n")
    with open(os.path.join(OUT, "photos.js"), "w", encoding="utf-8") as f: f.write(PHOTOS_JS.strip() + "\n")
    with open(os.path.join(OUT, "kc-embed.js"), "w", encoding="utf-8") as f: f.write(KC_JS.strip() + "\n")
    shutil.copyfile(os.path.join(ROOT, "site", "kicanvas", "kicanvas.js"), os.path.join(OUT, "kicanvas.js"))
    with open(os.path.join(OUT, "bom.js"), "w", encoding="utf-8") as f: f.write(BOM_JS.strip() + "\n")
    with open(os.path.join(OUT, "bom-sheet.js"), "w", encoding="utf-8") as f: f.write(BOM_WORKER_JS.strip() + "\n")
    for r in rows:
        for d in generated_boms(r):
            os.makedirs(os.path.dirname(os.path.join(OUT, d["path"])), exist_ok=True)
            with open(os.path.join(OUT, d["path"]), "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, delimiter="\t", lineterminator="\n"); cols = [k for k in GEN_COLS if any(q[k] for q in d["rows"])]   # without the columns that are empty in this BOM
                w.writerow(cols); w.writerows([q[k] for k in cols] for q in d["rows"])
    os.makedirs(os.path.join(OUT, "sheetjs"))
    for n in ("xlsx.full.min.js", "LICENSE"):
        shutil.copyfile(os.path.join(ROOT, "site", "sheetjs", n), os.path.join(OUT, "sheetjs", n))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f: f.write(build_index(rows, typemap, licmap))
    with open(os.path.join(OUT, "about.html"), "w", encoding="utf-8") as f: f.write(build_about(rows))
    for r in rows:
        d = os.path.join(OUT, "m", r["slug"]); os.makedirs(d)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f: f.write(build_detail(r, by_maker, typemap, licmap))
    # KiCanvas test index (branch kicanvas-test): which pages carry the viewer, and what it leaves out
    kc = [(r, *kicad_files(r)) for r in rows]
    shown = [x for x in kc if x[1] or x[2]]
    li = "".join(f'<tr><td><a href="m/{r["slug"]}/index.html#kicanvas">{e(r["module_name"])}</a></td><td>{e(r["creator"])}</td><td>{len(sc)}</td><td>{len(ok)}</td><td>{len(old)}</td></tr>' for r, sc, ok, old in shown)
    body = (f'<div class="detail" style="max-width:900px"><h1>KiCanvas viewer coverage</h1><p>{sum(1 for x in kc if x[1] or x[2] or x[3])} rows have KiCad files in scope; '
            f'{len(shown)} module pages get the viewer ({sum(1 for x in shown if x[2])} with a board, {sum(1 for x in shown if x[1])} with schematics). '
            f'{sum(1 for x in kc if x[3] and not (x[1] or x[2]))} have only KiCad 5 or older files and get no viewer. '
            f'Board columns: drawable (KiCad 6+) / left out (KiCad 5 or older).</p>'
            f'<table class="t"><thead><tr><th>Module</th><th>Maker</th><th>Sheets</th><th>Boards</th><th>Left out</th></tr></thead><tbody>{li}</tbody></table></div>')
    with open(os.path.join(OUT, "kicanvas-coverage.html"), "w", encoding="utf-8") as f: f.write(page("KiCanvas viewer coverage — " + SITE_TITLE, body, "", "Which module pages carry the KiCanvas viewer."))
    n = sum(kicad_version(d["repo"], d["path"]) is None for r in rows for d in kicad_files(r)[2])
    L = bom_mistakes(rows)
    if L: print(f"MISTAKE in data/modules.tsv: {len(L)} modules have bom = y, but no BOM of the maker is known: {', '.join(L)}. Link it in data/bom-links.tsv, or set bom to -")
    if n: print(f"note: the viewer leaves out {n} boards whose KiCad version isn't known yet: python3 data/kicad_versions.py")
    print(f"wrote {len(rows)} module pages + index/about to {os.path.relpath(OUT, ROOT)}/")

if __name__ == "__main__":
    main()
