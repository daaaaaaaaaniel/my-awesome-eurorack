#!/usr/bin/env python3
"""Where a designer seems to give a module's BOM other than as a BOM file in the module's folder (d 2026-12-22, issue 22).

  docker/run.sh python3 data/find_boms.py [--ids=p1,p2]   (pdftotext reads the PDFs; it is only in the container)
     default: every module without a BOM (bom not 'y' and no designer's BOM in bom-links.tsv)

One line per place: id, module, 'file:line text' or 'file'. A place is only where to LOOK: open it, see that it is a parts list
and for this module, and only then add it to data/bom-links.tsv. Nothing is linked by this script.
Searched are the files in the module's folder, in every folder above it, and anywhere else in the repo when the path names
the module or the repo holds only this one:
  READMEs, other text files with a telling name, PDFs       lines that are a BOM heading, a parts table's header or a link to a BOM
  tables and spreadsheets                                   the same: makers name a BOM after its board (clkdiv2.csv, p311)
  BOM files and build guides                                by name: the BOM may be a picture, or a file type not read here
Not seen, so look yourself: the repo's releases, wiki and other branches, the maker's website, pictures"""
import csv, functools, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); import readme_links, repofile, scope, sheets

# v20: HTML inside a bom/ or ibom/ folder is a BOM whatever its name (iBOM writes bom/<board>.html); so are tables (p30)
BOMDIR = re.compile(r"(^|/)i?bom/[^/]+\.(html?|csv|tsv|xlsx?|ods|numbers|txt|md|pdf)$", re.I)
# d 2026-09-26 16:32: also "bill of materials" spelled out (EuroPi: bill_of_materials.md) and singular "part list"
BOMF = re.compile(r"(bom|parts?[ _-]?list|bill[ _-]?of[ _-]?materials?|stückliste)[^/]*\.(csv|tsv|txt|md|xlsx?|ods|numbers|pdf|html?)$|ibom[^/]*\.html?$|[^/]\.bom$", re.I)
GUIDE = re.compile(r"(build|instruction|assembl|how[-_ ]?to)[^/]*\.(pdf|docx?|odt|html?)$", re.I)
TEXT = re.compile(r"((^|/)(readme|index|parts)|build|assembl|instruc|bom)[^/]*\.(md|markdown|txt|rst|adoc|org|rmd|tex|ml)$|(^|/)readme$", re.I)   # .ml: a mistyped .md (p354)
READ = re.compile(r"\.(pdf|csv|tsv|xlsx?|ods)$", re.I)
NONAME = re.compile(r"pdfs?$|hardware_design$|(v|rev|version)?[ ._-]*\d*[\d._-]*[a-z]?$", re.I)   # folders that say nothing: a file type, a version (p573 p499 p621)
SKIP = re.compile(r"(^|/)(libs?|librar(y|ies)|node_modules|firmware|software|\.github)/|cmake|data ?sheet", re.I)
NAME = r"(b\.?o\.?m\.?s?|bill of materials?|parts?[ -]?list|components? list|list of (parts|components))"
HEADING = re.compile(rf"^\W*([\w!]+ ){{0,4}}{NAME}\b.{{0,25}}$|^\W*(parts|components)\W*$|^.{{0,9}}you( wi|['’])ll need\b.{{0,30}}$", re.I)
LINK = re.compile(rf"\[[^\]]*\b{NAME}\b[^\]]*\]\(|docs\.google\.com/spreadsheets|" + readme_links.CART.pattern, re.I)
QTY, PART = re.compile(r"\b(qty|quantity|amount|q)\b", re.I), re.compile(r"\b(parts?|values?|components?|ref\w*|designators?)\b", re.I)
JLC = re.compile(r"\bcomment\W+designators?\W+footprint", re.I)   # JLCPCB's table has no quantity (p851)

