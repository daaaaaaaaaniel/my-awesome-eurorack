#!/usr/bin/env python3
"""Which files of makers' repos belong in the private backup, and which of them it lacks. The rule lives here and nowhere else.

  python3 data/backup_files.py                  what is missing, per group: files and MB. Downloads no file of any repo
  python3 data/backup_files.py --list FILE      ... and every missing file, one line each, to FILE (never into the repo: it is public)
  python3 data/backup_files.py --left-out FILE  the opposite: every file the rule leaves out, with the reason
  python3 data/backup_files.py --check          only the files the table's answers rest on; exit 1 when one is missing
  python3 data/backup_files.py --add GROUP ... NUMBER   download and add these groups (or: all). Ask d first, with the number and
                                                size; NUMBER is the number of files d said yes to, and any other number stops the run
                                                Large files are named: PDFs and pictures over 20 MB are left out, others
                                                are added (repofile.py has the rule, data/large-files.tsv the names and exceptions)
  python3 data/backup_files.py --verify         every file of the backup against its recorded hash (about a minute)

THE RULE. Every file of every table repo, at its pinned commit, is judged one by one, so a repo that is already in the backup
is judged again when a new module of it joins the table (the 2026-12 top-up did not do that). First match decides:
  never     addressed to AI agents (by path, unopened)
  evidence  files the table's answers were read from or link to, whatever their type or folder (see evidence())
  credits   licence and README files
  never     firmware, automatic copies, folders of old versions - counted from the module's folder down, so that a module
            which lives in a folder named OLD is not lost
  by type   design, library, gerbers, partslist, archive, document, picture, json: in the folder of a table module,
            in its project folder (Jump/ for a module in Jump/hardware), or in folders all modules of the repo share.
            In the other folders of the repo only the designs themselves: neighbours (probably part of a table module: a
            second board, a panel, another version, a pooled folder of gerbers or libraries). Designs of modules that are not in
            the table are left out (OTHER_MODULES).
A .json is only taken when its contents are a design (EasyEDA, or iBOM data), so those are opened while adding.
Of part libraries only what an old KiCad schematic cannot be drawn without. Panels: a temporary rule, see PANELS_WAIT.
Pictures inside a README and sheets of a schematic are found by reading files already in the backup, so --add repeats itself
until it finds no more.
--add only ever adds. Every file is checked against the maker's own git hash, written under a temporary name and linked into
place (an existing file is never replaced), the old manifest is kept beside the backup, the new one replaces it in one step, and
then all entries are checked. It ends with --check. The backup is private (licences not checked) and is never pushed from here."""
import collections, concurrent.futures as cf, csv, hashlib, json, os, posixpath, re, shutil, subprocess, sys, time, unicodedata
from urllib.parse import unquote, urlsplit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(sys.path[0], "components"))
import repofile as RF, scope, component_results as results, by_hand, fill_input
csv.field_size_limit(10**9); HERE = RF.HERE

SKIP = re.compile(r"(^|/)(\.git|node_modules|__pycache__|[^/]*[-_]?backups?([-_][^/]*)?|firmware|software|releases|build|\.pio|vendor|examples|tests?|"
                  r"old|older|obsolete|deprecated|archive|Demonstrations\+HelloWorlds)(/|$)|(^|/)\.[^/]|(^|/)_autosave-|(^|/)~|~$|[-.](bak|bck)\d*$", re.I)
FIRM = re.compile(r"(^|/)(firmware|software|releases|build|vendor|node_modules|__pycache__|Demonstrations\+HelloWorlds)/", re.I)
COPY = re.compile(r"(^|/)[^/]*backups?([-_][^/]*)?/|(^|/)\.[^/]|_autosave-|(^|/)~|~$|[-.](bak|bck)\d*$", re.I)
def _x(s): return {"." + e for e in s.split()}
TYPES = {
    "design": _x("epro2 kicad_pcb kicad_sch kicad_pro kicad_wks kicad_dru pro sch brd pcb dip dch fzz fz diy pcbdoc schdoc prjpcb lay6 lay epro eprj"),
    "library": _x("kicad_mod kicad_sym lib dcm lbr"),
    "gerbers": _x("gbr gtl gbl gts gbs gto gbo gtp gbp gko gml gm1 gm2 g1 g2 g3 drl xln ger gerber gbrjob cmp sol stc sts plc pls pos pnp mnt mnb xy"),
    "partslist": _x("csv tsv xls xlsx ods numbers bom"),
    "archive": _x("zip rar 7z"),
    "document": _x("pdf doc docx odt rtf pages"),
    "panel": _x("svg dxf ai fpd eps cdr afdesign lbrn lbrn2 scad f3d f3z fcstd 3mf stl step stp dwg skp"),
    "picture": _x("png jpg jpeg webp gif bmp tif tiff heic"),
    "json": _x("json"), "page": _x("htm html"), "text": _x("txt md")}
