#!/usr/bin/env python3
"""Which files belong to ONE module of a repo, from its saved tree. The single place scoping is decided: components.sh,
extract.sh and every Python script use it, so a collection's modules never pool their files into one verdict.
(modulefiles.sh and moduledirs.sh call this file; it replaces their awk versions of before 2026-12-22, output unchanged, so
that a script can ask for 1,100 rows without starting 1,100 processes.)

  modulefiles(repo, module_dir) -> (resolved dir, [paths]); (None, []) when there is no saved tree
    module_dir given (not "."): files under module_dir/.
    "." or "": the ROOT module = files NOT under any other detected module dir. If the root holds no design files and exactly
      one other module dir exists, the module lives in that subfolder (Fihdi/MiniDrumkit -> MiniDrumkit2) and the scope resolves to it.
  moduledirs(repo) -> [(files, dir)], most files first; None when there is no saved tree
    Module directory = path prefix after skipping generic CONTAINER dirs at the top and stopping before the first PART-like
    dir (Gerber, Panel, BOM, Electronics...). Handles nested taxonomies (CATs) and single-module repos with internal folders."""
import os, re, sys
TREES = os.environ.get("TREES") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "trees")
DESIGN = re.compile(rb"\.(kicad_pcb|kicad_sch|kicad_pro|brd|sch|schdoc|pcbdoc|fzz)$|/gerber|\.(gbr|gtl|gbl|drl)$|bom[^/]*\.(csv|xlsx|xls|md|txt)$|schematic[^/]*\.pdf$", re.I)
HW = re.compile(rb"\.(kicad_pcb|kicad_sch|kicad_pro|brd|sch|schdoc|pcbdoc|fzz|diy|dip|pcb)$|/gerber|\.(gbr|gtl|gbl|drl)$|bom[^/]*\.(csv|xlsx|xls|md|txt)$|schematic[^/]*\.pdf$", re.I)
CONT = set(b"modules|module|eurorack|projects|project|hardware|hw|designs|design|synth|synths|boards|src".split(b"|"))
PART = set(b"gerber|gerbers|gerber files|gerberfiles|panel|panels|front panel|frontpanel|back panel|bom|boms|bom files|main board|mainboard|board|boards|doc|docs|documentation|image|images|img|photo|photos|pictures|firmware|code|software|sch|schematic|schematics|pcb|pcbs|electronics|main|mount|front|control|cad|kicad|eagle|easyeda|production|production files|fab|output|outputs|plots|3d|stl|bin|build|assets|lib|libs|symbols|footprints|datasheet|datasheets|test|tests|panels and boards|tayda|manual|guide|guides|assembly".split(b"|"))
# part-like: listed name, any name containing "gerber" (noodle-gerbers), or a generic "<x> files"
# (design files, eagle files; NOT "2HPico KiCad design files", which names a variant). v3 (2026-09-26): "src" is a container, not a part (spielhuus/elektrophon keeps modules in src/).
FILES = re.compile(rb"^(design|kicad|kicad design|eagle|pcb|panel|source|fabrication|jlcpcb fabrication|assembly|jlcpcb assembly|cad|project|schematic)s? files$")
def _norm(s):
    s = re.sub(rb"^[0-9]+[ _.-]*", b"", s.lower())
    return re.sub(rb"^ +| +$", b"", re.sub(rb"[ _-]+", b" ", s))
def _ispart(s):
    n = _norm(s); return n in PART or b"gerber" in n or bool(FILES.match(n))
_T = {}; _D = {}
def _tree(repo):
    """the saved tree's lines as bytes (paths need not be valid UTF-8); None when missing or empty"""
    if repo not in _T:
        p = os.path.join(TREES, repo.replace("/", "_") + ".txt")
        try: b = open(p, "rb").read()
        except FileNotFoundError: b = b""
        _T[repo] = b.removesuffix(b"\n").split(b"\n") if b else None
    return _T[repo]
def _dir(path):
    f = path.split(b"/"); nf = len(f)
    if nf == 1: return b"."
    i = 0
    while i < nf - 1 and _norm(f[i]) in CONT: i += 1        # skip generic top wrappers
    j = i
    while j < nf - 1 and not _ispart(f[j]): j += 1
    return b"/".join(f[:j]) if j > i else b"."              # "." when the first real segment is already part-like
def _dirs(repo):
    if repo not in _D:
        t = _tree(repo)
        if t is None: _D[repo] = None
        else:
            n = {}
            for p in t:
                if DESIGN.search(p): d = _dir(p); n[d] = n.get(d, 0) + 1
            _D[repo] = sorted(((c, d) for d, c in n.items()), reverse=True)
    return _D[repo]
def _files(repo, want):
    t = _tree(repo)
    if t is None: return None, []
    others = [d for _, d in _dirs(repo) if d != b"."]
    def under(w):
        if w == b".":                                       # root module: exclude every other module's subtree
            o = tuple(d + b"/" for d in others); return [p for p in t if not p.startswith(o)]
        return [p for p in t if p.startswith(w + b"/")]
    want = want or b"."; f = under(want)
    if want == b"." and len(others) == 1 and not any(HW.search(p) for p in f): want = others[0]; f = under(want)
    return want, [p for p in f if p]
_s = lambda b: b.decode("utf-8", "replace")
def moduledirs(repo): return None if _dirs(repo) is None else [(n, _s(d)) for n, d in _dirs(repo)]
def modulefiles(repo, module_dir="."):
    w, f = _files(repo, (module_dir or ".").encode("utf-8", "surrogateescape"))
    return (None if w is None else _s(w)), [_s(p) for p in f]
if __name__ == "__main__":
    out = sys.stdout.buffer; a = sys.argv[1:]
    if a[:1] == ["--dirs"]:
        if _dirs(a[1]) is None: out.write(b"NO_TREE\n"); sys.exit(1)
        out.writelines(b"%4d %s\n" % x for x in _dirs(a[1]))
    else:
        w, f = _files(a[0], os.fsencode(a[1]) if len(a) > 1 else b".")
        if w is None: print(f"modulefiles.sh: no tree for {a[0]}", file=sys.stderr); sys.exit(1)
        out.write(b"SCOPE\t" + w + b"\n"); out.writelines(p + b"\n" for p in f)
