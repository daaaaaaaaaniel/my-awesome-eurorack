#!/usr/bin/env python3
"""Which files the values in `layout` and `schematic?` rest on: the columns layout_basis and schematic_basis of data/modules.tsv.

  python3 data/file_evidence.py            say whose evidence is missing or out of date, and which values don't fit the files. Changes nothing
  python3 data/file_evidence.py --write    write it. Only the part that begins with 'Files: ' belongs to this script

generate.py does this by itself in every run, also with --table-only, so nobody has to think of it (d 2026-12-28: 'I want the updated
programs to aim for minimal agent reliance'). It takes the files from the component program (module-documents.tsv): which boards, gerbers and schematics
belong to a module, and which of them are older versions. So the evidence can't contradict the THT/SMD answer. It reads no file of a
maker and downloads nothing.

A cell can have two parts, separated by ' | ': a sentence that somebody wrote ('The photo X shows the module built on perfboard.'),
and after it 'Files: ...' from here. If the sentence already names all the files, there is no second part.
If a value doesn't fit the files, nothing is written about it. find() returns these cases, and generate.py puts them into
data/to-look-at.tsv. A blank `layout` only gets 'no board file and no gerbers' if that is certain: no such file, no archive and no file
of a type that this script doesn't know. Otherwise the sentence names the files that leave it open.
`designspark` (d 2026-12-28: '`designspark` seems ok') is for boards made with DesignSpark PCB (.pcb). The component program doesn't list these
files, so they are taken from the saved list of files (p324). Other programs also save .pcb files, so nothing writes the word by itself: the maker has to name the program."""
import csv, os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import component_results as results, layouts
csv.field_size_limit(10**9)
MARK, SEP, MOST = "Files: ", " | ", 8
# a word of the column `layout` -> how the evidence calls it, and the files that it can rest on
FORMATS = (("kicad", "KiCad", r"\.kicad_(pcb|sch)$"), ("eagle", "Eagle", r"\.(brd|sch)$"), ("easyeda", "EasyEDA", r"\.(json|epro)$"),
           ("diptrace", "DipTrace", r"\.(dip|dch)$"), ("fritzing", "Fritzing", r"\.fzz?$"),
           ("designspark", "DesignSpark PCB", r"\.pcb$"))
DRAWN = ("stripboard", "protoboard", "breadboard")
OURS = re.compile(r"Files: |The maker's files for this module include no board file|No (?:board|schematic) file |The board files? .* no components\.$")      # what this script writes
NO_LAYOUT = "The maker's files for this module include no board file and no gerbers."
# Types of files that can't be a circuit board. If a module without a layout has any other type, nothing is written
HARMLESS = set("md txt pdf png jpg jpeg gif svg webp bmp tif tiff psd ai heic mov mp4 wav mp3 csv tsv xls xlsx ods numbers doc docx odt rtf html htm css js ts jsx tsx vue "
               "c cc cpp cxx h hh hpp ino py pyc sh bat ps1 rb rs go java lua pd maxpat hex bin elf uf2 dfu map ld lds s asm mk cmake make toml yml yaml ini cfg conf lock "
               "stl step stp scad f3d fcstd 3mf obj blend dxf fpd gitignore gitattributes gitmodules gitkeep editorconfig clang-format license "
               "kicad_sch kicad_pro kicad_prl kicad_mod kicad_sym lib dcm pretty pro sch net wrl ino~ woff woff2 ttf otf ico xml log patch diff bib tex sty".split())

def files_of(module, trees={}):
    repo, d = module["repo"], module["module_dir"]
    if repo not in trees:
        p = os.path.join(HERE, "trees", repo.replace("/", "_") + ".txt")
        trees[repo] = open(p, encoding="utf-8", errors="surrogateescape").read().splitlines() if os.path.exists(p) else None
    T = trees[repo]
    return None if T is None else [f for f in T if d in ("", ".") or f.startswith(d.rstrip("/") + "/") or f == d]