def is_bom_line(line):
    if HEADING.search(line) or LINK.search(line): return True
    return len(line.split()) < 15 and (QTY.search(line) and PART.search(line) or JLC.search(line))   # a table's header

@functools.cache   # a collection's top folder is searched for each of its modules
def lines_of(repo, sha, path):
    data = repofile.get_or_none(repo, sha, path) or b""
    if sheets.EXT.search(path) and data:
        try: return [" | ".join(c for c in row if c) for row in sheets.rows(path, data)]
        except sheets.Unreadable as e: print(f"unreadable: {repo} {e}", file=sys.stderr); return []
    if path.lower().endswith(".pdf") and data:
        if not shutil.which("pdftotext"): sys.exit("find_boms.py: pdftotext is missing, so PDFs cannot be read. Use docker/run.sh")
        data = subprocess.run(["pdftotext", "-layout", "-", "-"], input=data, capture_output=True).stdout
    return [l.strip() for l in data.decode("utf-8", "replace").splitlines()]

def plain(s): return re.sub(r"[^a-z0-9]", "", s.lower())

def names_of(module_dir, module_name):
    """the module's name and that of its folder: a new module's name is often only its README's title (p512 '0HP_Modular')"""
    folders = [f for f in module_dir.split("/") if not NONAME.match(f) and scope._norm(f.encode()) not in scope.PART | scope.CONT]
    return {n for n in map(plain, [re.sub(r"\(.*?\)", "", module_name)] + folders[-1:]) if len(n) > 3}

def places(repo, module_dir, module_name, elsewhere=False):
    """the files to search, as paths; elsewhere: only those whose path names the module, near or not"""
    own = "" if module_dir in ("", ".") or len(scope.moduledirs(repo) or []) < 2 else module_dir + "/"   # a repo of one module: all of it
    names = names_of(module_dir, module_name)
    for f in tree(repo):
        folder = f[:f.rfind("/") + 1]
        near = own.startswith(folder) or folder.startswith(own)
        if (near and not elsewhere or any(n in plain(f) for n in names)) and not SKIP.search(f) and not repofile.for_agents(f): yield f

def tree(repo):
    with open(os.path.join(HERE, "trees", repo.replace("/", "_") + ".txt"), encoding="utf-8") as fh: return fh.read().splitlines()

def find(repo, sha, module_dir, module_name):
    """['README.md:9 ## BOM', 'docs/Build Guide.pdf', ...]"""
    out = []
    for f in places(repo, module_dir, module_name):
        if BOMF.search(f) or BOMDIR.search(f) or GUIDE.search(f): out.append(f)
        elif TEXT.search(f) or READ.search(f):
            out += [f"{f}:{n} {l[:70]}" for n, l in enumerate(lines_of(repo, sha, f), 1) if is_bom_line(l)][:3]
    return out

def main():
    csv.field_size_limit(10**9)
    with open(os.path.join(HERE, "modules.tsv"), encoding="utf-8", newline="") as fh: rows = list(csv.DictReader(fh, delimiter="\t"))
    with open(os.path.join(HERE, "bom-links.tsv"), encoding="utf-8") as fh: links = [l.split("\t") for l in fh if l.count("\t") > 2]
    linked = {f[0] for f in links if not f[2].startswith("generated from")}
    ids = {i for a in sys.argv[1:] if a.startswith("--ids=") for i in a[6:].split(",")}
    rows = [r for r in rows if (r["id"] in ids if ids else r["bom"] != "y" and r["id"] not in linked)]
    rows = [r for r in rows if not r["sha"].startswith("sha256:")]   # a web page has no repo to search
    hits = 0
    for r in rows:
        found = find(r["repo"], r["sha"], r["module_dir"], r["module_name"]); hits += bool(found)
        for p in found: print(f"{r['id']}\t{r['module_name']}\t{p}")
    print(f"{hits} of {len(rows)} modules have a place to look", file=sys.stderr)

if __name__ == "__main__": main()