TYPE = {e: k for k, v in TYPES.items() for e in v}
PANEL = re.compile(r"panel|faceplate|fascia|front[-_ ]?plate|plate(?![a-z])|(^|[^a-z])front", re.I)
DRAWING = re.compile(r"schem|circuit[-_ ]?diagram|layout|strip[-_ ]?board|vero|perf[-_ ]?board|proto[-_ ]?board|breadboard|wiring|placement|(^|[^a-z])bom([^a-z]|$)", re.I)
BOMNAME = re.compile(r"(^|[^a-z])i?bom([^a-z]|$)|bill[-_ ]?of|bom\.html?$|parts?[-_ ]?list|interactive", re.I)
GUIDE = re.compile(r"(^|[^a-z])(i?bom|bill[-_ ]?of[-_ ]?materials?|parts?[-_ ]?list|build|assembl\w*|construction|calibrat\w*|how[-_ ]?to|solder\w*)([^a-z]|$)", re.I)
SETTINGS = re.compile(r"(^|/)(package(-lock)?|tsconfig[^/]*|plugin|manifest|settings|library|compile_commands|fabrication-toolkit-options|"
                      r"release-please-config|keywords|launch|tasks|cmake-kits|CMakePresets|components|config|conf|cspell|railway|diagram|"
                      r"[^/]*(settings|erc|drc|report|provenance|sha256|placement|silk_layout|inspection))\.json$|"
                      r"(^|/)(code|src|web|docs?|tools?|scripts?|analysis[^/]*|node_modules|libraries|patches|presets|vcv[^/]*|spiffs[^/]*|simulator|res|cli-test|results|firmware[^/]*|\.[^/]*)/", re.I)
DESIGNJSON = re.compile(r"(^|/)(easy ?eda|pcb-?data)|easyeda|schematic|(^|[/_ -])(sch|pcb)[_ .-]", re.I)
PROGRAM = re.compile(r"firmware|(^|[^a-z])fw([^a-z]|$)|updater|source[-_ ]?code|bootloader|(^|/)partitions[^/]*\.csv$|"
                     r"(^|/)(DaisySP|libDaisy|DaisyExamples|pico-sdk|CMSIS|Drivers|STM32[^/]*HAL[^/]*)/", re.I)   # programs and sounds inside archives, copies of firmware libraries
POOL = re.compile(r"librar|footprint|symbol|\.pretty$|custom parts|schemati|instruction|gerber|face[-_ ]?plate|panels?([-_ ]?src)?$|pdfs?$|boms?$", re.I)
OTHER_MODULES = False   # also take the designs of modules that are not in the table? They are judged again when one joins the table
SOUNDS = re.compile(r"wave?forms?|wavetable|samples|_signed_int_", re.I)   # tested on the names of archives only
# TEMPORARY (d 2026-12-22: 'just do a simple solution temporarily and flag that we need to revisit it', 'exclude kicad panels that are
# separate files'): of panels, only the files the table names are taken (they are evidence). Other panel drawings and 3D models, and KiCad
# panels in a file of their own, wait for GitHub issue #17. Gerbers and Eagle panels are not told apart from circuit boards and are taken.
PANELS_WAIT = "panels the table does not name (temporary, issue #17)"
PANELBOARD = re.compile(r"(panel(?!i[sz])|face[-_ ]?plate|front[-_ ]?plate|(^|[^a-z])plate)[^/]*$|panel/[^/]*$", re.I)   # not a bare 'front': stacked designs have circuit boards called that
PARTOF = re.compile(r"sub-?board|daughterboard|pooled|part of|covered by", re.I); NOTPART = re.compile(r"copy|duplicate|superseded|backup|older|old version|piggyback", re.I)

def tsv(name):
    p = os.path.join(HERE, name)
    if not os.path.exists(p): return []
    with open(p, encoding="utf-8", newline="") as f: return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE))
def all_modules():
    with open(os.path.join(HERE, "modules.tsv"), encoding="utf-8", newline="") as f: return list(csv.DictReader(f, delimiter="\t"))
def modules(): return [r for r in all_modules() if not r["sha"].startswith("sha256")]   # without the modules from web pages: they have no repo
def under(p, d): return d in ("", ".") or p == d or p.startswith(d.rstrip("/") + "/")

# ---------- the makers' file lists: path -> (size, git hash, mode). GitHub's listing only, no contents ----------
def listing(repo, ref):
    """from GitHub, kept in .measure/ (git-ignored); None when the repo is gone"""
    f = os.path.join(os.path.dirname(HERE), ".measure", "backup-lists", f"{repo.replace('/', '__')}@{ref}.json")
    if os.path.exists(f): return json.load(open(f, encoding="utf-8"))
    p = subprocess.run(["gh", "api", f"repos/{repo}/git/trees/{ref}?recursive=1"], capture_output=True, stdin=subprocess.DEVNULL)
    if p.returncode:
        if b"HTTP 404" in p.stderr: return None
        raise SystemExit(f"could not list {repo}: {p.stderr.decode('utf-8', 'replace')[-200:]}")
    d = json.loads(p.stdout)
    if d["truncated"]: raise SystemExit(f"GitHub cut the file list of {repo} short: not judged")   # never pass part of a list off as all of it
    t = {e["path"]: [e.get("size", 0), e["sha"], e["mode"]] for e in d["tree"] if e["type"] == "blob"}
    RF._add(f, json.dumps(t).encode()); return t
class Damaged(SystemExit): pass   # ends --check, --add and --verify with its message; brief() only prints it
def manifest(raw=None):
    """the backup's list of its files. Stops when it can't be read or isn't such a list: an empty one would make every file look missing"""
    f = os.path.join(RF.BACK, "ASSET-MANIFEST.json"); text = lambda x, *k: all(isinstance(x.get(i), str) for i in k)
    try: M = json.loads(open(f, "rb").read() if raw is None else raw)
    except (OSError, ValueError) as e: raise Damaged(f"the private backup's file list can't be read: {f} ({e})")
    if not isinstance(M, list) or not M or not all(isinstance(x, dict) and text(x, "destination") and (text(x, "source_repo", "source_path") or "source_repo" not in x and text(x, "source_url")) for x in M):
        raise Damaged(f"the private backup's file list is damaged, not a list of files as expected: {f}")
    return M