def name(d, module):
    """the file as visitors see it: with its repo if it isn't the module's"""
    return d["document"] if d["local_repo"] == module["repo"] else f"{d['document']} (repo {d['local_repo']})"
def listed(L): return ", ".join(L[:MOST]) + (f" and {len(L) - MOST} more" if len(L) > MOST else "")
def once(L): return list(dict.fromkeys(L))
def with_older(L, D, module, rx, kinds):
    old = once(name(d, module) for d in D if d["kind"] in kinds and d["why"] == "old version" and re.search(rx, d["document"].split("!")[-1], re.I))
    return listed(L) + (f" (older version: {listed(old)})" if old else "")

def layout(module, D):
    """(evidence, what doesn't fit) for the column `layout`"""
    value = module["layout"].lower(); used = [d for d in D if d["used"] != "no" or d["why"].startswith("same board as")]      # the same board in another format
    if not value:
        got = [d for d in used if d["kind"] in ("board", "gerbers", "layout drawing")]
        if got: return "", f"layout is blank, but there is {listed(once(name(d, module) for d in got))}"
        F = files_of(module)
        empty = once(name(d, module) for d in D if d["kind"] == "board" and d["why"] == "no components")
        if empty and all(d["why"] in ("no components", "backup", "identical copy") for d in D if d["kind"] in ("board", "gerbers", "archive")):
            return f"The board file{'s' * (len(empty) > 1)} {listed(empty)} {'have' if len(empty) > 1 else 'has'} no components.", ""
        if not F: return "", ""
        open_ = once([name(d, module) for d in D if d["kind"] in ("board", "gerbers", "archive")] + [f for f in F if (os.path.splitext(f)[1].lower().lstrip(".") or "license") not in HARMLESS])
        return (f"No board file or gerbers were found for this module. It isn't clear whether these files belong to it or contain a board: {listed(open_)}" if open_ else NO_LAYOUT), ""
    out, wrong = [], []
    for word, label, rx in FORMATS:
        if word not in value: continue
        def of(kind, word=word, rx=rx):
            L = [d for d in used if d["kind"] in kind and re.search(rx, d["document"].split("!")[-1], re.I)]
            return once(name(d, module) for d in L)
        if word == "kicad" and not of(("board", "schematic")):      # KiCad once called its files .brd and .sch too, like Eagle
            old = [d for d in used if d["kind"] == "board" and d["document"].endswith(".brd")]
            if all("PCBNEW" in d["reason"] for d in old) and "eagle" not in value: label, rx = "KiCad (old file format)", r"\.(brd|sch)$"
        boards = of(("board",), rx=rx) or (of(("unknown",)) if word in ("diptrace", "fritzing", "easyeda") else [])
        if word == "designspark": boards = [f for f in files_of(module) or [] if re.search(rx, f, re.I)]
        if boards: out.append(f"{label} {with_older(boards, D, module, rx, ('board',))}")
        elif (s := of(("schematic",), rx=rx)): out.append(f"{label} {listed(s)} (only the schematic)")
        else: wrong.append(label)
    if "gerbers" in value:
        g = once(name(d, module) for d in used if d["kind"] == "gerbers")
        if g: out.append("gerbers " + with_older(g, D, module, "", ("gerbers",)))
        else: wrong.append("gerbers"); panel = any(d["kind"] == "gerbers" and d["why"] == "front panel" for d in D)
    drawn = [w for w in DRAWN if w in value]
    if drawn:
        found = layouts.found(files_of(module) or [], module["module_dir"], lambda p: None)
        for w in drawn:
            if found.get(w): out.append(f"{w} {listed(found[w])}")
            else: wrong.append(w)
    why = "the only gerbers are for a front panel" if wrong == ["gerbers"] and panel else "the component program found no such file"
    return "; ".join(out), f"layout says {', '.join(wrong)}, but {why}" if wrong else ""

