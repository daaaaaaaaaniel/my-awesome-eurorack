#!/usr/bin/env python3
"""Panel and photo columns (d, 2026-09-26 16:52).

  python3 data/panel_photos.py < rows.tsv > out.tsv
  rows.tsv: id<TAB>repo<TAB>module_dir   (module_dir "." = the repo's root module)
  out.tsv:  id, panel, panel_basis, photos, photos_basis, build, build_basis
  --save-files  also save all panel files of these modules in data/panel-files.tsv, where the website and the backup read them
                (panel_files.py). panel_basis only names the first eight. Without it, for example in a comparison, nothing is saved

panel   "12HP · kicad + gerbers" | "1U 12HP · kicad" | "HP ? · svg" | "" (no panel files)
        Panel files are files whose path (inside the module's scope) says panel / faceplate /
        front plate / front panel, by type: kicad, eagle, easyeda, gerbers, svg, dxf, ai, pdf,
        fpd (Front Panel Designer), 3D (stl/step/scad/f3d/FreeCAD). Images are not panel sources.
        HP is MEASURED from a panel outline (KiCad Edge.Cuts, gerber outline layer, Eagle
        dimension layer, DXF, SVG or PDF page or the outline drawn on it) and accepted only when the outline is
        3U (127.5-129.5 mm high) or 1U (38.5-44 mm high) and the width is HP x 5.08 mm minus
        0-1 mm (Doepfer: 12HP = 60.6 mm). Otherwise HP is STATED: "12HP" in a panel file or
        folder name, or exactly one HP value in the module's own README. Measured wins over
        stated; a disagreement is written into panel_basis.
        Without panel files the width stands alone ("30HP"), if a text states it (d, 2026-12-28: 'yes to recording HP for
        modules with no panel files'): the module's name, its folder, or the README (stated_width below). A width that
        only another text states, such as a build guide, is entered in data/panel-sizes.tsv.
        If you run it for a module that is already in modules.tsv, keep sentences that somebody wrote in panel_basis or
        build_basis ('It is a tool for the workbench and has no eurorack panel.'): this script doesn't know them.
photos  space-separated /blob/ links to raster images in the module's scope that are photos or
        renders: not schematics, diagrams, footprints, icons, screenshots, plots, BOMs, gerber
        or layout images, build/placement maps, factory test references, images in firmware /
        software / releases folders, and not panel drawings (png/gif/svg named panel/faceplate).
        Measured and stated HP that disagree give "HP ?" with both in panel_basis.
build   build-guide links (d, 2026-09-26 17:11; also those elsewhere in the repo whose path names the module, d 2026-12-22): documents (pdf, md, html, txt, docx, odt) whose file
        name says build / assembly / construction / instructions / how-to / soldering / kit guide, or
        that sit in a folder named so; plus, for a series of build-step photos (images in a build /
        assembly / kit / steps folder, or 4+ numbered images beside a build document), ONE /tree/ link
        per folder - those images leave the photo column. READMEs, BOMs, iBOMs, schematics, user
        manuals and anything under firmware / software / source folders are not build guides;
        "assembled" folders are finished-module photos and stay in photo.
Module scope comes from data/modulefiles.sh. When the module folder is a generic subfolder
(pcb, hardware, kicad, eagle, electronics, board, ...) its parent folder is searched too,
because panels and photos usually sit beside it.
"""
import concurrent.futures as cf, csv, io, math, os, re, sys, urllib.parse, zipfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); import component_results, find_boms, panel_files, repofile, scope as SCOPE
CHECK = "--no-content-check" not in sys.argv
if CHECK:
    try: import photo_check as PC
    except ImportError as e:   # a missing tool stops the run (d 2026-12-21); until 2026-12-22 the check was skipped without a word
        sys.exit(f"panel_photos.py: {e.name} is not installed, so photos cannot be checked. Nothing written. Use docker/run.sh, or --no-content-check on purpose")
FILES = {}    # row -> all its panel files, for data/panel-files.tsv
OLD_FILES = panel_files.read() if os.path.exists(panel_files.LIST) else {}
CHECKS = []   # (row, file, keep|drop, measurements) -> data/photo-checks.tsv
EXCL = set()
if os.path.exists(os.path.join(HERE, "photo-excludes.tsv")):
    for _l in open(os.path.join(HERE, "photo-excludes.tsv"), encoding="utf-8").read().splitlines()[1:]:
        if _l.strip(): _f = _l.split("\t"); EXCL.add((_f[0], _f[1]))
# d's hand additions (data/panel-includes.tsv: repo, file, basis) - panel files the name rule cannot see, e.g. a
# faceplate drawing not named panel/faceplate (Free Modular Lights: docs/images/lights.svg, d 2026-09-28 00:57)
# d's hand exclusions of panel files (data/panel-excludes.tsv: repo, file, basis) - e.g. a schematic SVG that
# happens to measure as a panel outline (Powerline USB-C, d 2026-09-28 01:47)
PEXCL = set()
if os.path.exists(os.path.join(HERE, "panel-excludes.tsv")):
    for _l in open(os.path.join(HERE, "panel-excludes.tsv"), encoding="utf-8").read().splitlines()[1:]:
        if _l.strip() and not _l.startswith("#"): _f = _l.split("\t"); PEXCL.add((_f[0], _f[1]))
INCL = set(); INCLID = {}
if os.path.exists(os.path.join(HERE, "panel-includes.tsv")):
    for _l in open(os.path.join(HERE, "panel-includes.tsv"), encoding="utf-8").read().splitlines()[1:]:
        if _l.strip() and not _l.startswith("#"):
            _f = _l.split("\t"); INCL.add((_f[0], _f[1]))
            # optional 4th column = row id: that row gets the file even OUTSIDE its folder (Two Tone: row scope
            # rev1_PCB/, its panel revision in rev2_panel_PCB/; d 2026-09-28 07:00). Without an id, in-scope only.
            if len(_f) > 3 and _f[3].strip(): INCLID.setdefault(_f[3].strip(), []).append(_f[1])
# Panel folders that skips.tsv sets aside as part of a row (d, 2026-09-28 09:49): data/skip-panels.tsv, written by
# data/skip_panels.py (repo, skip_dir, id[,id], how, reason). Their panel-named files count for that row.
SKIPP = {}
if os.path.exists(os.path.join(HERE, "skip-panels.tsv")):
    for _r in csv.DictReader(open(os.path.join(HERE, "skip-panels.tsv"), newline="", encoding="utf-8"), delimiter="\t"):
        for _i in _r["id"].split(","):
            if _i.strip(): SKIPP.setdefault(_i.strip(), []).append((_r["repo"], _r["skip_dir"].strip("/")))
# photos added by hand by Claude sessions, often at d's request (data/photo-includes.tsv: id, path, basis), keyed by row id because the file may lie
# outside the row's scope (Digital S&H: module_dir .../PDFS, photo in the sibling IMAGES/ folder; d 2026-09-28 01:42)
PINC = {}
if os.path.exists(os.path.join(HERE, "photo-includes.tsv")):
    for _l in open(os.path.join(HERE, "photo-includes.tsv"), encoding="utf-8").read().splitlines()[1:]:
        if _l.strip() and not _l.startswith("#"): _f = _l.split("\t"); PINC.setdefault(_f[0], []).append(_f[1])