def backup():
    """repo -> {path: entry}, the set of all contents in the backup, and web addresses kept"""
    have = collections.defaultdict(dict); web = set()
    for x in manifest():
        if "source_repo" in x: have[x["source_repo"]][x["source_path"]] = x
        else: web.update((x.get("source_url"), x.get("final_url")))
    return have, web

# ---------- files the table's answers rest on ----------
URL = re.compile(r"https?://[^\s|<>\"]+")
def github(url):
    """(repo, path, is a folder) of a GitHub address, else None"""
    u = urlsplit(url); q = unquote(u.path).strip("/").split("/"); h = u.netloc.lower()
    if h == "htmlpreview.github.io": return github(unquote(u.query))
    if h in ("github.com", "www.github.com") and len(q) > 4 and q[2] in ("blob", "raw", "tree"): return "/".join(q[:2]), "/".join(q[4:]), q[2] == "tree"
    if h == "raw.githubusercontent.com" and len(q) > 3: return "/".join(q[:2]), "/".join(q[3:]), False
def evidence(rows, trees, companions):
    """(repo, path) -> row ids; web addresses -> row ids; names no file of the repo matches"""
    E = collections.defaultdict(set); W = collections.defaultdict(set); lost = []; named = collections.defaultdict(set); R = {r["id"]: r for r in rows}
    low = {r: collections.defaultdict(list) for r in trees}
    for r, t in trees.items():
        for p in t or (): low[r][p.rsplit("/", 1)[-1]].append(p)
    def path(repo, p, i, what):
        t = trees.get(repo); p = p.strip()
        if t is None or p not in t: p = p.split("!")[0].strip()     # a file inside an archive: archive.zip!file
        if not p or t is None or what == "licence" and COPY.search(p): return   # the board itself says the same
        if p in t: E[repo, p].add(i); named[i].add(p.rsplit("/", 1)[-1]); return
        if p in named[i]: return                      # a bare name whose full path another record gives
        for r in [repo] + sorted(companions.get(i, ())):
            d = R[i]["module_dir"] if i in R and r == repo else "."   # a bare name: the file of that name in the module's folder, else in the repo
            c = [q for q in low[r][p.rsplit("/", 1)[-1]] if q == p or q.endswith("/" + p)]; near = [q for q in c if under(q, d)] or c
            if near: [E[r, q].add(i) for q in near]; return
        lost.append((i, repo, p, what))
    def url(u, i, what):
        u = u.rstrip(").,;'"); g = github(u)
        if not g:
            if what in ("photos", "schematic", "build"): W[u].add(i)
            return
        repo, p, folder = g
        if trees.get(repo) is None:
            if repo not in trees and not repo.endswith("/my-awesome-eurorack"): lost.append((i, repo, p, what))
            return
        if folder: [E[repo, q].add(i) for q in trees[repo] if q.startswith(p.rstrip("/") + "/")]
        else: path(repo, p, i, what)
    types = fill_input.Types(); gerber = lambda p: "gerbers" in types.rows.get(fill_input.extension(p), ("", []))[1]   # the program's own list of file types
    # The documents of each module that the component program knows, also older versions that it ruled out, because somebody may want
    # to compare them. No answer rests on automatic copies, files without components (such as most panels) and files that the
    # program could not open or use ('unknown', 'archive'). The rule below judges these by their type
    for i, L in results.documents().items():
        for l in L:
            if l["kind"] in ("unknown", "archive") or l["used"] == "no" and re.search(r"^backup$|no components$", l["why"]): continue
            if l["local_repo"] not in trees: lost.append((i, l["local_repo"], l["document"], "document, and its repo is not one of ours")); continue
            repo, f = l["local_repo"], l["document"]; other = "/".join(f.split("/")[:2])
            if f not in (trees[repo] or ()) and other in trees: repo, f = other, f[len(other) + 1:]     # p29: its boards are in repos of their own
            if f.endswith("/") and "!" not in f:      # gerbers: the program names their folder
                L2 = [p for p in trees[repo] or () if posixpath.dirname(p) + "/" == f and gerber(p)]
                for p in L2: path(repo, p, i, "gerbers")
                if not L2: lost.append((i, repo, f, "gerbers"))
            else: path(repo, f, i, "document")
    # The documents that answers worked out by hand rest on: the program doesn't know all of them (p1267's drawing)
    for e in by_hand.read():
        if e["module"] in R and not R[e["module"]]["sha"].startswith("sha256"):
            for d in by_hand.parts(e["documents"]): path(R[e["module"]]["repo"], d, e["module"], "answer by hand") if "://" not in d else url(d, e["module"], "photos")
    for l in tsv("design-licences.tsv"): [path(R[l["id"]]["repo"], f, l["id"], "licence") for f in l["files"].split("; ") if l["id"] in R]
    for l in tsv("bom-links.tsv"): url(l["url"], l["id"], "BOM link")
    for l in tsv("photo-includes.tsv"):
        if l["id"] in R and "://" not in l["path"]: path(R[l["id"]]["repo"], l["path"], l["id"], "photo")
    for l in tsv("panel-includes.tsv"): path(l["repo"], l["file"], l["id"] or "", "panel")
    for r in rows:
        for k in ("schematic", "photos", "build"): [url(u, r["id"], k) for u in URL.findall(r[k])]
        m = re.search(r"panel files \(\d+\): (.*)", r["panel_basis"])
        for f in m.group(1).split(" | ")[0].removesuffix(" ...").split(", ") if m else (): path(r["repo"], f, r["id"], "panel")
    return E, W, lost

