#!/usr/bin/env python3
"""Does the website have exactly one true sentence about the assembly for every situation that the component program allows?

  python3 site/smt_test.py          go through all of them (about 20 seconds). Exit code 1 if something is wrong
  python3 site/smt_test.py --show   also print each different sentence once, with an example, to read them

d, 2026-12-27: 'A complete system would preemptively account for all possible permutations to prevent later failure.' So this doesn't look
at the modules that we have. It takes the grades, the answers and the reasons for a missing grade from the code of the program
(data/components/), invents boards, placement files and lists of parts that differ in every way that the program knows, lets the program work out
the lines of grades.tsv and the grade of the module, and asks build.py for the sentence.
If the program gets a new grade or reason, this test fails, and not the build of the website."""
import ast, collections, glob, itertools, multiprocessing, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); PROGRAM = os.path.join(ROOT, "data", "components")
sys.dont_write_bytecode = True; sys.path[:0] = [HERE, PROGRAM, os.path.join(ROOT, "data")]
import build, grades as program, answers as program_answers, common, by_hand
from examples import factory_rows
wrong = collections.Counter()
def fail(what): wrong[what] += 1

# ---- what the program can say, read from its code
CODE = {os.path.basename(f): ast.parse(open(f, encoding="utf-8").read()) for f in glob.glob(PROGRAM + "/*.py")}
def value(node, where):
    if isinstance(node, ast.Constant): return node.value
    if isinstance(node, ast.Name) and hasattr(common, node.id): return getattr(common, node.id)
    if isinstance(node, ast.Name) and hasattr(program, node.id): return getattr(program, node.id)
    if isinstance(node, ast.Name) and hasattr(program_answers, node.id): return getattr(program_answers, node.id)