INV = {r["repo"]: r for r in csv.DictReader(open(os.path.join(HERE, "inventory.tsv")), delimiter="\t")}
PANELW = re.compile(r"panel|face[_ -]?plate|front[_ -]?plate|frontplate", re.I)
GENERIC = re.compile(r"^(pcbs?|hardware|kicad|eagle|electronics?|boards?|main|main[_ -]?board|schematics?|kicad[_ -]?project|kicad[_ -]?files|pcb[_ -]?files|cad|design|production|fab|gerbers?)$", re.I)
IMG = re.compile(r"\.(jpe?g|png|gif|webp)$", re.I)
FINISHED = re.compile(r"(^|[^a-z])(finish(ed)?|complete[ds]?|done|final|assembled)([^a-z]|$)", re.I)   # d 2026-09-28 09:49
NOT_PHOTO = re.compile(r"sch|circuit|diagram|block|wiring|layout|footprint|symbol|icon|logo|favicon|badge|screen|scope|graph|plot|chart|bom|gerber|drill|silk|mask|copper|dimension|drawing|pin_?out|datasheet|manual|legend|label|template|thumb|/libs?/|librar|\.pretty/|/fonts?/|/assets/|\.github/|node_modules|/datasheets?/|waveform|trace|oscillo|spectrum|response|bode|sim(ulation)?[^a-z]|ltspice|falstad|kicad_mod|/factory/|/tests?/|calibrat|build_?map|placement|/(firmware|software|releases?|src|code|web|app|drivers?|art)/|/doc/res/|controls?\.|concept|calc|art[-_ ]?card|artcard|tinyalloc|zadig|device[-_ ]?manager", re.I)
BUILD_NAME = re.compile(r"build|assembl|construct|instruction|how[-_ ]?to|solder|kit[-_ ]?guide|build[-_ ]?guide|step[-_ ]?by[-_ ]?step", re.I)
BUILD_DIR = re.compile(r"(^|/)(build(?!s?/)[^/]*|build|assembly[^/]*|assembling[^/]*|construct[^/]*|instructions?|kit|steps?|build[-_ ]?guide[^/]*)/", re.I)   # not "assembled" (finished-module photos)
DOC = re.compile(r"\.(pdf|md|markdown|html?|txt|docx?|odt|rst)$", re.I)
NOT_BUILD_NAME = re.compile(r"user[ _-]?(manual|guide)|readme|bom|bill[ _-]?of|sch(ematic|em)?[^a-z]|schematic|datasheet|license|cmake|cache|order|[^a-z]dev[^a-z]|setup|install", re.I)   # file name only
NOT_BUILD = re.compile(r"ibom|/(firmware|software|src|code|lib|libraries|\.github|uf2[^/]*|docker[^/]*|node_modules|test[s]?)/|uf2|docker|programming|toolchain|compile|makefile|changelog|license", re.I)
PANEL_DRAW = re.compile(r"panel|face[_ -]?plate|front[_ -]?plate", re.I)
# row id -> module name, for HP stated in the name (read once; empty when modules.tsv is not beside this script)
try:
    MODS = list(csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modules.tsv"), newline="", encoding="utf-8"), delimiter="\t"))
    NAMES = {r["id"]: r["module_name"] for r in MODS}; LAYOUT = {r["id"]: r["layout"] for r in MODS}; OLD_PHOTOS = {r["id"]: set((r["photos"] or "").split()) for r in MODS}
except OSError:
    MODS = []; NAMES = {}; LAYOUT = {}; OLD_PHOTOS = {}
# A folder in skips.tsv whose reason only says whose panel it is: 'panel PCB for ERD/POPULUS (p1082)', or 'Multibus panel PCB', where the name is
# exactly that of one module (2026-12-28, five panels were overlooked). It stands here and not in skip_panels.py, because the component program
# reads skip-panels.tsv too, and front panels don't matter to it.
def panel_of(why, mods):
    """the id of the module that this reason calls the owner of the panel, or None"""
    plain = lambda s: re.sub(r"[^a-z0-9]", "", s.lower()); ids = set(re.findall(r"\bp\d+\b", why)) & {r["id"] for r in mods}
    if re.search(r"supersed|\bolder\b|\bold\b|backup|previous|obsolete|earlier|exclud|not a eurorack", why, re.I): return None
    if re.match(r"(front )?panel\b", why, re.I) and len(ids) == 1: return ids.pop()
    m = re.fullmatch(r"(.+?) (?:front )?panel(?: PCB)?", why, re.I); c = [r["id"] for r in mods if m and plain(r["module_name"]) == plain(m.group(1))]
    return c[0] if len(c) == 1 else None
if MODS and os.path.exists(os.path.join(HERE, "skips.tsv")):
    _of = {}
    for _r in MODS: _of.setdefault(_r["repo"], []).append(_r)
    for _s in csv.DictReader(open(os.path.join(HERE, "skips.tsv"), newline="", encoding="utf-8"), delimiter="\t"):
        _i = panel_of(_s["reason"], _of.get(_s["repo"], []))
        if _i and (_s["repo"], _s["module_dir"].strip("/")) not in SKIPP.get(_i, []): SKIPP.setdefault(_i, []).append((_s["repo"], _s["module_dir"].strip("/")))
ZERO_HP = re.compile(r"(?<![0-9a-z.])0\s?[-_]?hp(?![a-z])", re.I)   # "0HP", not "10HP" / "20HP"
HP_NAME = re.compile(r"(?<![0-9a-z])(\d{1,2})\s?[-_]?hp(?![a-z])", re.I)
HP_TEXT = re.compile(r"(?<![0-9.])(\d{1,2})\s?(?:-\s?)?hp\b", re.I)

def kind(p):
    b = p.lower()
    if b.endswith(".kicad_pcb"): return "kicad"
    if b.endswith(".brd"): return "eagle"
    if b.endswith(".json") and "easyeda" in b or re.search(r"(pcb|panel)(?![^/]*(?<![a-z])(?:drc|erc)(?![a-z]))[^/]*\.json$", b): return "easyeda"   # not KiCad DRC / ERC reports
    if re.search(r"\.(gbr|ger|gtl|gbl|gko|gm\d*|gml|gto|gbo|gts|gbs|gtp|gbp|drl|xln|cmp|sol|pho|art)$", b): return "gerbers"
    if b.endswith(".zip") and "-backups/" not in b: return "gerbers"
    if b.endswith(".svg"): return "svg"
    if b.endswith(".dxf"): return "dxf"
    if re.search(r"\.(ai|eps)$", b): return "ai"
    if b.endswith(".pdf"): return "pdf"
    if b.endswith(".fpd"): return "fpd"
    if re.search(r"\.(stl|step|stp|scad|f3d|fcstd|3mf)$", b): return "3D"
    return None
ORDER = ["kicad", "eagle", "easyeda", "gerbers", "svg", "dxf", "ai", "pdf", "fpd", "3D"]

def fetch(repo, path, limit=None):
    if "--no-download" in sys.argv:            # for comparisons and tests: only files already in the backup or the store
        try: d = repofile.here(repo, INV[repo]["head_sha"].strip(), path)
        except repofile.Skipped as x: repofile.say(x); return None
        if d is None: print(f"not on disk: {repo} {path}", file=sys.stderr)
        return d
    return repofile.get_or_none(repo, INV[repo]["head_sha"].strip(), path)

# ---------- outline measurement: every function returns a list of (w, h) in mm ----------
def bbox(pts):
    if len(pts) < 2: return []
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return [(max(xs) - min(xs), max(ys) - min(ys))]

def kicad_outline(t):
    pts = []
    # one graphic item at a time: split at each "(gr_" so a match never runs into the next item
    for chunk in re.split(r"(?=\(gr_)", t)[1:]:
        m = re.match(r"\(gr_(line|rect|arc|poly|circle|curve)\b", chunk)
        if not m: continue
        body = chunk[:4000]
        lay = re.search(r"\(layer\s+\"?([^\s\")]+)", body)
        if not lay or lay.group(1) != "Edge.Cuts": continue
        p = [(float(x), float(y)) for x, y in re.findall(r"\((?:start|end|mid|center|xy)\s+(-?[\d.]+)\s+(-?[\d.]+)\)", body)]
        if m.group(1) == "line" and len(set(p)) == 1: continue            # a line of no length: 555 of them lie far off the panel of p215
        pts += p
    return bbox(pts)

OLD_KICAD = b"PCBNEW-BOARD"       # KiCad before 2012 also wrote .brd files (ERD/SIR p899): text, not Eagle's XML
def old_kicad_outline(t):
    k = 1 if re.search(r"^Units mm", t, re.M) else 25.4 / 10000; pts = []
    for b in re.findall(r"\$DRAWSEGMENT(.*?)\$EndDRAWSEGMENT", t, re.S):
        m = re.search(r"^Po \d+ (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+)", b, re.M)
        if m and re.search(r"^De 28 ", b, re.M): v = [float(x) * k for x in m.groups()]; pts += [(v[0], v[1]), (v[2], v[3])]     # layer 28 = edges
    return bbox(pts)

def gerber_outline(t):
    fs = re.search(r"%FS([LTD]?)([AI])X(\d)(\d)Y(\d)(\d)\*%", t)
    zs, xi, xd = (fs.group(1), int(fs.group(3)), int(fs.group(4))) if fs else ("L", 2, 4)
    sc = 25.4 if "%MOIN*%" in t else 1.0
    def v(s):
        neg = s.startswith("-"); s = s.lstrip("+-")
        if zs == "T": s = s.ljust(xi + xd, "0")
        return (-1 if neg else 1) * int(s) / 10 ** xd * sc
    pts = []; x = y = None
    for st in t.replace("\n", "").replace("\r", "").split("*"):
        m = re.match(r"^(?:G0?[123])?(?:X([+-]?\d+))?(?:Y([+-]?\d+))?(?:I[+-]?\d+)?(?:J[+-]?\d+)?D0?[12]$", st)
        if not m: continue
        if m.group(1): x = v(m.group(1))
        if m.group(2): y = v(m.group(2))
        if x is not None and y is not None: pts.append((x, y))
    return bbox(pts)

def eagle_outline(t):
    pts = []
    for m in re.finditer(r"<wire\b[^>]*>", t):
        w = m.group(0)
        if re.search(r'layer="20"', w):
            a = dict(re.findall(r'(\w+)="([-\d.]+)"', w))
            if all(k in a for k in ("x1", "y1", "x2", "y2")):
                pts += [(float(a["x1"]), float(a["y1"])), (float(a["x2"]), float(a["y2"]))]
    return bbox(pts)

def dxf_outline(t):
    L = [l.strip() for l in t.splitlines()]
    def hdr(name):
        try:
            i = L.index(name); vals = {}
            for j in range(i + 1, i + 12, 2):
                if L[j] in ("10", "20"): vals[L[j]] = float(L[j + 1])
            return vals
        except (ValueError, IndexError): return None
    lo, hi = hdr("$EXTMIN"), hdr("$EXTMAX")
    out = []
    if lo and hi and "10" in lo and "10" in hi:
        w, h = hi["10"] - lo["10"], hi["20"] - lo["20"]
        if 0 < w < 1e6 and 0 < h < 1e6: out += [(w, h), (w * 25.4, h * 25.4)]
    if not out:   # header extents missing or uninitialised (+-1e20): scan entity vertices
        E = L[L.index("ENTITIES"):] if "ENTITIES" in L else L
        num = lambda v: re.match(r"^-?\d+(\.\d+)?([eE][-+]?\d+)?$", v) and abs(float(v)) < 1e6
        xs = [float(E[i + 1]) for i in range(len(E) - 1) if E[i] == "10" and num(E[i + 1])]
        ys = [float(E[i + 1]) for i in range(len(E) - 1) if E[i] == "20" and num(E[i + 1])]
        if xs and ys:
            w, h = max(xs) - min(xs), max(ys) - min(ys); out += [(w, h), (w * 25.4, h * 25.4)]
    return out + dxf_parts(L)

def dxf_parts(L):
    """the size of what each kind of line draws on each layer, in mm. Notes and dimensions around a panel make the whole drawing larger
    than the panel (Pure VCF, util LFO, 2026-12-28). It comes after the size of the whole drawing, so it only counts if that isn't a panel's"""
    kind = layer = ""; at = {}
    for i in range(L.index("ENTITIES") + 1 if "ENTITIES" in L else len(L), len(L) - 1, 2):
        c, v = L[i], L[i + 1]
        if c == "0": kind, layer = v, ""
        elif c == "8": layer = v
        elif c in ("10", "11", "20", "21") and kind in ("LINE", "LWPOLYLINE"):
            try: at.setdefault((kind, layer), ([], []))[c[0] == "2"].append(float(v))
            except ValueError: pass
    sizes = [(max(x) - min(x), max(y) - min(y)) for x, y in at.values() if x and y]
    return [(w, h) for w, h in sizes if 127.5 <= h <= 129.5]     # only 3U: a smaller shape is easily as high as a 1U panel (p524)

def svg_outline(t):
    m = re.search(r"<svg\b[^>]*>", t, re.S)
    if not m: return []
    tag = m.group(0)
    def dim(a):
        mm = re.search(a + r'="\s*([\d.]+)\s*(mm|cm|in|px|pt)?\s*"', tag)
        if not mm: return None
        v, u = float(mm.group(1)), (mm.group(2) or "px")
        return v * {"mm": 1, "cm": 10, "in": 25.4, "px": 25.4 / 96, "pt": 25.4 / 72}[u]
    w, h = dim("width"), dim("height")
    out = []
    if w and h: out.append((w, h))
    vb = re.search(r'viewBox="\s*[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)[ ,]+([\d.]+)', tag)
    if vb: out += [(float(vb.group(1)), float(vb.group(2))), (float(vb.group(1)) * 25.4 / 96, float(vb.group(2)) * 25.4 / 96)]
    return out

def pdf_outline(b):
    m = re.search(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", b)
    if not m: return []
    x0, y0, x1, y1 = (float(v) for v in m.groups())
    return [((x1 - x0) * 25.4 / 72, (y1 - y0) * 25.4 / 72)]

def ai_outline(b):
    """Adobe Illustrator (d 2026-09-28 07:41). Tried in this order: the drawn extent (%%HiResBoundingBox - the
    panel outline when it is the outermost shape; padded by half the stroke, hence the wider tolerance for .ai in
    to_hp), the ArtBox, the MediaBox (artboard). Peaks: drawn extent 8HP (right), ArtBox 14HP (annotations)."""
    out = []
    m = re.search(rb"%%HiResBoundingBox:\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)", b)
    if m:
        x0, y0, x1, y1 = (float(v) for v in m.groups()); out.append(((x1 - x0) * 25.4 / 72, (y1 - y0) * 25.4 / 72))
    for box in (rb"ArtBox", rb"MediaBox"):
        m = re.search(rb"/" + box + rb"\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", b)
        if m:
            x0, y0, x1, y1 = (float(v) for v in m.groups()); out.append(((x1 - x0) * 25.4 / 72, (y1 - y0) * 25.4 / 72))
    return out

OUTLINE_GERB = re.compile(r"edge[_.]?cuts|\.gko$|\.gm\d*$|\.gml$|outline|boardoutline", re.I)
def measure(name, data):
    b = name.lower(); t = None
    try:
        if b.endswith(".kicad_pcb"): return kicad_outline(data.decode("utf-8", "replace"))
        if b.endswith(".brd") and data.startswith(OLD_KICAD): return old_kicad_outline(data.decode("latin-1"))
        if b.endswith(".brd"): return eagle_outline(data.decode("utf-8", "replace"))
        if b.endswith(".dxf"): return dxf_outline(data.decode("latin-1"))
        if b.endswith(".svg"): return svg_outline(data.decode("utf-8", "replace"))
        if b.endswith(".pdf"): return pdf_outline(data)
        if b.endswith(".ai"): return ai_outline(data)
        if OUTLINE_GERB.search(b): return gerber_outline(data.decode("latin-1"))
        if b.endswith(".zip"):
            z = zipfile.ZipFile(io.BytesIO(data)); out = []
            for n in z.namelist():
                if OUTLINE_GERB.search(n.rsplit("/", 1)[-1]): out += gerber_outline(z.read(n).decode("latin-1"))
                elif n.lower().endswith(".kicad_pcb"): out += kicad_outline(z.read(n).decode("utf-8", "replace"))
            return out
    except Exception:
        return []
    return []

def svg_scale(t, tag):
    """mm per user unit, and the page's own viewBox origin does not matter here (only sizes are used)"""
    U = {"mm": 1, "cm": 10, "in": 25.4, "pt": 25.4 / 72, "pc": 25.4 / 6}
    # a size without a unit is in px: 96 to the inch, but 72 in Illustrator's files and 90 in Inkscape's before 0.92
    old = re.search(r'inkscape:version="0\.(\d+)', tag)
    U["px"] = 25.4 / (72 if re.search(r"Adobe Illustrator", t[:3000]) else 90 if old and int(old.group(1)) < 92 else 96)
    w = re.search(r'\swidth="\s*([\d.]+)\s*(mm|cm|in|px|pt|pc)?\s*"', tag)
    vb = re.search(r'viewBox="\s*[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)[ ,]+([\d.]+)', tag)
    if w and vb and float(vb.group(1)): return float(w.group(1)) * U[w.group(2) or "px"] / float(vb.group(1))
    return U["px"]

def svg_drawn(t):
    """Outlines DRAWN in an SVG (a panel on an A4 page, Chronos p1266, 2026-12-23): [(w, h)] in mm of the rectangles,
    paths and polygons that are 3U high, turned or not. A panel drawn as separate lines counts by its two long sides.
    Not 1U: too many other things are about 4 cm high. More than one HP width in the file -> [] (which one is it?)."""
    import xml.etree.ElementTree as ET
    m = re.search(r"<svg\b[^>]*>", t, re.S)
    if not m: return []
    k = svg_scale(t, m.group(0)); boxes = []
    num = lambda s: [float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", s or "")]
    def mul(a, b): return (a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1], a[0]*b[2]+a[2]*b[3], a[1]*b[2]+a[3]*b[3], a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5])
    def matrix(s):
        M = (1, 0, 0, 1, 0, 0)
        for f, a in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
            v = num(a)
            if f == "matrix" and len(v) == 6: M = mul(M, v)
            elif f == "translate" and v: M = mul(M, (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0))
            elif f == "scale" and v: M = mul(M, (v[0], 0, 0, v[-1], 0, 0))
            elif f == "rotate" and v:
                c, n = math.cos(math.radians(v[0])), math.sin(math.radians(v[0])); x, y = (v[1], v[2]) if len(v) > 2 else (0, 0)
                M = mul(M, (c, n, -n, c, x - c*x + n*y, y - n*x - c*y))
        return M
    def subpaths(d):
        """points of each subpath: ends of lines and arcs, eight points along each curve"""
        tok = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d); i = 0; c = ""; x = y = sx = sy = 0.0; cur = []; out = []
        N = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}
        while i < len(tok):
            if tok[i].isalpha(): c = tok[i]; i += 1
            if c in "Zz":
                x, y = sx, sy
                if i < len(tok) and not tok[i].isalpha(): return out + [cur]          # not a valid path: stop here
                continue
            n = N[c.upper()]; v = [float(q) for q in tok[i:i + n]]; i += n
            if len(v) < n: break
            r = c.islower(); C = c.upper()
            if C == "H": x = v[0] + (x if r else 0); cur.append((x, y)); continue
            if C == "V": y = v[0] + (y if r else 0); cur.append((x, y)); continue
            if C == "A": v = v[5:]
            P = [(v[j] + (x if r else 0), v[j + 1] + (y if r else 0)) for j in range(0, len(v), 2)]
            if C == "M":
                if cur: out.append(cur)
                cur = []; sx, sy = P[0]; c = "l" if r else "L"
            elif len(P) > 1:
                Q = [(x, y)] + P; g = len(Q) - 1
                for s8 in range(1, 8):
                    u = s8 / 8; cur.append(tuple(sum(math.comb(g, a) * u**a * (1 - u)**(g - a) * Q[a][z] for a in range(g + 1)) for z in (0, 1)))
            x, y = P[-1]; cur.append((x, y))
        return out + [cur]
    def walk(e, M):
        tag = e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""
        if tag in ("", "defs", "clipPath", "mask", "symbol", "pattern", "marker", "metadata", "text"): return
        if re.search(r"display\s*:\s*none", e.get("style") or "") or e.get("display") == "none": return
        M = mul(M, matrix(e.get("transform"))); g = lambda a: (num(e.get(a)) or [0.0])[0]; S = []
        if tag == "rect": x, y, w, h = g("x"), g("y"), g("width"), g("height"); S = [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)]]
        elif tag == "path": S = subpaths(e.get("d") or "")
        elif tag in ("polygon", "polyline"): v = num(e.get("points")); S = [list(zip(v[::2], v[1::2]))]
        elif tag == "line": S = [[(g("x1"), g("y1")), (g("x2"), g("y2"))]]
        for q in S:
            q = [((M[0]*a + M[2]*b + M[4]) * k, (M[1]*a + M[3]*b + M[5]) * k) for a, b in q]
            if len(q) > 1: xs, ys = [a for a, _ in q], [b for _, b in q]; boxes.append((min(xs), min(ys), max(xs), max(ys)))
        for ch in e: walk(ch, M)
    root = ET.fromstring(t.encode("utf-8") if not t.lstrip().startswith("<?xml") else re.sub(r"^\s*<\?xml[^>]*\?>", "", t).encode("utf-8"))
    for ch in root: walk(ch, (1, 0, 0, 1, 0, 0))
    return drawn_3u(boxes)