# ---------- the rule for one file ----------
class Repo:
    def __init__(s, repo, tree, dirs, others, parts=()):
        s.parts = [d for d in parts if d]
        s.tree = tree; s.dirs = sorted(dirs, key=len, reverse=True); s.others = others
        s.home = {d: scope._s(scope._dir((d + "/x.kicad_pcb").encode())) if d not in ("", ".") else "." for d in dirs}
        s.gerb = {posixpath.dirname(p) for p in tree if TYPE.get(posixpath.splitext(p)[1].lower()) == "gerbers"}
        s.old = None
    def place(s, p):
        """(where, the path from there down)"""
        for d in s.dirs:
            if d not in ("", ".") and under(p, d): return "module", p[len(d.rstrip("/")) + 1:]
        o = max((len(d) for d in s.others if under(p, d)), default=0)
        for d, h in s.home.items():
            if h not in (".", d) and under(p, h) and o <= len(h): return "project", p[len(h) + 1:]
        if any(d in ("", ".") for d in s.dirs): return "module", p
        if o: return "other", p
        return ("shared", p) if scope._dir(p.encode("utf-8", "surrogateescape")) == b"." else ("other", p)
    def near(s, p):
        """probably part of a table module. No script can tell for certain. True when the repo has only one or two table modules;
        when the file sits beside just one, in a folder of their own (X/X_panel beside X/X_main); or when it is in a folder of
        gerbers, libraries, build instructions ... kept next to the table modules' folders for all of them. s.parts are the
        folders known to belong to a module: one of its answers was read there, or skips.tsv calls the folder its sub-board"""
        if len(s.dirs) <= 2 or any(under(p, d) for d in s.parts): return True
        for d in s.dirs:
            up = posixpath.dirname(d.rstrip("/"))
            while up and scope._norm(up.rsplit("/", 1)[-1].encode()) in scope.CONT: up = posixpath.dirname(up)
            if up and under(p, up) and sum(under(x, up) for x in s.dirs) == 1: return True
        q = p.split("/")[:-1]
        return any(POOL.search(x) and (i == 0 or any(under(d, "/".join(q[:i])) for d in s.dirs) or scope._norm(q[i - 1].encode()) in scope.CONT) for i, x in enumerate(q))
    def judge(s, p, ev):
        """(True, group) or (False, reason)"""
        if RF.for_agents(p): return False, "addressed to AI agents"
        if ev: return True, "evidence"
        b = p.rsplit("/", 1)[-1].lower(); where, rel = s.place(p); e = posixpath.splitext(b)[1]; k = TYPE.get(e)
        if b.startswith(("license", "licence", "copying", "copyright", "notice")) and e in ("", ".md", ".txt", ".pdf", ".rst", ".html"): return True, "credits"
        if FIRM.search(rel) or PROGRAM.search(rel) or k == "archive" and SOUNDS.search(b): return False, "firmware, programs, sounds"
        if COPY.search(rel): return False, "automatic copies and hidden files"
        if SKIP.search(rel): return False, "old versions, tests, examples"
        ok, g = s.bytype(p, rel, b, e, k)
        if where != "other" or not ok: return ok, g
        # another folder of the repo: a second board, a panel, another version, or a module that is not in the table. Only the
        # designs themselves are taken; pictures, 3D models and other papers are not
        if g in ("design", "gerbers", "library", "archive", "partslist") or (k == "document" and (DRAWING.search(rel) or GUIDE.search(rel))) or (
                g == "json" and DESIGNJSON.search(rel)):
            return (True, "neighbours") if s.near(p) else (OTHER_MODULES, "othermodules")
        return False, "modules not in the table: papers, pictures, 3D"
    def bytype(s, p, rel, b, e, k):
        if b.startswith("readme"): return True, "credits"
        if k == "library": return (True, "library") if s.needs_lib(p) else (False, "part libraries")
        if k == "document" and re.search(r"data[-_ ]?sheets?", rel, re.I): return False, "chip makers' datasheets"
        if (e.startswith(".kicad_") or e in (".pro", ".sch") and posixpath.splitext(p)[0] + ".kicad_pcb" in s.tree) and PANELBOARD.search(p): return False, PANELS_WAIT
        if k in ("design", "gerbers", "partslist", "archive", "document"): return True, k
        if k == "text":
            if e == ".txt" and posixpath.dirname(p) in s.gerb and not GUIDE.search(b): return True, "gerbers"   # drill files named .TXT
            return (True, "document") if GUIDE.search(b) else (False, "notes and logs")
        if k == "page": return (True, "partslist") if BOMNAME.search(b) or re.search(r"(^|/)i?bom/", rel, re.I) else (False, "web pages")
        if k == "json":
            if DESIGNJSON.search(rel) and not SETTINGS.search("/" + b): return True, "json"
            return (False, "settings and data (.json)") if SETTINGS.search(rel) else (True, "json")
        if k == "panel": return False, PANELS_WAIT if e in (".fpd", ".ai", ".dxf", ".cdr", ".eps") or PANEL.search(rel) else "3D models of parts, cases, drawings"
        if k == "picture": return (True, "picture") if DRAWING.search(rel) else (False, "pictures the table does not link")
        return False, "type of file not needed"
    def needs_lib(s, p):
        """boards, Eagle files and KiCad 6+ schematics carry their own footprints and symbols; a KiCad 4 / 5 schematic does not. It is
        drawn from the -cache.lib beside it, or without one from the .lib files in its folder (d 2026-12-22: collections are not needed)"""
        d = posixpath.dirname(p); n = p.lower()
        if not n.endswith(".lib"): return False
        if s.old is None:
            s.old = {posixpath.dirname(q) for q in s.tree if q.endswith(".sch") and q[:-4] + ".brd" not in s.tree}; s.cache = {posixpath.dirname(q) for q in s.tree if q.lower().endswith("-cache.lib")}
        return d in s.old and (n.endswith(("-cache.lib", "-rescue.lib")) or d not in s.cache)
    def only_copies(s, take, leave, repo):
        """a module whose only schematic, or only board, sits in a folder of copies or old versions keeps those"""
        for d in s.dirs:
            for kind in ((".sch", ".kicad_sch", ".dch"), (".kicad_pcb", ".brd", ".dip")):
                L = [p for p in s.tree if p.lower().endswith(kind) and under(p, d)]
                if L and not any((repo, p) in take for p in L):
                    for p in L:
                        if leave[repo, p][0] in ("automatic copies and hidden files", "old versions, tests, examples"): take[repo, p] = ("design", *leave.pop((repo, p))[1:])

