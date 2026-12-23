#!/usr/bin/env python3
"""BOMs generated from Eagle and EasyEDA files (d, 2026-12-22), for rows whose repo ships no BOM file. derive_bom.py does
the same for KiCad and writes the lists of both, so they have one format.

  python3 data/derive_board_bom.py [--ids=p1,p2]
  writes data/derived-boms/<id>.tsv and the row's lines in data/bom-links.tsv (it owns only the lines of its four KINDS),
  and prints per row: parts and lines, the check against the detector's count, the check against the schematic.

Files: exactly those the row's comp_basis names as counted. Every board is listed apart.
Wire pads: a jack, pot, switch or LED that is wired in has only pads on the board. They are listed after the board's parts, as the
file names them, and counted apart: the file doesn't say which part belongs there, and some only lead to another board, whose
parts are in the list already (p855, p857) (d 2026-12-22: 'connected by wires instead of PCB mounting').
Not parts: other footprints with no pad or one pad (test pads, logos, holes), fiducials, solder jumpers, frames, board
outlines. The test is narrower than part_class.py's 'notpart', which also drops some real parts (issue #4); each
part the list has and the detector doesn't count is printed. Panel parts stay in: a builder orders them too.
Values are the file's own. A value it does not give stays blank, and the row's link line says how many are missing.
Check: an Eagle board against its .sch, an EasyEDA board against the schematic JSON in the row's folder: references, values,
packages. A connector with the same package but another name is no conflict, as the name is often its function ('OH Trigger IN');
both names go in the link line, because now and then a name could mean another part (d 2026-12-22).
Where they differ, a second list <id>-schematic.tsv is made and both link lines start with the same WARNING."""
import collections, io, itertools, os, pathlib, re, sys, zipfile
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import derive_bom as DB, part_class as PC, part_observations as PO, scope as SC

LINKS = os.path.join(DB.HERE, "bom-links.tsv")
URL = "https://github.com/daaaaaaaaaniel/my-awesome-eurorack/blob/claude/work-handoff-chat-i8tz65/data/derived-boms/"
KINDS = [f"generated from {tool} {file}" for tool in ("Eagle", "EasyEDA") for file in ("board", "schematic")]
RULING = "(d 2026-12-22: 'this should be fixed')"
# beside the parts table's own names: solder jumpers (p919 p922; PAD-JUMPER p256), a bare board with M3 holes (p198), and
# the footprint EasyEDA calls NONE (p116 p117 p118)
NOTPART = re.compile(PO.NOTPART.pattern + r"|[:_]SJ[-_]?\d|PAD-JUMPER|:PCB-\d+M3|^NONE$", re.I)
WIREPAD = re.compile(r"wire_?pad", re.I)
TESTPOINT = re.compile(r"^TP\d|_TP$")
CONNECTOR = re.compile(r"jack|socket|connector", re.I)
# conflicts between board and schematic that were looked into: what a builder should know, shown in the warning
SETTLED = {"p509": "the board is the current version (uploaded 2018-05-04, and that day's firmware uses the board's pins); the schematic "
                   "is older (2018-04-07)"}
NOFIELD = re.compile(r"^(spice.*|popularity|tp_signal_name)$", re.I)   # say nothing about the part to buy (p350 p855 p932)

def base(path): return re.split(r"[/!]", path)[-1]
def folder(path): return path.rpartition("/")[0]

# ---------- parts ----------
def is_wirepad(p):
    """one drilled pad (p303), Eagle's own library 'wirepad' (p315), or so named by its value, else its device (p857)"""
    if TESTPOINT.search(p["ref"]) or NOTPART.search(p["footprint"]): return False
    return ((p["mount"], p["pads"]) == ("tht", "1") or p["footprint"].startswith("wirepad:")
            or bool(WIREPAD.search(p["value"] or p.get("device", ""))))

def is_part(p, has_pads=True):
    """has_pads=False: an EasyEDA schematic holds no pads, so they cannot decide there"""
    if not p["footprint"] or NOTPART.search(p["footprint"]) or is_wirepad(p): return False
    return not has_pads or bool(p["mount"]) and p["pads"] != "1"

def has_value(p): return bool((p["value"] or "").strip())