def drawn_3u(boxes):
    """the 3U outline among the shapes drawn on a page: (x0, y0, x1, y1) in mm -> [(w, h)]; [] if there is none, or more than one HP width"""
    out = [(x1 - x0, y1 - y0) for x0, y0, x1, y1 in boxes]
    for turn in (0, 1):                                    # long sides drawn as separate lines: same ends, two places
        side = {}
        for b in boxes:
            x0, y0, x1, y1 = b if not turn else (b[1], b[0], b[3], b[2])
            if x1 - x0 < 0.05 and 127.5 <= y1 - y0 <= 129.5: side.setdefault(round(y0), []).append((x0, y1 - y0))
        for v in side.values():                            # exactly two places: with more, there is a second panel on the page (p574, 2026-12-28)
            at = sorted(x for x, _ in v); places = 1 + sum(b - a > 0.6 for a, b in zip(at, at[1:]))
            if places == 2 and at[-1] - at[0] > 4: out.append((at[-1] - at[0], v[0][1]))
    hit = {}
    for w, h in out:
        r = to_hp(w, h)
        if r and r[0] == "3U": hit.setdefault(r[1], (min(w, h) if r[1] < 26 else w, max(w, h) if r[1] < 26 else h))
    return list(hit.values()) if len(hit) == 1 else []