ORDER = ["evidence", "credits", "design", "gerbers", "archive", "library", "partslist", "json", "document", "picture", "referenced", "neighbours", "othermodules"]
WHY = {"evidence": "read for or linked from the table", "credits": "licences and READMEs", "design": "boards, schematics, projects, stripboard drawings", "gerbers": "gerber, drill and placement files",
       "archive": "zips", "library": "symbols an old KiCad schematic cannot be drawn without", "partslist": "BOMs and iBOMs", "json": "possible EasyEDA designs, opened while adding", "document": "PDFs and build guides",
       "picture": "pictures of schematics, layouts, wiring", "referenced": "pictures in READMEs, sheets of schematics", "neighbours": "designs beside a table module: second boards, other versions",
       "othermodules": "designs of modules that are not in the table"}

def references(have, trees, take):
    """files named inside READMEs and schematics that are in the backup"""
    out = {}
    def one(job):
        repo, p, dst = job; d = posixpath.dirname(p); b = RF._read(os.path.join(RF.BACK, dst)) or b""; e = posixpath.splitext(p)[1].lower(); f = []
        if e == ".md": f = re.findall(rb"!\[[^\]]*\]\(<?([^)\s>]+)", b) + re.findall(rb"<img[^>]*?src\s*=\s*[\"']([^\"']+)", b, re.I)
        elif e == ".kicad_sch": f = re.findall(rb'\(property\s+"Sheet ?file"\s+"([^"]+)"', b, re.I)
        else: f = re.findall(rb'^F1\s+"([^"]+\.sch)"', b, re.M)
        for x in f:
            u = urlsplit(x.decode("utf-8", "replace"))
            if u.scheme or u.netloc or not u.path or u.path.startswith("$"): continue
            q = unquote(u.path); q = posixpath.normpath(q.lstrip("/") if q.startswith("/") else posixpath.join(d, q))
            yield repo, q, p
    jobs = [(r, p, x["destination"]) for r, f in have.items() if trees.get(r) for p, x in f.items() if p.lower().endswith((".md", ".kicad_sch", ".sch"))]
    with cf.ThreadPoolExecutor(8) as ex:
        for L in ex.map(lambda j: list(one(j)), jobs):
            for repo, q, p in L:
                if q in trees[repo] and (repo, q) not in take: out[repo, q] = p
    return out

def companion_repos(rows):
    """hardware kept in a repo of its own that a row only names (ForgeSeries-Hardware, git submodules): repo -> pin, row id -> repos.
    Pins come from inventory.tsv; repos named in notes but triaged OUT (firmware only) are not taken"""
    inv = {l["repo"]: l for l in tsv("inventory.tsv")}; out = {l["repo"] for l in tsv("triage.tsv") if l["bucket"] == "OUT"}
    table = {r["repo"] for r in rows}; pins = {}; by = collections.defaultdict(set)
    def add(repo, i):
        if repo in inv and repo not in table and RF._pinned(inv[repo]["head_sha"] or ""): pins[repo] = inv[repo]["head_sha"]; by[i].add(repo)
    for r in rows:
        for u in re.findall(r"github\.com/([\w.-]+/[\w.-]*\w)", r["notes"]):
            if u not in out: add(u, r["id"])
        for x, l in inv.items():
            if l["description"] == "git submodule of " + r["repo"]: add(x, r["id"])
    return pins, by
def settled(p, size, h):
    """contents already opened on an earlier run (they stay in the local store) that turned out not to be a design: False"""
    if p.lower().endswith(".json") or size < 200:
        b = RF._read(os.path.join(RF.STORE or "", "blobs", h[:2], h))
        if b is not None: return wanted(p, b)
    return True
def wanted(p, b):
    """by contents: no Git LFS pointer (a note that the file is stored elsewhere), and a .json only when it is EasyEDA or iBOM data"""
    if is_lfs(b): return False
    if not p.lower().endswith(".json"): return True
    try: d = json.loads(b.decode("utf-8-sig"))
    except ValueError: return False
    return isinstance(d, dict) and ("schematics" in d or "canvas" in d or {"head", "shape"} <= set(d) or {"footprints", "edges"} <= set(d))