def is_field(node, name): return isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant) and node.slice.value == name
def given(tree, name):
    """the expressions that the code gives to a field: dict(name=...), update(name=...) and x['name']=..."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Call): yield from (k.value for k in n.keywords if k.arg == name)
        if isinstance(n, ast.Assign) and any(is_field(t, name) for t in n.targets): yield n.value
FUNCTIONS = {n.name: n for file in ("results.py", "grades.py") for n in ast.walk(CODE[file]) if isinstance(n, ast.FunctionDef)}
GRADING = [FUNCTIONS[k] for k in ("set_grade", "grade_board", "grade_placement", "grade_documents", "grade", "grade_without_board", "grade_from_lists")]
def leaves(node):
    """'a' if … else 'b' if … else 'c' -> all three"""
    if isinstance(node, ast.IfExp): yield from leaves(node.body); yield from leaves(node.orelse)
    elif not isinstance(node, ast.Call): yield node      # dict(grade=dict(...)) is a whole line and no grade

GRADES = {value(x, "grade") for f in GRADING for n in given(f, "grade") for x in leaves(n)} - {""}
STATUSES = {value(x, "status") for t in CODE.values() for x in given(t, "status")}      # readable, missing, unreadable, left out
for t in CODE.values():
    for n in ast.walk(t):
        if isinstance(n, ast.Compare) and is_field(n.left, "status"): STATUSES |= {value(c, "status") for c in n.comparators}
    # for s in ('missing','unreadable',LEFT_OUT) if m['status']==s
        if isinstance(n, ast.comprehension) and isinstance(n.iter, ast.Tuple) and isinstance(n.target, ast.Name) and any(
                isinstance(c, ast.Compare) and is_field(c.left, "status") and any(isinstance(x, ast.Name) and x.id == n.target.id for x in c.comparators)
                for i in n.ifs for c in ast.walk(i)): STATUSES |= {value(x, "status") for x in n.iter.elts}
STATUSES -= {None, "readable"}
OF_A_BOARD, ALONE = set(STATUSES), {program_answers.ON_WEB_PAGE}      # reasons for no grade: beside the name of a board, or for the whole module
for f in GRADING:
    for x in given(f, "reason"):
        if is_field(x, "status"): continue
        if value(x, "reason") is None: fail(f"{f.name}() gives a reason that this test can't read: line {x.lineno}")
        else: ALONE.add(value(x, "reason"))
ANSWERS = ["" if a == "blank" else a for a in by_hand.ANSWERS]
if GRADES != set(build.SMT_BOARD): fail(f"the program has the grades {sorted(map(str, GRADES))}, build.py knows {sorted(build.SMT_BOARD)}")
LACKING = {*program.UNCERTAIN, program.NOT_IN_FILE, program.VALUE, program.PACKAGE, program.SIDE, program.MARK}
UNSURE = {*program.UNCERTAIN, program.NO_VALUE, program.NOT_KNOWN_SMD}
REMARKS = {*program.REMARKS, program.VALUE, program.PACKAGE}
DIFFERS = {program.NOT_IN_FILE, program.NOT_ON_BOARD, program.VALUE, program.PACKAGE, program.SIDE, program.MARK}
if LACKING != set(build.SMT_LACKING): fail(f"the program names as missing {sorted(LACKING)}, build.py knows {sorted(build.SMT_LACKING)}")
if UNSURE != set(build.SMT_UNSURE): fail(f"the program names as open without a board {sorted(UNSURE)}, build.py knows {sorted(build.SMT_UNSURE)}")
if REMARKS != set(build.SMT_REMARKS): fail(f"the program remarks {sorted(REMARKS)}, build.py knows {sorted(build.SMT_REMARKS)}")
if DIFFERS != set(build.SMT_DIFFERS) - {"another mark, file"}: fail(f"the program names the differences {sorted(DIFFERS)}, build.py knows {sorted(build.SMT_DIFFERS)}")
if not {"missing", "unreadable", common.LEFT_OUT} <= STATUSES or len(ALONE) < 3: fail(f"this test no longer finds the reasons in the program: {STATUSES}, {ALONE}")

for w in [*build.SMT_LACKING.values(), *build.SMT_UNSURE.values(), *build.SMT_REMARKS.values(), *build.SMT_DIFFERS.values()]:
    if re.search(r"\b(it|them|they)\b", w): fail(f"this text doesn't fit one part and several: {w}")
A = ["a/x/pos.csv", "a/x/g.zip!pos.csv", "b/x/pos.csv", "b/other.csv", "pos.csv"]        # files with the same name need their folders
NAMES = [build.smt_file(x, A) for x in A]
if NAMES != ["a/x/pos.csv", "g.zip (pos.csv)", "b/x/pos.csv", "other.csv", "pos.csv"]: fail(f"the names of the files: {NAMES}")

def report(end):
    for w, n in list(wrong.items())[:20]: print(f"WRONG ({n}x) {w}")
    print("smt_test.py: " + end + (f"{len(wrong)} kinds of mistakes" if wrong else "all fine")); sys.exit(1 if wrong else 0)
for k in sorted(OF_A_BOARD | ALONE - {"not available"}):
    if ("web page" if k == program_answers.ON_WEB_PAGE else k) not in build.SMT_NOT: fail(f"no sentence: SMT_NOT in build.py doesn't have the reason '{k}'")
if wrong: report("stopped before the situations, ")      # first build.py has to know everything that the program says

# ---- the situations
TEXT = {**{k: "" for k in ("board", "grade", "reason", "smd", "unclear", "identified", "lcsc", "placement_files", "contradictions", "lacking", "remarks")}}
def line(**found): return {k: str(found.get(k, "")) for k in TEXT}
def board(name, parts, placed=None, numbers=()):
    """the line of grades.tsv that the program makes. placed: what the placement file names, None if there is no such file"""
    found, _ = program.grade_board("test", name, factory_rows(", ".join(parts), "board"), factory_rows(", ".join(placed or []), "placement file"), factory_rows(", ".join(numbers), "BOM", lcsc="C1"), [])
    b = line(board=name, placement_files="placement file 0" if placed is not None else "", **found)
    b["absent"] = sum(p.split()[0] not in {x.split()[0] for x in placed} for p in parts if "not fitted" not in p and "?" not in p) if placed else 0     # counted without the program
    b["unmarked"] = [p.split()[0] for p in parts if "not marked as SMD" in p]
    bare = lambda x: re.sub(" (not .*|back)$", "", x)      # neither a mark nor the side matters for the number
    b["without"] = sum(bare(p) not in set(map(bare, numbers)) for p in parts if "not fitted" not in p)
    return b
def kinds():
    """boards that differ in the grade, in the number of parts without a number, and in what the placement file says. (how to make it, is it one of the main kinds?)"""
    P = ["R1 10k", "R2 10k", "R3 10k", "R4 10k"]; Q = P[:3] + ["Q4 J112 not marked as SMD"]
    yield lambda n: board(n, []), True
    for parts, main in ((P, True), (Q, True), (P[:1], False), (["R1 10k", "R1 10k", "R2 10k"], False), (["R? 10k", "R2 10k"], False)):
        for have in {0, 1, len(parts)}:
            for names in (None, *sorted({0, 1, len(parts) - 1, len(parts)})):        # there is no file, or it names none (only a jack), one, all but one or all of the parts
                placed = None if names is None else [x.replace(" not marked as SMD", "") for x in parts[:names]] or ["J9 jack"]
                yield lambda n, a=parts, b=placed, c=parts[:have]: board(n, a, b, [x.replace(" not marked as SMD", "") for x in c]), main and have != 1 and names in (None, 1)
    for more, says in (("R5 1R", "R5 10R"), ("R5 1k 0603", "R5 1k 0402"), ("R5 1k", "R5 1k back"), ("R5 1k back", "R5 1k"), ("R5 1k not fitted", "R5 1k"), ("R5 1k", "R5 1k not fitted"), ("R5 1k", "R5 1k, C9 1u"), ("Q5 J1 not marked as SMD", "Q5 J2")):
        for have in (P, P + [more.replace(" not marked as SMD", "").replace(" not fitted", "")]): yield lambda n, m=more, s=says, h=have: board(n, P + [m], P + s.split(", "), h), False
    # two parts with the same reference, and a placement file or a BOM that contradicts the board
    for more, says in (("R5 1R", "R5 10R"), ("R5 1k 0603", "R5 1k 0402"), ("R5 1k", "R5 1k back"), ("R5 1k", "R5 1k not fitted"), ("R5 1k", "R6 1k"), ("Q5 J1 not marked as SMD", "Q5 J1")):
        for placed in (None, P + [says]):
            for have in (P, P + [says]): yield lambda n, m=more, s=placed, h=have: board(n, P + [m, m], s, h), False
    for reason in sorted(OF_A_BOARD): yield lambda n, s=reason: line(board=n, reason=s), True
def boards():
    K = list(kinds()); first = [k for k, main in K if main]
    for n in (1, 2, 3):
        # two boards: each kind beside each of the main ones. Three: only the main ones
        for c in ([(k,) for k, _ in K] if n == 1 else [(k, m) for k, _ in K for m in first] if n == 2 else itertools.combinations_with_replacement(first, 3)):
            yield [made(k, "abc"[i] + ".kicad_pcb") for i, k in enumerate(c)], []
    # no board that can be read, but a placement file
    for smd, unclear, numbered in itertools.product((0, 1, 4), (0, 1, 2), (0, 3, 9)):
        rows = factory_rows(", ".join(f"R{i} 10k" for i in range(smd + unclear)), "placement file")
        for i, r in enumerate(rows): r.update(soldered="SMD" if i < smd else "unknown", lcsc="C1" if i < numbered else "")
        b = line(board="", placement_files="placement file 0", **program.grade_placement("test", rows, [])[0]); b.update(absent=0, without=max(0, smd + unclear - numbered)); yield [b], []
    # neither a board nor a placement file, but lists of parts
    doc = lambda kind, ext, used, status, why: dict(document="x" + ext, kind=kind, used=used, status=status, why=why, placement_reason="", sheets="", local_repo="o/r")
    for smd, tht, numbered, n in itertools.product((1, 2, 4), (0, 2), (0, 1, 3, 9), (1, 2, 3)):
        rows = [dict(r, variants="", description="", soldered="SMD" if i < smd else "THT", lcsc="C1" if i < numbered else "") for i, r in enumerate(factory_rows(", ".join(f"R{i} 10k" for i in range(smd + tht)), "BOM"))]
        found, _ = program.grade_documents("test", rows, [])
        for kinds_ in itertools.combinations((("BOM", ".csv"), ("iBOM", ".html"), ("schematic", ".sch")), n):
            b = line(board="", **found); b.update(absent=0, without=max(0, smd - numbered)); yield [b], [doc(k, x, "yes", "readable", "") for k, x in kinds_]
    # nothing to grade: which documents are there instead?
    D = [doc(k, x, u, s, w) for k, x in [("board", ".brd"), ("gerbers", ".gbr"), ("placement file", ".csv"), ("archive", ".zip"), ("BOM", ".csv"), ("iBOM", ".html"), ("schematic", ".sch"), ("layout drawing", ".diy"), ("unknown", ".pdf"), ("unknown", build.DESIGN[0])]
         for u in ("yes", "no", "completes") for s in ("readable", *sorted(STATUSES)) for w in (("no components", "older") if u == "no" else ("",))
         if not (u == "yes" and (k == "board" or k == "placement file" and s == "readable"))]       # these would have a grade or a reason of their own
    for n in (0, 1, 2):
        for c in itertools.combinations(D, n):
            for reason in sorted(ALONE): yield [line(reason=reason)], list(c)
_made = {}
def made(k, name):
    if (k, name) not in _made: _made[k, name] = k(name)
    return _made[k, name]

ROW = dict(repo="o/r", layout="", id="test")
build.left_out = lambda: []
SHARES = 4
def go(share):
    """every fourth situation. Four processes together need about 20 seconds"""
    wrong.clear()
    told = {}      # each different text beside the names of parts
    seen, cases, tried = {}, 0, collections.Counter()
    for B, D in itertools.islice(boards(), share, None, SHARES):
        g, why = program_answers.module_grade(B)
        has_smd = any(b["grade"] and int(b["smd"] or 0) for b in B); graded = [b for b in B if b["grade"] not in ("", "no-smd")]
        all_ = sum(int(b["smd"]) + (0 if b["board"] else int(b["unclear"] or 0)) for b in graded); without = sum(b["without"] for b in graded)
        numbers = (f"The only part for the factory has {'no' if without else 'a'} part number" if all_ == 1 else f"None of the {all_} parts" if without == all_ else
                   f"{all_ - without} of the {all_} parts" if without else f"Every one of the {all_} parts")
        absent = sum(b["absent"] for b in graded); of = sum(int(b["smd"]) for b in graded if b["board"] and b["placement_files"])
        for answer, n, reason in itertools.product(ANSWERS, ("", "0", "1", "9"), ("", "The maker says so.")):
            listed = g == "parts-identified"
            if (D and not listed or len(B) > 1) and (n not in ("", "1") or reason): continue       # they only matter for the reason and for the names
            cases += 1; tried[g, answer] += 1
            build._smt.clear(); build._docs.clear()
            build.ANSWERS["test"] = dict(grade=g, grade_reason=why, smd=n, reason_by_hand=reason, source="BOM", by="d" if reason else "program", answer=answer)
            build.GRADES["test"] = B; build.DOCUMENTS["test"] = D
            r = dict(ROW, components=answer); s = build.smt(r)
            name = f"grade {g or 'none, ' + why}, answer {answer or 'blank'}, {n or 'no number of'} SMD parts counted"
            if s is None:
                T = [t for t in build.SMT_TEXTS if t[0] == g and answer in t[1]]
                fail(f"{'more than one sentence' if len(T) > 1 else 'no sentence'}: " + re.sub(r"[abc]\.kicad_pcb", "BOARD", name.split(", " + (n or "no number"))[0])); continue
            text = f'{s["label"]}: {s["says"]}'; seen.setdefault(re.sub(r"\b[abc]\.kicad_pcb", "BOARD", text), name)
            # is it true?
            optional = answer == "THT" and (has_smd or n not in ("", "0"))
            for bad, what in [(s["label"] not in build.SMT_ORDER, "a label that the filter doesn't know"),
                              (re.search(r"[{}]|\bNone\b(?! of the \d)|: ?$|: ;", text), "a gap in the text"),
                              (optional != (s["label"] == "SMD parts optional"), "SMD parts of a THT module: hidden, or invented"),
                              (optional and "can be built without SMD soldering" not in text, "doesn't say that the module needs no SMD soldering"),
                              (answer == "THT" and "needs some SMD" in text, "says that a THT module needs SMD soldering"),
                              (optional and reason and "The maker says so" not in text, "leaves out how the SMD parts are avoided"),
                              (g and graded and not any(build.smt_placed(b) for b in graded) and "designer's placement file" in text, "names a placement file that doesn't help"),
                              (not g and answer != "THT" and any(b["reason"] in OF_A_BOARD and b["board"] not in text for b in B), "doesn't name every board without a grade"),
                              (g and g != "no-smd" and bool(absent) != bool(re.search(r"name .*SMD parts in (the board file|[abc]\.kicad_pcb)", text)), "hides that a placement file doesn't name all SMD parts, or invents it"),
                              (g and g != "no-smd" and 0 < absent < of and f"name {absent} of the {of} SMD parts" not in text, "a wrong number of parts that aren't in the placement file"),
                              (g and g != "no-smd" and absent and of < all_ and "SMD parts in the board file" in text, "two different totals, but the sentence doesn't name the board file"),
                              (g and g != "no-smd" and absent and re.search(r"because|circuit board|by hand|on purpose|\bolder|mistake|wrong", text), "gives a reason that nobody knows"),
                              (g == "cpl-ready" and absent and re.search("^[^.]*(?<!together )shows? where", text.replace("SMD soldering. ", "")), "says that the placement file alone shows where the parts go"),
                              (g and g != "no-smd" and numbers not in text, "a wrong number of parts that have a part number"),
                              ((g == "needs-cleanup") != ("can't tell which part is meant" in text), "the sentence of another grade: needs cleanup"),
                              (listed != ("a factory also needs the positions" in text), "the sentence of another grade: positions"),
                              ((g == "cpl-ready") != bool(re.search(r"file can be made from the board file|shows? where the (SMD )?parts go", text)), "the sentence of another grade: positions are known"),
                              (listed and any(d["kind"] not in text for d in D), "doesn't name every document that the list comes from")]:
                if bad: fail(f"{what}: {name} -> {text}")
            build.smt_cell(r); box = build.smt_box(r)
            if re.search(r"\d boards?\b(?! files?\b)|board's \d", re.sub("<[^>]+>", "", box) + text): fail(f"speaks of a number of boards, but one file can hold several: {name} -> {text}")
            for b in B if box else []:
                total = int(b["smd"] or 0) + (0 if b["board"] else int(b["unclear"] or 0)); none = total and b["without"] == total
                if len(B) > 1 and bool(none) != any(x in box.partition(build.e(b["board"]) + ": ")[2].partition(".kicad_pcb: ")[0] for x in (f"None of the {total} SMD parts has", "The only SMD part has")):
                    fail(f"doesn't say of the right board that no part has a number: {name}")
                own = box.partition(build.e(b["board"]) + ": ")[2].partition(".kicad_pcb: ")[0] if len(B) > 1 else box        # what the page says about this board
                unmarked = re.search(r"When you export a placement file, make sure that it contains (?:them|this part): ([^<]*)\.</p>", own)
                if {re.sub(r" \(\d+x\)$", "", x) for x in unmarked[1].split(", ")} != set(b["unmarked"]) if unmarked else b.get("unmarked"):
                    fail(f"the warning about parts that aren't marked as SMD names the wrong ones: {name}")
                for refs, words in build.smt_entries(b["lacking"]) + build.smt_entries(b["contradictions"]) + build.smt_entries(b["remarks"]):
                    also = {x for f in ("lacking", "contradictions", "remarks") for R, w in build.smt_entries(b[f]) if w != ["no number"] for x in R}      # they stand there for another reason
                    if none and words == ["no number"]:       # the sentence says it for all of them
                        if len(B) == 1 and any(build.e(x) + ":" in box or build.e(x) + ", " in box for x in refs if x not in also): fail(f"lists parts although no part has a number: {name}")
                        continue
                    if any(build.e(x) not in box for x in refs): fail(f"the box doesn't name {refs}: {words}: {name}")
            if re.search(r"[{}]|\bNone\b(?! of the \d)| · |board file, in | in \.", re.sub("<[^>]+>", "", box).replace(" · details", "")): fail(f"a gap in the box: {name} -> {re.sub('<[^>]+>', ' ', box)[:400]}")
            for x in re.findall(r'<span class="mute">([^<]*)</span></li>', box): told[x] = name
    return told, seen, cases, tried, wrong
told, seen, cases, tried = {}, {}, 0, collections.Counter()
with multiprocessing.get_context("fork").Pool(SHARES) as pool:
    for a, b, c, d, w in pool.map(go, range(SHARES)): told.update(a); seen.update(b); cases += c; tried += d; wrong.update(w)
for g, a in itertools.product(GRADES | {""}, ANSWERS):
    if not tried[g, a]: fail(f"never tried: grade {g or 'none'}, answer {a or 'blank'}")
for w in [*(build.SMT_LACKING[k] for k in LACKING), *(build.SMT_REMARKS[k] for k in REMARKS if build.SMT_REMARKS[k])]:
    if not any(build.e(w) in x for x in told): fail(f"never shown beside a part: {w}")
if "--show" in sys.argv:
    for x in sorted(told): print(f"  beside parts: {x}")
    for t, name in sorted(seen.items()): print(f"{t}\n      for example: {name}")
report(f"{cases} situations, {len(seen)} different sentences, ")