PICTURE = re.compile(r"\.(pdf|png|jpe?g|svg|gif|bmp|webp|tiff?)$", re.I)
def schematic_link_problem(module):
    """why `schematic?` must not hold this link, or "". A link has to lead to a PDF or a picture, because a visitor can't open a design file
    without the maker's program. For a schematic in a KiCad, Eagle, EasyEDA or DipTrace file or in a zip, the value is x, and
    schematic_basis names the file (rule in CLAUDE.md; 14 modules had such links until 2026-12-28)"""
    v = module["schematic"]
    if v in ("", "x", "n/a"): return ""
    if v == module["link"] and module["sha"].startswith("sha256:") and "/blob/" not in v: return ""      # a row from a web page: the page can show the schematic itself
    return "" if PICTURE.search(re.split(r"[?#]", v)[0]) else f"schematic {v!r} doesn't lead to a PDF or a picture. If the schematic is only in a design file or a zip, write x"

def schematic(module, D):
    """(evidence, what doesn't fit) for the column `schematic?`"""
    L = once(name(d, module) for d in D if d["kind"] == "schematic" and d["used"] != "no")
    if module["schematic"] == "x": return (listed(L), "") if L else ("", "schematic? says x, but the component program found no schematic")
    if not module["schematic"] and L: return "", f"schematic? is blank, but there is {listed(L)}"
    if not module["schematic"] and (F := files_of(module)):
        pdfs = [f for f in F if f.lower().endswith(".pdf")]
        return "No schematic file was found for this module." + (f" It isn't clear whether one of these PDFs shows the schematic: {listed(pdfs)}" if pdfs else ""), ""
    return "", ""

def split(cell):
    """(what somebody wrote, the part of this script)"""
    if OURS.match(cell): return "", cell
    a, m, b = cell.partition(SEP + MARK)
    return a, m[len(SEP):] + b
def join(own, evidence):
    if not evidence: return own
    if OURS.match(evidence): return own or evidence
    names = re.sub(r" \((?:older version: .*?|only the schematic|repo [^)]*|old file format)\)", "", evidence)
    names = [re.sub(r"^(?:KiCad|Eagle|EasyEDA|DipTrace|Fritzing|DesignSpark PCB|gerbers|stripboard|protoboard|breadboard) ", "", n) for n in re.split(r"; |, ", names)]
    if own and all(os.path.basename(n.split("!")[-1]) in own for n in names): return own
    return SEP.join(filter(None, (own, MARK + evidence)))

def find(modules, documents=None):
    """(new cells: {(module, column): text}, what doesn't fit: [(module, column, sentence)]).
    What somebody wrote about a value counts as its evidence, so then nothing 'doesn't fit'"""
    documents = results.documents() if documents is None else documents; new, wrong = {}, []
    for m in modules:
        if m["sha"].startswith("sha256:"): continue           # a web page: its evidence is written by hand
        for column, rule in (("layout_basis", layout), ("schematic_basis", schematic)):
            own, _ = split(m[column]); evidence, bad = rule(m, documents.get(m["id"], [])); cell = join(own, evidence)
            if cell != m[column]: new[m["id"], column] = cell
            if bad and not own: wrong.append((m["id"], column, bad))
    return new, wrong

def update(write=True, path=os.path.join(HERE, "modules.tsv")):
    """bring the two columns of modules.tsv up to date. Returns the same as find()"""
    with open(path, encoding="utf-8", newline="") as f: r = csv.DictReader(f, delimiter="\t"); cols = r.fieldnames; M = list(r)
    new, wrong = find(M)
    if write and new:
        for m in M:
            for c in ("layout_basis", "schematic_basis"): m[c] = new.get((m["id"], c), m[c])
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=HERE, delete=False) as f:
            w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n"); w.writeheader(); w.writerows(M)
        os.chmod(f.name, 0o644); os.replace(f.name, path)
    return new, wrong

def main(a):
    if a not in ([], ["--write"]): sys.exit(__doc__)
    new, wrong = update(write=bool(a))
    if not a:
        for (i, c), t in list(new.items())[:20]: print(f"{i} {c}: {t or 'nothing'}")
    print(f"{len(new)} cells {'written' if a else 'missing or out of date'}, {len(wrong)} values that don't fit the files")
if __name__ == "__main__": main(sys.argv[1:])