def for_list(p):
    """a part as derive_bom.write_list takes it"""
    fields = {k: v.strip() for k, v in p["fields"].items() if not NOFIELD.match(k) and v.strip().lower() not in PO.BLANK}
    value = p["value"] or (p.get("device", "") if is_wirepad(p) else "")
    return p["ref"], value.strip(), p["footprint"], fields

# ---------- files ----------
def read_file(repo, sha, path):
    """a file of the repo, or one inside a zip ('a.zip!b.json')"""
    path, *members = path.split("!")
    data = PO.fetch_bytes(repo, sha, path)
    if data is None: raise RuntimeError(f"cannot read {path} of {repo}")
    for m in members: data = zipfile.ZipFile(io.BytesIO(data)).read(m)
    return data

def counted_files(r, scope):
    """the files comp_basis says were counted, as paths; stops when a name does not lead to exactly one file"""
    m = re.search(r"\(files=\d+: (.*?)\): smd=", r["comp_basis"])
    if not m: raise LookupError("its comp_basis names no counted file")
    out = []
    for name in m.group(1).split(", "):
        path, bang, member = name.partition("!")
        hits = [f for f in scope if f == path or f.endswith("/" + path)]
        if len(hits) != 1: raise LookupError(f"{name}: found {len(hits)} times")
        out.append(hits[0] + bang + member)
    return out

def eagle_packages(root):
    """(library, deviceset, device) -> package, and (library, package) -> (mount, number of pads)"""
    package_of, pads_of = {}, {}
    for lib in root.iter("library"):
        library = lib.get("name", "")
        for pk in lib.iter("package"):
            smd, tht = len(pk.findall("smd")), len(pk.findall("pad"))
            pads_of[library, pk.get("name", "")] = ("smd" if smd else "tht" if tht else "", smd + tht)
        for ds in lib.iter("deviceset"):
            for d in ds.iter("device"): package_of[library, ds.get("name", ""), d.get("name", "")] = d.get("package")
    return package_of, pads_of

def read_eagle_schematic(raw):
    """the parts of an Eagle .sch, in the form of part_observations.read_eagle; supply symbols and frames have no package.
    value None: the schematic states none, so the device's own name stands for it"""
    root = ET.fromstring(raw); package_of, pads_of = eagle_packages(root); parts = []
    for p in root.iter("part"):
        lib, device = p.get("library", ""), p.get("deviceset", "")
        package = package_of.get((lib, device, p.get("device", "")))
        if not package: continue
        mount, pads = pads_of[lib, package]
        parts.append(dict(ref=p.get("name", ""), value=p.get("value"), device=device, footprint=f"{lib}:{package}", mount=mount,
                          pads=str(pads or ""), fields={a.get("name", ""): a.get("value", "") for a in p.findall("attribute")}))
    return parts

# ---------- a module's design ----------
class Design:
    """kind: 'Eagle board', ...; lists: [(file, parts)] of the counted files; schematics: the same of the schematics they were
    compared with; wirepads: {file: pads}; unchecked: boards with no schematic; differences: what differs, per board; notes: remarks
    for the link line"""
    def __init__(self, kind, lists):
        self.kind, self.lists, self.schematics, self.wirepads = kind, lists, [], {}
        self.unchecked, self.differences, self.notes = [], [], []

def package(p): return p["footprint"].split(":", 1)[-1]

def only_renamed(p, q):
    """a connector of the same package that the board and the schematic call by another name"""
    a, b = p["value"] or "", q["value"] or ""
    return bool(a and b and a.strip() != b.strip() and package(p) == package(q) and (CONNECTOR.search(a) or CONNECTOR.search(b)))

def compare(board, schematic):
    """what differs between two lists of parts, in words; '' when nothing does"""
    b, s = {p["ref"]: p for p in board if p["ref"]}, {p["ref"]: p for p in schematic if p["ref"]}
    # EasyEDA numbers a reference without a number on the board: MIDI becomes MIDI1 (p117)
    s = {r + "1" if r.isalpha() and r not in b and r + "1" in b else r: p for r, p in s.items()}
    both = [r for r in b if r in s]
    def same_value(x, y): return x is None or x.strip() == y.strip()
    found = {"on the board but not in the schematic": [r for r in b if r not in s],
             "in the schematic but not on the board": [r for r in s if r not in b],
             "different value": [r for r in both if not same_value(s[r]["value"], b[r]["value"]) and not only_renamed(b[r], s[r])],
             "different package": [r for r in both if package(s[r]) != package(b[r])]}
    return "; ".join(f"{what}: {', '.join(sorted(refs, key=DB.natkey))}" for what, refs in found.items() if refs)