def pdf_drawn(b):
    """Outlines drawn in a PDF whose page is bigger than the panel (RebelTechnology's Panels/FP_*.pdf, 2026-12-28), as svg_drawn"""
    boxes = []; end = 0
    def mul(a, c): return (a[0]*c[0]+a[1]*c[2], a[0]*c[1]+a[1]*c[3], a[2]*c[0]+a[3]*c[2], a[2]*c[1]+a[3]*c[3], a[4]*c[0]+a[5]*c[2]+c[4], a[4]*c[1]+a[5]*c[3]+c[5])
    for s in re.finditer(rb"stream\r?\n", b):
        if s.start() < end: continue                                                 # "stream" inside compressed data
        z = zlib.decompressobj()
        try: t = z.decompress(b[s.end():], 20_000_000)
        except zlib.error: continue
        end = len(b) - len(z.unused_data) if z.eof else 0
        if b"\0" in t[:2000] or not re.search(rb"[\d.]\s+(re|l)\s", t): continue         # a font or picture, not a page
        M = (1, 0, 0, 1, 0, 0); stack = []; n = []; cur = []
        def at(x, y): return ((M[0]*x + M[2]*y + M[4]) * 25.4 / 72, (M[1]*x + M[3]*y + M[5]) * 25.4 / 72)
        path = []                                                                    # counts only when it is painted: frames for clipping aren't visible (p491)
        def done():
            if len(cur) > 1: xs, ys = [p[0] for p in cur], [p[1] for p in cur]; path.append((min(xs), min(ys), max(xs), max(ys)))
            cur.clear()
        for w in t.decode("latin-1").split():
            if re.fullmatch(r"[-+]?(\d+\.?\d*|\.\d+)", w): n.append(float(w)); continue
            if w == "cm" and len(n) >= 6: M = mul(n[-6:], M)
            elif w == "q": stack.append(M)
            elif w == "Q" and stack: M = stack.pop()
            elif w == "re" and len(n) >= 4: done(); x, y, dx, dy = n[-4:]; cur += [at(x, y), at(x + dx, y), at(x, y + dy), at(x + dx, y + dy)]; done()
            elif w == "m" and len(n) >= 2: done(); cur.append(at(*n[-2:]))
            elif w in ("l", "c", "v", "y") and len(n) >= 2: cur.append(at(*n[-2:]))
            elif w in ("S", "s", "f", "F", "f*", "B", "B*", "b", "b*"): done(); boxes += path; path.clear()
            elif w == "n": cur.clear(); path.clear()
            n = []
    return drawn_3u(boxes)