def survey():
    if not RF.BACK: sys.exit("the backup is not here: " + RF.BACKUP)
    rows = modules(); bad = results.problems(all_modules(), hand=False)
    if bad: sys.exit(f"STOPPED: the results of the component program don't fit data/modules.tsv ({len(bad)}), so {results.RUN}\n  " + "\n  ".join(bad[:10]))
    pins = {r["repo"]: r["sha"] for r in rows}; more, companions = companion_repos(rows); pins.update(more); have, web = backup()
    with cf.ThreadPoolExecutor(8) as ex: trees = dict(zip(pins, ex.map(lambda k: listing(*k), pins.items())))
    gone = [r for r, t in trees.items() if t is None]
    dirs = collections.defaultdict(set); [dirs[r["repo"]].add(r["module_dir"] or ".") for r in rows]; [dirs[r].add(".") for r in more]
    skipped = collections.defaultdict(set); [skipped[l["repo"]].add(l["module_dir"]) for l in tsv("skips.tsv") if l["module_dir"] not in (None, "", ".")]
    panels = {(l["repo"], l["skip_dir"]) for l in tsv("skip-panels.tsv")}   # folders set aside whose panel files count for a row
    parts = collections.defaultdict(set); [parts[l["repo"]].add(l["module_dir"]) for l in tsv("skips.tsv") if PARTOF.search(l["reason"] or "") and not NOTPART.search(l["reason"]) and l["module_dir"] not in ("", ".")]
    E, W, lost = evidence(rows, trees, companions); take = {}; leave = {}
    for (r, p), i in E.items():
        if not any(under(p, d) for d in dirs[r]): parts[r].add(posixpath.dirname(p))
    for r, t in trees.items():
        if t is None: continue
        o = {d for _, d in scope.moduledirs(r) or () if d not in ("", ".") and not any(under(x, d) for x in dirs[r])} | {d for d in skipped[r] - dirs[r] if (r, d) not in panels}
        R = Repo(r, t, dirs[r], o, parts[r])
        for p, (n, h, mode) in t.items():
            ok, g = R.judge(p, (r, p) in E)
            if ok and mode not in ("100644", "100755"): ok, g = False, "links inside the repo"
            if ok and g != "evidence" and p not in have[r] and not settled(p, n, h): ok, g = False, "opened: not a design"
            (take if ok else leave)[r, p] = (g, n, h, mode)
        R.only_copies(take, leave, r)
    for (r, p), by in references(have, trees, take).items():
        if RF.for_agents(p) or trees[r][p][2] not in ("100644", "100755"): continue
        leave.pop((r, p), None); take[r, p] = ("referenced", *trees[r][p])
    big = {k: v for k, v in take.items() if RF.left_out(*k, v[1])}
    for k, v in big.items(): del take[k]; leave[k] = (TOOBIG, *v[1:])
    miss = {k: v for k, v in take.items() if k[1] not in have[k[0]]}
    webmiss = {u: i for u, i in W.items() if u not in web}
    return dict(rows=rows, pins=pins, have=have, take=take, leave=leave, miss=miss, evidence=E, lost=lost, gone=gone, web=webmiss, trees=trees, big=big)

def show(title, d, order=None):
    c = collections.defaultdict(lambda: [0, 0, set()])
    for (r, p), v in d.items(): a = c[v[0]]; a[0] += 1; a[1] += v[1]; a[2].add(r)
    print(title)
    for g in sorted(c, key=lambda g: order.index(g) if order else -c[g][1]): print(f"  {g:36} {c[g][0]:6} files {c[g][1] / 1e6:9.1f} MB  in {len(c[g][2]):3} repos   {WHY.get(g, '')}")
    print(f"  {'together':36} {len(d):6} files {sum(v[1] for v in d.values()) / 1e6:9.1f} MB")
def write(path, d):
    path = os.path.abspath(path)
    if path.startswith(os.path.dirname(HERE) + os.sep): sys.exit("not inside the repo: it is public")
    with open(path, "w", encoding="utf-8") as f: f.write("group\tbytes\trepo\tpath\n" + "".join(f"{v[0]}\t{v[1]}\t{r}\t{p}\n" for (r, p), v in sorted(d.items(), key=lambda x: (x[1][0], x[0]))))
TOOBIG = "PDFs and pictures over 20 MB"
def name_large(s):
    """says which large files there are, each time: d wants to know about them (2026-12-27)"""
    for (r, p), v in sorted(s.get("big", {}).items()):
        print(f"LEFT OUT, over 20 MB: {v[1] / 1e6:.1f} MB {r}/{p}  ({v[0]})" + ("  It's still in the backup" if p in s["have"].get(r, {}) else ""))
    for (r, p), v in sorted(s["miss"].items()):
        if v[1] > RF.LARGE: print(f"LARGE, will be added: {v[1] / 1e6:.1f} MB {r}/{p}  ({v[0]})")
def remember_large(s):
    """data/large-files.tsv gets each newly found one, for the scripts that don't know the size. People's lines stay as they are"""
    old = RF.large_files(); new = {k: v for k, v in s["big"].items() if old.get(k, {}).get("fingerprint") != v[2]}
    if not new: return
    L = {**{k: [x[c] for c in RF.LARGE_COLS] for k, x in old.items()}, **{k: [*k, v[2], str(v[1]), "", ""] for k, v in new.items()}}
    with open(RF.LARGE_LIST, "w", encoding="utf-8") as f: f.write("".join("\t".join(l) + "\n" for l in [RF.LARGE_COLS] + [L[k] for k in sorted(L)]))
    RF._large.clear(); print(f"data/large-files.tsv: {len(new)} new. Commit it, then {results.RUN}")