def eagle_schematic_of(board, files, scope):
    """the .sch of the same name, else the only .sch in the folder when the folder's only counted board is this one (p507)"""
    hits = [f for f in scope if f.lower() == board[:-4].lower() + ".sch"]
    if not hits and sum(folder(f) == folder(board) for f in files) == 1:
        hits = [f for f in scope if folder(f) == folder(board) and f.lower().endswith(".sch")]
    return hits[0] if len(hits) == 1 else None

def eagle_design(files, scope, read):
    design = Design("Eagle board", [(f, PO.read_eagle(read(f))) for f in files])
    for board, parts in design.lists:
        sch = eagle_schematic_of(board, files, scope)
        if not sch: design.unchecked.append(board); continue
        placed = read_eagle_schematic(read(sch))
        design.schematics.append((sch, [p for p in placed if is_part(p)]))
        design.wirepads[sch] = [p for p in placed if is_wirepad(p)]
        # a board doesn't name its devices: where it gives no value either, only the schematic says what is a wire pad (p857)
        device_of = {p["ref"]: p["device"] for p in placed}
        for p in parts: p["device"] = device_of.get(p["ref"], "")
        diff = compare([p for p in parts if is_part(p)], design.schematics[-1][1])
        if diff: design.differences.append(f"{base(board)}: {diff}" if len(files) > 1 else diff)
    return design

def easyeda_design(files, scope, read):
    def read_json(f): return PO.read_easyeda(read(f).decode("utf-8", "replace"))   # -> ('pcb' / 'sch' / None, parts)
    is_board = read_json(files[0])[0] == "pcb"   # the detector never counts boards and schematics together
    design = Design("EasyEDA board" if is_board else "EasyEDA schematic", [(f, read_json(f)[1]) for f in files])
    if not is_board: return design
    others = [f for f in scope if f.lower().endswith(".json")]
    for z in dict.fromkeys(f.split("!")[0] for f in files if "!" in f):
        others += [f"{z}!{n}" for n in zipfile.ZipFile(io.BytesIO(read(z))).namelist() if n.lower().endswith(".json")]
    for f in others:
        if f in files: continue
        kind, parts = read_json(f)
        if kind == "sch": design.schematics.append((f, [p for p in parts if is_part(p, has_pads=False)]))
    if not design.schematics: design.unchecked = files; return design
    placed = [p for _, parts in design.schematics for p in parts]
    diff = compare([p for _, parts in design.lists for p in parts if is_part(p)], placed)
    by_ref = {p["ref"]: p for p in placed}
    for p in (p for _, parts in design.lists for p in parts):
        q = by_ref.get(p["ref"]) or by_ref.get(p["ref"].removesuffix("1"))
        if q and only_renamed(p, q):
            design.notes.append(f"{p['ref']} is called '{p['value'].strip()}' on the board and '{q['value'].strip()}' in the schematic")
    if not diff:   # then one list is enough, with the part numbers that only the schematic may have (p117)
        fields_of = {p["ref"]: p["fields"] for p in placed}
        for p in (p for _, parts in design.lists for p in parts): p["fields"] = {**fields_of.get(p["ref"], {}), **p["fields"]}
    if diff: design.differences.append(diff)
    return design

def list_whole_board_alone(design):
    """a board that holds the parts of all the others together is listed alone (p356, p1130: board.brd is board-A + board-B)"""
    def bag(parts): return collections.Counter((p["value"], p["footprint"]) for p in parts)
    for f, parts in design.lists:
        others = [x for x in design.lists if x[0] != f]
        if others and bag(parts) == sum((bag(ps) for _, ps in others), collections.Counter()):
            design.lists = [(f, parts)]; design.unchecked = [x for x in design.unchecked if x == f]
            halves = " + ".join(base(x) for x, _ in others)
            design.notes.append(f"{base(f)} holds all parts of {halves}, so only {base(f)} is listed")
            return

def note_possible_versions(design):
    """boards that share at least half the parts of the smaller one may be versions of one board (p308 p919 p921 p1088)"""
    def exact(parts): return {(p["ref"], p["value"], p["footprint"]) for p in parts}
    for (f, a), (g, b) in itertools.combinations(design.lists, 2):
        shared = len(exact(a) & exact(b))
        if shared * 2 >= min(len(a), len(b)):
            design.notes.append(f"{base(f)} and {base(g)} share {shared} identical parts: they may be versions of one board, "
                                "of which a builder needs one")