def measure_drawn(name, data):
    try: return pdf_drawn(data) if name.lower().endswith(".pdf") else svg_drawn(data.decode("utf-8", "replace"))
    except Exception as e:
        print(f"panel_photos.py: outline not read in {name}: {e}", file=sys.stderr); return []

def to_hp(w, h, lo=-0.3):
    """(label, hp) if (w, h) is a eurorack panel outline, else None; accepts a rotated panel. `lo`: how much wider
    than N x 5.08 mm the measure may be (-0.7 for .ai drawn extents, which include half the outline stroke)."""
    for W, H in ((w, h), (h, w)):
        fmt = "3U" if 127.5 <= H <= 129.5 else "1U" if 38.5 <= H <= 44.0 else None
        if not fmt: continue
        hp = round(W / 5.08)
        if hp >= 1 and lo <= hp * 5.08 - W <= 1.0: return fmt, hp
    return None

def scope_files(repo, md):
    scope, files = SCOPE.modulefiles(repo, md)
    if scope is None: return ".", []
    tree = open(os.path.join(HERE, "trees", repo.replace("/", "_") + ".txt")).read().splitlines()
    # generic subfolder: add its parent's files that are not in another module's own folder
    if scope not in (".", "") and GENERIC.match(scope.rstrip("/").rsplit("/", 1)[-1]):
        parent = scope.rstrip("/").rsplit("/", 1)[0] if "/" in scope.rstrip("/") else "."
        if parent == ".":
            if len(SCOPE.moduledirs(repo)) <= 1:
                files = sorted(set(files) | {f for f in tree})
        else:
            files = sorted(set(files) | {f for f in tree if f.startswith(parent + "/")})
    # the repo's only module, in a subfolder that scope.py found by itself: its panel can lie at the top of the repo (p886, 2026-12-28)
    if (md or ".") == "." and scope not in (".", ""):
        files = sorted(set(files) | {f for f in tree if "/" not in f and PANELW.search(f) and kind(f)})
    return scope, files

def is_guide(path):
    """path: within the module's folder"""
    name = path.rsplit("/", 1)[-1]
    return bool(DOC.search(path) and (BUILD_NAME.search(name) or BUILD_DIR.search("/" + path)) and not NOT_BUILD.search("/" + path) and not NOT_BUILD_NAME.search(name))

def guides_elsewhere(repo, md, module_name, files):
    """build guides outside the module's own files whose path names the module (p512: Build_Instructions/0HP_0ttenuator/...;
    d 2026-12-22, issue 22), except those in another module's folder"""
    others = tuple(d + "/" for _, d in SCOPE.moduledirs(repo) or [] if d not in (".", md))
    return [f for f in find_boms.places(repo, md, module_name, elsewhere=True) if is_guide(f) and f not in files and not f.startswith(others)]