def check(s):
    name_large(s)
    m = sorted((r, p, sorted(s["evidence"][r, p])) for (r, p), v in s["miss"].items() if v[0] == "evidence")
    print(f"files the table's answers rest on: {len(s['evidence'])}, missing from the backup: {len(m)}"); [print("  missing:", ",".join(i[:4]), r, p) for r, p, i in m[:20]]
    return not m

def is_lfs(b): return b.startswith(b"version https://git-lfs")
def add(s, groups, approved, again=None):
    """one run at a time. Some files are only known once others are there (pictures in a README, sheets of a schematic): again() looks for
    them after each round, and they are added without asking again unless they are many"""
    import fcntl
    with open(os.path.join(os.path.dirname(RF.BACK), ".adding.lock"), "w") as lock:
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: sys.exit("another run is adding files: nothing done")
        ok = _add_files(s, groups, approved); tried = set(s["miss"])
        for n in range(2, 9) if again else ():
            s = again(); more = {k: v for k, v in s["miss"].items() if v[0] == "referenced" and k not in tried}; mb = sum(v[1] for v in more.values()) / 1e6
            if not more: break
            print(f"round {n}: {len(more)} more files, {mb:.1f} MB, named inside the files just added")
            if len(more) > 500 or mb > 200: print("  that is a lot: not added, ask d"); ok = False; break
            tried |= set(more); ok = _add_files({**s, "miss": more}, ["all"], len(more)) and ok
        else:
            if again: print("still finding more after 8 rounds: run again"); ok = False
    return verify() and ok
def _add_files(s, groups, approved):
    """see the last paragraph at the top. approved = the number of files d said yes to: when the list has grown or shrunk since, stop"""
    B = RF.BACK; MF = os.path.join(B, "ASSET-MANIFEST.json"); norm = lambda d: unicodedata.normalize("NFC", d).casefold()
    todo = {k: v for k, v in s["miss"].items() if "all" in groups or v[0] in groups}; mb = sum(v[1] for v in todo.values())
    for r, p in todo:
        if RF.left_out(r, p, todo[r, p][1]): sys.exit(f"over 20 MB: {r} {p}: nothing done")
    if len(todo) != approved: sys.exit(f"the list has {len(todo)} files now, {approved} were approved: nothing done")
    if shutil.disk_usage(B).free < mb + 5e9: sys.exit("not enough free disk space: nothing done")
    raw = open(MF, "rb").read(); old = manifest(raw); enc = lambda v: (json.dumps(v, ensure_ascii=False, indent=2) + "\n").encode()
    if enc(old) != raw: sys.exit("the manifest is not in the expected format: nothing done")
    # two names that differ only in capitals are one file on this disk, and a file cannot sit where a folder is
    files = {norm(x["destination"]) for x in old}; folders = {"/".join(d.split("/")[:i]) for d in files for i in range(1, d.count("/") + 1)}; clash = []; jobs = []; full = {}
    for (repo, p), (g, n, h, mode) in sorted(todo.items()):
        if RF.for_agents(p): sys.exit(f"addressed to AI agents: {repo} {p}")
        if repo not in full:
            t = RF.tree(repo, s["pins"][repo]); full[repo] = (t.split(b"\n", 1)[0].split()[1].decode(), t)
            have = {x["source_pin"] for x in s["have"].get(repo, {}).values()}
            if have - {full[repo][0]}: print(f"note: {repo} is in the backup at {', '.join(x[:7] for x in have)} and is added at {full[repo][0][:7]}")
        if RF._hash_of(full[repo][1], p) != h: sys.exit(f"GitHub's list and the clone disagree: {repo} {p}")
        d = f"sources/{repo}/{p}"; k = norm(d); up = {"/".join(k.split("/")[:i]) for i in range(1, k.count("/") + 1)}
        if k in files or k in folders or up & files: clash.append(d); continue
        files.add(k); folders |= up; jobs.append((repo, p, g, n, h, mode, d))
    def one(j):
        repo, p, g, n, h, mode, d = j; q = os.path.join(B, d)
        b = RF._read(q)                                             # left by a run that was cut short: used when it is the right file
        if b is None:
            b = RF._on_disk(repo, p, h)[0]
            if b is None: b = RF._download(repo, s["pins"][repo], p)
        if RF.blob_hash(b) != h: raise RF.Failed(f"{repo} {p}: does not match the maker's hash")
        if not wanted(p, b): RF._add(os.path.join(RF.STORE, "blobs", h[:2], h), b); return None   # remembered, see settled()
        if not os.path.lexists(q):
            os.makedirs(os.path.dirname(q), exist_ok=True); tmp = f"{os.path.dirname(q)}/.adding-{os.getpid()}-{h[:12]}-{hashlib.sha1(p.encode()).hexdigest()[:8]}"
            with open(tmp, "xb") as f: f.write(b)
            os.chmod(tmp, 0o755 if mode == "100755" else 0o644)
            try: os.link(tmp, q)
            finally: os.unlink(tmp)
        return {"source_repo": repo, "source_pin": full[repo][0], "source_path": p, "destination": d, "source_git_blob": h, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "mode": mode, "reasons": ["rule:" + g]}
    new = []; failed = []; no = 0; t0 = time.time()
    with cf.ThreadPoolExecutor(8) as ex:
        F = {ex.submit(one, j): j for j in jobs}
        for i, f in enumerate(cf.as_completed(F), 1):
            try: x = f.result(); no += x is None; new += [x] if x else []
            except (RF.Failed, RF.Missing) as e: failed.append(str(e))
            if i % 500 == 0: print(f"  {i} of {len(jobs)}, {time.time() - t0:.0f} s", flush=True)
    new.sort(key=lambda x: x["destination"])
    if open(MF, "rb").read() != raw: sys.exit("the manifest changed meanwhile: files are in place, the manifest is not. Run again")
    if new:
        shutil.copyfile(MF, os.path.join(os.path.dirname(B), time.strftime("ASSET-MANIFEST.before-%Y-%m-%d-%H%M%S.json")))
        tmp = os.path.join(B, f".ASSET-MANIFEST.{os.getpid()}.tmp")
        with open(tmp, "xb") as f: f.write(enc(old + new))
        os.replace(tmp, MF)
    print(f"added {len(new)} files, {sum(x['bytes'] for x in new) / 1e6:.1f} MB; opened and not a design: {no}; not fetched: {len(failed)}; same name on this disk: {len(clash)}", *failed[:10], *clash[:10], sep="\n  ")
    return not failed