# ---------- the check against the detector ----------
def detector_class(p, kind):
    """the class components.sh gives this part"""
    eagle = kind.startswith("Eagle")
    return PC.classify(p["footprint"], p["ref"], p["mount"] or ("none" if eagle else ""), p["pads"], "" if eagle else p["value"])

def detector_check(design, r):
    """in words, whether the detector counted the same parts; every part that only one of the two has is named"""
    recorded = sum(int(n) for n in re.findall(r"(?:smd|tht_passive|tht_to|tht_ic|panel)=(\d+)", r["comp_basis"]))
    counted, more, fewer = 0, [], []
    for _, parts in design.lists:
        for p in parts:
            in_list = is_part(p, design.kind != "EasyEDA schematic")
            in_count = detector_class(p, design.kind) not in ("notpart", "mech", "unknown")
            counted += in_count
            if in_list and not in_count: more.append(p["ref"] or p["footprint"])
            if in_count and not in_list: fewer.append(p["ref"] or p["footprint"])
    return (f"detector {recorded}: " + ("agrees" if counted == recorded else f"DIFFERS, its test counts {counted} now")
            + (f", plus {len(more)} it leaves out: {', '.join(more)}" if more else "")
            + (f", minus {len(fewer)} listed as wire pads or no parts: {', '.join(fewer)}" if fewer else ""))

# ---------- the lines in bom-links.tsv ----------
def names(lists, r):
    """the files' paths, read from the module's folder"""
    top = (r["module_dir"] or ".") + "/"
    return " + ".join(f.removeprefix(top) for f, _ in lists)

def schematic_text(design, r):
    if design.kind == "EasyEDA schematic": return "; not checked: the repo has no EasyEDA board file to compare with"
    text = ""
    if design.schematics and not design.differences:
        text = f"; same references, values and packages as {names(design.schematics, r)}"
    if design.unchecked:
        text += f"; not checked: no schematic file to compare {names([(f, ()) for f in design.unchecked], r)} with"
    return text

def missing_text(design):
    """how many values the file does not give; those of the circuit's own parts matter more than those of jacks and pots"""
    parts = [p for _, ps in design.lists for p in ps]
    circuit = [p for p in parts if not detector_class(p, design.kind).startswith("panel")]
    missing, in_circuit = (sum(not has_value(p) for p in ps) for ps in (parts, circuit))
    if not missing: return ""
    return f"; {missing} of {len(parts)} parts have no value in the file ({in_circuit} of the {len(circuit)} circuit parts)"

def first_text(design, r, sha, size, has_designers_list):
    """what the link line says about <id>.tsv"""
    other = "the designer's own parts list is linked too" if has_designers_list else "the repo ships no BOM file"
    text = f"data/derive_board_bom.py from {names(design.lists, r)} at {sha[:7]} ({design.kind}; {other}); {size}"
    if len(design.lists) > 1: text += "; boards listed apart: " + ", ".join(f"{base(f)} {len(ps)}" for f, ps in design.lists)
    return text + schematic_text(design, r) + missing_text(design) + "".join("; " + n for n in design.notes)

def second_text(design, r, sha, size):
    """what the link line says about <id>-schematic.tsv"""
    parts = [p for _, ps in design.schematics for p in ps]; missing = sum(not has_value(p) for p in parts)
    return (f"data/derive_board_bom.py from {names(design.schematics, r)} at {sha[:7]}; {size}"
            + (f"; {missing} of {len(parts)} parts have no value in the file" if missing else ""))

def write_list(name, lists, wirepads):
    """each board's parts, then its wire pads; returns the size in words"""
    parts = [(base(f).rsplit(".", 1)[0], [for_list(p) for p in ps]) for f, ps in lists]
    pads = [[for_list(p) for p in wirepads.get(f, [])] for f, _ in lists]
    DB.write_list(name, [x for (board, ps), wired in zip(parts, pads) for x in ((board, ps), (board, wired))], by_fields=True)
    def lines(groups): return sum(len(DB.group_parts(g, by_fields=True)) for g in groups)
    size = f"{sum(len(ps) for _, ps in parts)} parts in {lines(ps for _, ps in parts)} lines"
    return size + (f", and {sum(map(len, pads))} wire pads in {lines(pads)} lines" if any(pads) else "")