def norm(name):
    b = name.rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()
    b = re.sub(r"\d{4}-\d{2}-\d{2}(_\d+)?|\bv\d+(\.\d+)*\b|\brev\s?\w+\b|panel|front|face ?plate|pcb|main|board|gerbers?|final|_bom|\bbom\b", " ", b)
    return re.sub(r"[^a-z0-9]", "", b)

# ---------- folders that hold several modules (2026-12-23) ----------
# Each file goes to the module it is named after: by the module's own boards (component_results.boards) and its name. The longest
# match wins, so 2xVCA_SMD_6HP_panel.svg goes to 2xVCA (SMD) and not to 2xVCA. A tie goes to all of them (an SMD and a
# THT version with one panel). A file named after none of them is left out. Test: data/panel_shared_test.py
SHARED = {}
def add_module(rid, repo, md, name, boards):
    v = SHARED.setdefault((repo, (md or ".").strip("/") or "."), [])
    v[:] = [x for x in v if x[0] != rid] + [(rid, name or "", tuple(sorted(boards)))]

def words(name):
    b = re.sub(r"(?<![0-9a-z])\d{1,2}\s?hp(?![a-z])|(?<=[-_ ])\d+\.\d+(?=[-_ ]|$)", " ", name.lower())      # sizes and versions: 4520-1.0-6HP-panel
    b = re.sub(r"\d{4}-\d{2}-\d{2}(_\d+)?|\bv\d+(\.\d+)*\b|\brev\s?\w+\b|panel|front|face ?plate|pcb|main|board|gerbers?|final|_bom|\bbom\b", " ", b)
    return re.findall(r"[a-z0-9]+", b)

def match(f, stem, is_name):
    """how many characters of the file name `f` (words) and of a module's board or name (words) agree; 0 = not its file"""
    a, b = "".join(f), "".join(stem)
    if not a or not b: return 0
    if a.startswith(b) and (len(b) >= 4 or not is_name): return len(b)
    if b.startswith(a) and (len(a) >= 4 or stem[:len(f)] == f): return len(a)                 # 234-1.0-4HP-panel, 234_sync_clock_divider
    return 0

def nameless(f): return bool(PANELW.search(f.rsplit("/", 1)[-1]) and kind(f)) and not [w for w in words(f.rsplit("/", 1)[-1].rsplit(".", 1)[0]) if not w.isdigit()]
def one_circuit(mods):
    by_hand = [bool(re.fullmatch(r"(stripboard|protoboard|breadboard)( \+ (stripboard|protoboard|breadboard))*", LAYOUT.get(i, ""))) for i, _, _ in mods]
    return by_hand.count(False) <= 1 and len({re.sub(r"\s*\(.*?\)", "", name).lower() for _, name, _ in mods}) == 1

def own_files(rid, repo, md, files, alone=None):
    """`alone`, a set, receives the files that go to this module only.
    A panel file that names nobody ('faceplate.dxf') goes to all of them if they are versions of one circuit: the same name except for
    the part in brackets, and only one has a printed board while the others are wired by hand (util LFO, p525 and p526, 2026-12-28).
    With several printed boards nobody knows which one it fits: nameless() names it, and row() says so in panel_basis"""
    mods = SHARED.get((repo, (md or ".").strip("/") or "."), [])
    if len(mods) < 2 or rid not in [m[0] for m in mods]: return files
    if mods[0][2] and len({m[2] for m in mods}) == 1: return files                              # one board that holds all of them
    stems = {i: [(words(b.rsplit("/", 1)[-1].rsplit(".", 1)[0]), False) for b in boards] + [(words(name.replace("/", " ")), True)] for i, name, boards in mods}
    out = []
    for f in files:
        w = words(f.rsplit("/", 1)[-1].rsplit(".", 1)[0])
        score = {i: max(match(w, st, nm) for st, nm in v) for i, v in stems.items()}
        if score[rid] and score[rid] == max(score.values()) or one_circuit(mods) and nameless(f):
            out.append(f)
            if alone is not None and list(score.values()).count(score[rid]) == 1: alone.add(f)
    return out

_boards = component_results.boards()
for _r in MODS: add_module(_r["id"], _r["repo"], _r["module_dir"], _r["module_name"], _boards.get(_r["id"], ()))

# Panel sizes read by hand (data/panel-sizes.tsv: id, hp, basis), for a drawing the script cannot settle, e.g. one file
# with the panels of two modules (p1178). They beat a measured size, so a new run keeps them.
SIZES = {}
if os.path.exists(os.path.join(HERE, "panel-sizes.tsv")):
    for _l in open(os.path.join(HERE, "panel-sizes.tsv"), encoding="utf-8").read().splitlines()[1:]:
        if _l.strip() and not _l.startswith("#"): _f = _l.split("\t"); SIZES[_f[0]] = (_f[1], _f[2])