def verify():
    """every manifest entry against its file, and every file against the manifest"""
    B = RF.BACK; M = manifest(); norm = lambda d: unicodedata.normalize("NFC", d).casefold()
    def one(x):
        b = RF._read(os.path.join(B, x["destination"]))
        return b is not None and len(b) == x["bytes"] and hashlib.sha256(b).hexdigest() == x["sha256"] and x.get("source_git_blob") in (None, RF.blob_hash(b))
    with cf.ThreadPoolExecutor(8) as ex: bad = [x["destination"] for x, ok in zip(M, ex.map(one, M)) if not ok]
    names = {norm(x["destination"]) for x in M}
    stray = [p for top in ("sources", "external") for d, _, f in os.walk(os.path.join(B, top)) for n in f for p in [os.path.relpath(os.path.join(d, n), B)] if n != ".DS_Store" and norm(p) not in names]
    print(f"backup: {len(M)} entries, {len(bad)} that do not match their file, {len(stray)} files without an entry", *bad[:5], *stray[:5], sep="\n  "); return not bad and not stray

def brief():
    """for generate.py: a reminder of one line, or None. It never stops anything (d 2026-12-22: there can be good reasons not to wait for the
    backup, such as a full disk), but a backup that can't be checked is said out loud, not passed over"""
    try: return _brief()
    except (Exception, SystemExit) as e:
        return "WARNING: " + " ".join((str(e) if isinstance(e, Damaged) else f"the private backup could not be checked: {type(e).__name__}: {e}").split())
def _brief():
    """how many of the files the answers rest on are missing, by the saved lists in data/trees/. No network, a few seconds"""
    if not RF.BACK:
        if os.path.isdir(RF.BACKUP) and not os.environ.get("EURORACK_BACKUP"): raise Damaged(f"the private backup's file list is gone: {os.path.join(RF.BACKUP, 'ASSET-MANIFEST.json')}")
        return None
    have, _ = backup(); rows = modules(); more, companions = companion_repos(rows)
    trees = {r: dict.fromkeys(map(scope._s, scope._tree(r) or ())) or None for r in {x["repo"] for x in rows} | set(more)}
    n = sum(p not in have[r] and not RF.for_agents(p) and not RF.left_out(r, p) for r, p in evidence(rows, trees, companions)[0]); no = sorted(r for r in trees if trees[r] is None); out = []
    if n: out.append(f"note: {n} files the table's answers rest on are not in the private backup: python3 data/backup_files.py")
    if no: out.append(f"WARNING: {len(no)} repos could not be checked against the private backup, no file list in data/trees/: {', '.join(no[:3])}{' ...' if len(no) > 3 else ''}")
    return "; ".join(out) or None

def main(a):
    if a[:1] == ["--verify"]: return 0 if verify() else 1
    s = survey(); remember_large(s)
    if a[:1] == ["--check"]: return 0 if check(s) else 1
    if a[:1] == ["--add"]:
        if len(a) < 3 or not a[-1].isdigit() or set(a[1:-1]) - set(ORDER) - {"all"}: sys.exit("--add GROUP ... NUMBER, groups: all " + " ".join(ORDER))
        ok = add(s, a[1:-1], int(a[-1]), survey); return 0 if check(survey()) and ok else 1
    if a[:1] == ["--left-out"]: write(a[1], {k: v for k, v in s["leave"].items() if k[1] not in s["have"][k[0]]})
    if a[:1] == ["--list"]: write(a[1], s["miss"])
    show("MISSING from the backup, by the rule:", s["miss"], ORDER)
    show("LEFT OUT by the rule (and not in the backup):", {k: v for k, v in s["leave"].items() if k[1] not in s["have"][k[0]]})
    check(s); print(f"free disk space: {shutil.disk_usage(RF.BACK).free / 1e9:.0f} GB")
    if s["gone"]: print("gone from GitHub, only what the backup already holds:", ", ".join(s["gone"]))
    if s["web"]: print(f"photos and schematics on other websites, not in the backup: {len(s['web'])}", *list(s["web"])[:5])
    if s["lost"]: print(f"names in the table that match no file of the repo: {len(s['lost'])}", *s["lost"][:5], sep="\n  ")
    return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