def write_row(r, sha, design, has_designers_list):
    """writes the row's list, or two where board and schematic disagree; returns the first one's size and the link lines"""
    size = write_list(r["id"], design.lists, design.wirepads)
    made = [(r["id"], design.kind, first_text(design, r, sha, size, has_designers_list))]
    warning = ""
    if design.differences:
        warning = (f"WARNING: schematic and board disagree - {'; '.join(design.differences)}. "
                   "Two BOMs are linked, one generated from each. ")
        name = r["id"] + "-schematic"
        text = second_text(design, r, sha, write_list(name, design.schematics, design.wirepads))
        made.append((name, design.kind.replace("board", "schematic"), text))
    else:   # an earlier run may have made a second list
        pathlib.Path(DB.OUT, r["id"] + "-schematic.tsv").unlink(missing_ok=True)
    return size, ["\t".join([r["id"], f"{URL}{name}.tsv", f"generated from {kind}", PO.clean(f"{warning}{text} {RULING}")])
                  for name, kind, text in made]

def make(r, sha, has_designers_list):
    """makes the row's list; returns its link lines and what to print"""
    scope = SC.modulefiles(r["repo"], r["module_dir"])[1]
    files = counted_files(r, scope)
    design = (eagle_design if files[0].lower().endswith(".brd") else easyeda_design)(files, scope, lambda f: read_file(r["repo"], sha, f))
    detector = detector_check(design, r)
    design.wirepads.update({f: [p for p in parts if is_wirepad(p)] for f, parts in design.lists})
    if r["id"] in SETTLED and design.differences: design.differences.insert(0, SETTLED[r["id"]])
    has_pads = design.kind != "EasyEDA schematic"
    lists = [(f, [p for p in parts if is_part(p, has_pads)]) for f, parts in design.lists]
    design.lists = [(f, parts) for f, parts in lists if parts]
    if not design.lists: raise LookupError("no parts in " + ", ".join(files))
    list_whole_board_alone(design)
    note_possible_versions(design)
    size, links = write_row(r, sha, design, has_designers_list)
    schematic = "DISAGREES: " + "; ".join(design.differences) if design.differences else "agrees" if design.schematics else "none"
    return links, [size, detector, "schematic " + schematic, *design.notes]

def chosen_rows(ids):
    """the Eagle and EasyEDA rows without a BOM, or those of them that were asked for"""
    rows = [r for r in PO.tsv_rows(os.path.join(DB.HERE, "modules.tsv"))
            if r["bom"] != "y" and re.match("eagle|easyeda", r["comp_basis"])]
    other = ids - {r["id"] for r in rows}
    if other: sys.exit(f"not an Eagle / EasyEDA row without a BOM: {', '.join(sorted(other))}")
    return [r for r in rows if not ids or r["id"] in ids]

def pinned_commits():
    lines = open(os.path.join(DB.HERE, "inventory.tsv"), encoding="utf-8").read().splitlines()[1:]
    return {f[1]: f[5] or f[6] for f in (l.split("\t") for l in lines) if len(f) > 6}

def main():
    if any(not a.startswith("--ids=") for a in sys.argv[1:]): sys.exit("usage: derive_board_bom.py [--ids=p1,p2]")
    rows = chosen_rows(set(",".join(a[6:] for a in sys.argv[1:]).split(",")) - {""})
    sha_of = pinned_commits()
    old = [l.split("\t") for l in open(LINKS, encoding="utf-8").read().splitlines()]
    own = lambda f: len(f) > 2 and f[2] in KINDS
    has_designers_list = {f[0] for f in old if not own(f)}
    new = {}
    for r in rows:
        try: new[r["id"]], report = make(r, sha_of[r["repo"]], r["id"] in has_designers_list)
        except LookupError as e: report = [f"NO LIST: {e}"]
        print("\t".join([r["id"], *report]), flush=True)
    keep = ["\t".join(f) for f in old if not (own(f) and f[0] in new)]
    links = [l for lines in new.values() for l in lines]
    with open(LINKS, "w", encoding="utf-8", newline="") as fh: fh.write("\n".join(keep + links) + "\n")
    print(f"{len(links)} lists for {len(new)} rows; their lines are in data/bom-links.tsv")

if __name__ == "__main__": main()