# The width that a README states, for a module without panel files. The README lies in the module's folder, or at the top of the repo if the
# table has no other module of that repo. It has to state exactly one value. Not counted: addresses (a shop's page for another product, p636) and lines
# about a case or skiff (p463: 'fits into a Moog 60 HP skiff'). Look at each new hit once: a README can state the width of another module.
NOT_WIDTH = re.compile(r"\b(skiff|case|enclosure)s?\b", re.I)
def stated_width(repo, md, base, files):
    """(label, what panel_basis says) or ("", "")"""
    is_readme = lambda f: re.match(r"(?i)(readme|index)(\.(md|txt|rst|markdown))?$", f.rsplit("/", 1)[-1])
    own = [f for f in files if is_readme(f) and (f.rsplit("/", 1)[0] + "/" if "/" in f else "") == base]
    if not own and len({(r["repo"], r["id"]) for r in MODS if r["repo"] == repo}) == 1:
        own = [f for f in open(os.path.join(HERE, "trees", repo.replace("/", "_") + ".txt"), encoding="utf-8", errors="replace").read().splitlines() if "/" not in f and is_readme(f)]
    for f in own[:1]:
        lines = [re.sub(r"\s+", " ", re.sub(r"https?://\S+", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", l))).strip(" #*->|") for l in (fetch(repo, f) or b"").decode("utf-8", "replace").splitlines()]
        lines = [l for l in lines if HP_TEXT.search(l) and not NOT_WIDTH.search(l)]
        vals = {int(v) for l in lines for v in HP_TEXT.findall(l) if 1 <= int(v) <= 104}
        if len(vals) == 1:
            l = lines[0]; m = HP_TEXT.search(l); a = max(0, m.start() - 60); a = l.find(" ", a) + 1 if a else 0
            b = l if len(l) - a <= 130 else l[:l.rfind(" ", 0, a + 130)] + " ..."
            quote = ("... " if a else "") + b[a:]; one_u = any(re.search(r"\b1u\b", l, re.I) for l in lines)
            return ("1U " if one_u else "") + f"{vals.pop()}HP", f"No panel files were found. The README says: '{quote}'"
    return "", ""

def blob_link(repo, br, f): return f"https://github.com/{repo}/blob/{br}/{urllib.parse.quote(f, safe='/')}"
def row(rid, repo, md, hint=""):
    if repo not in INV: return [rid, "", "repo not in inventory", "", "", "", ""]
    br = INV[repo].get("default_branch", "main").strip() or "main"
    scope, files = scope_files(repo, md)
    base = "" if scope in (".", "") else scope.rstrip("/") + "/"
    rel = lambda f: f[len(base):] if base and f.startswith(base) else f
    # a folder shared by several rows (flat collections): keep only files named after this
    # row's own board(s) - hint is "|"-separated board file names or the module name
    stems = [norm(h) for h in hint.split("|") if norm(h)] if hint else []
    if stems:
        files = [f for f in files if any(norm(f).startswith(st) or st.startswith(norm(f)) and len(norm(f)) >= 4 for st in stems)]
    alone = set(); every = files
    if not stems: files = own_files(rid, repo, md, files, alone)
    # ---- panel ----
    pf = [f for f in files if PANELW.search(rel(f)) and kind(f)]
    pf = [f for f in pf if f in alone] or pf                                       # its own panel, else one it shares (Quad VCA / Quad VCA (no pots))
    pf += [f for f in files if (repo, f) in INCL and f not in pf and kind(f)]      # d's hand additions
    pf += [f for f in INCLID.get(rid, []) if f not in pf and kind(f)]             # ... row-targeted, any folder
    if SKIPP.get(rid):                                                               # skipped panel folders of this row
        _tree = open(os.path.join(HERE, "trees", repo.replace("/", "_") + ".txt")).read().splitlines()
        for _rp, _d in SKIPP[rid]:
            if _rp != repo: continue
            pf += [f for f in _tree if f.startswith(_d + "/") and f not in pf and PANELW.search(f[len(_d.rsplit("/", 1)[0]) + 1 if "/" in _d else 0:]) and kind(f)]
    pf = [f for f in pf if (repo, f) not in PEXCL]                                  # d's hand exclusions
    # SVGs are often panel designs (d, 2026-09-28 01:01): an SVG in scope that measures as a Eurorack panel
    # outline (to_hp: 3U 127.5-129.5 mm or 1U 38.5-44 mm tall, whole-HP width) is a panel file whatever its name.
    svg_outline_hits = []
    # not: VCV Rack plugin panels (software, res/ folders), web assets, PCB plots, cards, schematics, manuals, diagrams
    NOT_PANEL_SVG = re.compile(r"vcv|(^|/)(res|web|assets)/|pcb|card|schem|manual|diagram|annotat|logo|icon", re.I)
    for f in [f for f in files if f.lower().endswith(".svg") and f not in pf and not NOT_PANEL_SVG.search(f) and (repo, f) not in PEXCL]:
        data = fetch(repo, f)
        if data is None and f in OLD_FILES.get(rid, ()):      # nobody can measure it now, so the list keeps what it says (p1172, 2026-12-28)
            pf.append(f); svg_outline_hits.append(f); print(f"{rid} {f}: NOT MEASURED, no copy: stays a panel file", file=sys.stderr); continue
        if data and any(to_hp(w, h) for w, h in measure(f, data)):
            pf.append(f); svg_outline_hits.append(f)
    kinds = sorted({"kicad" if f.lower().endswith(".brd") and (fetch(repo, f) or b"").startswith(OLD_KICAD) else kind(f) for f in pf}, key=ORDER.index)
    panel = basis = ""
    if pf:
        meas = []; no_copy = []
        cand = [f for f in pf if re.search(r"\.(kicad_pcb|brd|dxf|svg|pdf|zip|ai)$", f, re.I) or OUTLINE_GERB.search(f.rsplit("/", 1)[-1])]
        cand = sorted(cand, key=lambda f: ("backup" in f.lower(), not f.lower().endswith((".kicad_pcb", ".brd")), f))[:6]   # backup copies last (p851: they took all six places)
        for f in cand:
            data = fetch(repo, f)
            if not data: no_copy.append(f); continue
            size = measure(f, data)
            if f.lower().endswith((".svg", ".pdf")):        # the outline drawn on the page beats the page (p225: 6HP on a 12HP page)
                page = {to_hp(w, h) for w, h in size} - {None}; drawn = measure_drawn(f, data)
                if drawn and not page & {to_hp(w, h) for w, h in drawn}: size = drawn
            for w, h in size:
                r = to_hp(w, h, -0.7 if f.lower().endswith(".ai") else -0.3)
                if r: meas.append((r, f, w, h)); break
        stated = sorted({int(m.group(1)) for f in pf + ([scope] if scope != "." else []) for m in HP_NAME.finditer(f)})
        src = ""
        if not stated:
            rd = [f for f in files if re.match(r"(?i)(readme|index)(\.(md|txt|rst|markdown))?$", f.rsplit("/", 1)[-1]) and (f.rsplit("/", 1)[0] + "/" == base or (not base and "/" not in f))]
            for f in rd[:1]:
                txt = (fetch(repo, f) or b"").decode("utf-8", "replace")
                vals = sorted({int(v) for v in HP_TEXT.findall(txt) if 1 <= int(v) <= 104})
                if len(vals) == 1: stated, src = vals, f"README {f}"
                elif vals: src = f"README {f} names several HP values {vals} - not used"
        else:
            src = "file/folder name"
        hps = sorted({(r[0][0], r[0][1]) for r in meas})
        if not stated and not meas:                             # a panel that can't be measured, but the module is called "... (2HP)" (p1047)
            v = {int(x) for x in HP_NAME.findall(NAMES.get(rid, ""))}
            if len(v) == 1: stated, src = sorted(v), f"module name '{NAMES[rid]}'"
        if len(hps) == 1:
            (fmt, hp) = hps[0]; f, w, h = meas[0][1], meas[0][2], meas[0][3]
            label = (f"1U {hp}HP" if fmt == "1U" else f"{hp}HP")
            basis = f"measured {w:.2f} x {h:.2f} mm outline in {f}"
            if stated and stated != [hp]:   # sources disagree: do not pick one (d 2026-09-26)
                label = "HP ?"; basis = f"CONFLICT: measured {hp}HP ({w:.2f} x {h:.2f} mm outline in {f}) but stated {stated} ({src})"
            elif stated: basis += f"; agrees with {src} ({stated[0]}HP)"
        elif len(hps) > 1:
            label = "HP ?"; basis = "outlines disagree: " + ", ".join(f"{fmt} {hp}HP in {f}" for ((fmt, hp), f, _, _) in meas)
        elif len(stated) == 1:
            label = f"{stated[0]}HP"; basis = f"stated in {src}" + (" (" + ", ".join(f for f in pf if HP_NAME.search(f))[:200] + ")" if src == "file/folder name" else "")
        else:
            label = "HP ?"; basis = ("not measured, there is no copy of " + ", ".join(no_copy) if no_copy else "no measurable outline") + (f"; {src}" if src else "") + (f"; names state {stated}" if len(stated) > 1 else "")
        if rid in SIZES:
            if not label.startswith("HP ?") and label != SIZES[rid][0]: print(f"panel_photos.py: {rid} measures {label}, but data/panel-sizes.tsv says {SIZES[rid][0]}: look again", file=sys.stderr)
            label, basis = SIZES[rid]
        panel = f"{label} · {' + '.join(kinds)}"
        basis += " | " + panel_files.sentence(pf)
        if svg_outline_hits:
            basis += " | svg by panel outline: " + ", ".join(svg_outline_hits[:8]) + (" ..." if len(svg_outline_hits) > 8 else "")
    # HP in the module's NAME (d, 2026-09-28 09:06: "ADSR (4HP)" - "it should be marked as 4HP - its in the name"):
    # with no panel files to measure, one HP value stated in the row's module name, else in its module folder
    # path, gives a bare "NHP". Two different values in the same source state nothing.
    if not pf:
        for src_name, txt in (("module name", NAMES.get(rid, "")), ("module folder", md)):
            v = sorted({int(x) for x in HP_NAME.findall(txt or "")})
            if len(v) == 1:
                panel = f"{v[0]}HP"; basis = f'stated in {src_name} "{txt}"'
                break
        if rid in SIZES: panel, basis = SIZES[rid]
        elif not panel: panel, basis = stated_width(repo, md, base, every)
        given = {f for l in INCLID.values() for f in l}
        unclear = [f for f in every if nameless(f) and f not in files and f not in given]
        if unclear: basis = (basis + " | " if basis else "") + "It isn't clear for which of the modules in this folder these panel files are: " + ", ".join(unclear[:8])
    # 0HP modules (d, 2026-09-28 08:24): a module whose folder says "0HP" (not 10HP / 20HP) is 0 HP - it has no
    # panel of its own, so there is nothing to measure. Overrides whatever was found above.
    if ZERO_HP.search(md):
        panel = "0HP" + (f" · {' + '.join(kinds)}" if pf else "")
        basis = f'stated in module folder "{md}" (0HP: mounted behind the panel)' + (" | " + panel_files.sentence(pf) if pf else "")
    FILES[rid] = pf
    # ---- build guides ----
    bdocs = [f for f in files if is_guide(rel(f))]
    named = guides_elsewhere(repo, md, NAMES.get(rid, ""), files)
    im = [f for f in files if IMG.search(f)]
    bimg = [f for f in im if BUILD_DIR.search("/" + rel(f)) or re.search(r"assembly|assembling|build[-_ ]?step|(^|[^a-z])step[-_ ]?\d", rel(f).rsplit("/", 1)[-1], re.I)]
    # numbered photo series ("1-tools.jpg", "10-teensy.jpg") beside a build document are its steps
    if bdocs:
        numbered = [f for f in im if re.match(r"\d{1,3}[-_ .]", f.rsplit("/", 1)[-1]) and f not in bimg]
        if len(numbered) >= 4: bimg += numbered
    bdirs = sorted({f.rsplit("/", 1)[0] if "/" in f else "." for f in bimg})
    blinks = [f"https://github.com/{repo}/blob/{br}/{urllib.parse.quote(f, safe='/')}" for f in bdocs + named] + \
             [f"https://github.com/{repo}/tree/{br}/{urllib.parse.quote(d, safe='/')}" for d in bdirs if d != "."]
    bbasis = (f"{len(bdocs + named)} document(s)" + (f", {len(named)} of them outside the module's folder, by the module's name" if named else "") + (f", {len(bimg)} build-step photo(s) in {len(bdirs)} folder(s)" if bimg else "")) if blinks else ""
    # ---- photos ----
    # a build-step image whose NAME says the module is finished also goes in photo, and stays in the build folder
    # (d, 2026-09-28 09:49: "finished", "complete", "done", "final", "assembled"; 18:47: any name containing the
    # word counts, stage shots such as "smt_done" / "tacking-done" included). The content check still applies.
    fin = [f for f in bimg if FINISHED.search(f.rsplit("/", 1)[-1].rsplit(".", 1)[0])]
    im = [f for f in im if f not in set(bimg) or f in fin]
    ph = [f for f in im if not NOT_PHOTO.search("/" + rel(f)) and not (PANEL_DRAW.search(rel(f)) and not re.search(r"\.jpe?g$", f, re.I))]
    if re.search(r"schem", repo.split("/")[1], re.I): ph = []          # a repo of schematics (bastlSchematics) has no photos
    ph = [f for f in ph if (repo, f) not in EXCL]                          # d's hand rulings (data/photo-excludes.tsv)
    # content check (photo_check.py): drop schematics, layout plots, diagrams, screenshots, artwork
    dropped = []
    if CHECK and ph:
        kept = []
        for f in ph:
            data = fetch(repo, f)
            if data: ok, why = PC.check(data, f)
            else:      # nobody has seen it now, so the table keeps what it says, and a new picture doesn't come in unchecked
                ok = blob_link(repo, br, f) in OLD_PHOTOS.get(rid, ()); why = "NOT CHECKED, no copy: " + ("stays in the table" if ok else "left out")
                print(f"{rid} {f}: {why}", file=sys.stderr)
            (kept if ok else dropped).append(f)
            CHECKS.append((rid, f, "keep" if ok else "drop", why))
        ph = kept
    extra = [f for f in PINC.get(rid, []) if f not in ph]                   # d's hand additions, first in the list
    ph = extra + ph
    first = [f for f in PINC.get(rid, []) if f in ph]                       # ... in d's order, even when a rule also finds them
    ph = first + [f for f in ph if f not in first]
    # a photo-includes entry may be a full URL (an image the README embeds from elsewhere, e.g. Flickr; d 01:49)
    links = " ".join(f if re.match(r"https?://", f) else blob_link(repo, br, f) for f in ph)
    pbasis = f"{len(ph) - len(extra)} of {len(im)} images in scope" + (f"; {len(dropped)} dropped by content check (not photos)" if dropped else "") + (f"; left out: " + ", ".join(sorted({f.rsplit('/', 1)[-1] for f in im if f not in ph})[:6]) if len(im) > len(ph) else "")
    if fin: pbasis += f"; {len([f for f in fin if f in ph])} of them named finished/done/final in a build-step folder"
    if extra: pbasis += "; added by hand: " + ", ".join(extra)
    return [rid, panel, basis, links, pbasis if (im or extra) else "", " ".join(blinks), bbasis]

if __name__ == "__main__":
    # stdin: id, repo, module_dir, then if wanted: hint, and for a module not yet in modules.tsv its name and its files, separated by " | "
    rows = [l.rstrip("\n").split("\t") for l in sys.stdin if l.strip()]
    for r in rows:
        if len(r) > 5: add_module(r[0], r[1], r[2], r[4], component_results.named(component_results.parts(r[5]))); NAMES[r[0]] = r[4]
    ck = [a[len("--checks="):] for a in sys.argv if a.startswith("--checks=")]
    with cf.ThreadPoolExecutor(8) as ex:
        for out in ex.map(lambda r: row(*r[:4]), rows):
            print("\t".join(x.replace("\t", " ").replace("\n", " ") for x in out), flush=True)
    if "--save-files" in sys.argv: panel_files.save(FILES)
    if ck:
        with open(ck[0], "w") as fh:
            fh.write("id\tfile\tresult\tmeasured\n" + "".join("\t".join(c) + "\n" for c in sorted(CHECKS)))
