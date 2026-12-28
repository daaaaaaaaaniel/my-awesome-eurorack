#!/usr/bin/env python3
"""Does the website have exactly one true sentence about the assembly for every situation that the component program allows?

  python3 site/smt_test.py          go through all of them (some seconds). Exit code 1 if something is wrong
  python3 site/smt_test.py --show   also print each different sentence once, with an example, to read them

d, 2026-12-27: 'A complete system would preemptively account for all possible permutations to prevent later failure.' So this doesn't look
at the modules that we have. It takes the grades, the answers and the reasons for a missing grade from the code of the program
(data/components/), makes boards from them, lets the program work out the grade of the module, and asks build.py for the sentence.
If the program gets a new grade or reason, this test fails, and not the build of the website."""
import ast, collections, glob, itertools, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); PROGRAM = os.path.join(ROOT, "data", "components")
sys.dont_write_bytecode = True; sys.path[:0] = [HERE, PROGRAM, os.path.join(ROOT, "data")]
import build, results as program, answers as program_answers, common, by_hand
wrong = collections.Counter()
def fail(what): wrong[what] += 1

# ---- what the program can say, read from its code
CODE = {os.path.basename(f): ast.parse(open(f, encoding="utf-8").read()) for f in glob.glob(PROGRAM + "/*.py")}
def value(node, where):
    if isinstance(node, ast.Constant): return node.value
    if isinstance(node, ast.Name) and hasattr(common, node.id): return getattr(common, node.id)
    if isinstance(node, ast.Name) and hasattr(program_answers, node.id): return getattr(program_answers, node.id)
def is_field(node, name): return isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant) and node.slice.value == name
def given(tree, name):
    """the expressions that the code gives to a field: dict(name=...), update(name=...) and x['name']=..."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Call): yield from (k.value for k in n.keywords if k.arg == name)
        if isinstance(n, ast.Assign) and any(is_field(t, name) for t in n.targets): yield n.value
FUNCTIONS = {n.name: n for n in ast.walk(CODE["results.py"]) if isinstance(n, ast.FunctionDef)}
GRADING = [FUNCTIONS[k] for k in ("set_grade", "grade_placement", "grade_from_placement", "grade")]

GRADES = {value(x, "grade") for f in GRADING for x in given(f, "grade")}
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
        if value(x, "reason") is None: fail(f"results.py, {f.name}() gives a reason that this test can't read: line {x.lineno}")
        else: ALONE.add(value(x, "reason"))
ANSWERS = ["" if a == "blank" else a for a in by_hand.ANSWERS]
if GRADES != set(build.SMT_BOARD): fail(f"the program has the grades {sorted(map(str, GRADES))}, build.py knows {sorted(build.SMT_BOARD)}")
if not {"missing", "unreadable", common.LEFT_OUT} <= STATUSES or len(ALONE) < 3: fail(f"this test no longer finds the reasons in the program: {STATUSES}, {ALONE}")

def report(end):
    for w, n in list(wrong.items())[:20]: print(f"WRONG ({n}x) {w}")
    print("smt_test.py: " + end + (f"{len(wrong)} kinds of mistakes" if wrong else "all fine")); sys.exit(1 if wrong else 0)
for k in sorted(OF_A_BOARD | ALONE - {"not available"}):
    if ("web page" if k == program_answers.ON_WEB_PAGE else k) not in build.SMT_NOT: fail(f"no sentence: SMT_NOT in build.py doesn't have the reason '{k}'")
if wrong: report("stopped before the situations, ")      # first build.py has to know everything that the program says

# ---- the situations
def board(name, grade="", reason="", smd=0, covered=None):
    """a line of grades.tsv. covered: how many of the SMD parts a placement file names, None if there is no such file"""
    return dict(board=name, grade=grade, reason=reason, smd=str(smd) if grade else "", not_in_placement=str(smd - (covered or 0)) if grade else "",
                placement_files="p.csv" if covered is not None else "", improve="", identified="", lcsc="")
def kinds():
    """every kind of board that the program can describe. A placement file that names SMD parts of the board rules out needs-cleanup (grade())"""
    for g in sorted(GRADES):
        smd = 0 if g == "no-smd" else 4
        yield lambda n, g=g, smd=smd: board(n, g, smd=smd)
        for c in {0: [0]}.get(smd, [0] if g == "needs-cleanup" else [0, 1, smd - 1, smd]):     # the file names none, one, all but one or all of them
            yield lambda n, g=g, smd=smd, c=c: board(n, g, smd=smd, covered=c)
    for s in sorted(OF_A_BOARD): yield lambda n, s=s: board(n, reason=s)
def boards():
    K = list(kinds())
    for n in (1, 2, 3):
        for c in itertools.combinations_with_replacement(K, n): yield [k("abc"[i] + ".brd") for i, k in enumerate(c)], []
    # no board that can be read, but a placement file
    for smd, unclear, identified in itertools.product((0, 4), (0, 2), (0, 3, 9)):
        r = dict(board="", grade="", reason="", smd=smd, unclear=unclear, graded=smd + unclear, identified=min(identified, smd + unclear), not_in_placement=0, placement_files="p.csv", improve="", lcsc="")
        yield [{k: str(v) for k, v in program.grade_from_placement(r).items()}], []
    # nothing to grade: which documents are there instead?
    doc = lambda kind, ext, used, status, why: dict(document="x" + ext, kind=kind, used=used, status=status, why=why, placement_reason="", sheets="", local_repo="o/r")
    D = [doc(k, x, u, s, w) for k, x in [("board", ".brd"), ("gerbers", ".gbr"), ("placement file", ".csv"), ("archive", ".zip"), ("BOM", ".csv"), ("iBOM", ".html"), ("schematic", ".sch"), ("layout drawing", ".diy"), ("unknown", ".pdf"), ("unknown", build.DESIGN[0])]
         for u in ("yes", "no", "completes") for s in ("readable", *sorted(STATUSES)) for w in (("no components", "older") if u == "no" else ("",))
         if not (u == "yes" and (k == "board" or k == "placement file" and s == "readable"))]       # these would have a grade or a reason of their own
    for n in (0, 1, 2):
        for c in itertools.combinations(D, n):
            for reason in sorted(ALONE - {"nothing says whether the components are SMD"}): yield [board("", reason=reason)], list(c)

ROW = dict(repo="o/r", layout="", id="test")
build.left_out = lambda: []
seen, cases, tried = {}, 0, collections.Counter()
for B, D in boards():
    g, why = program_answers.module_grade(B)
    has_smd = any(b["grade"] and int(b["smd"] or 0) for b in B); graded = [b for b in B if b["grade"] not in ("", "no-smd")]
    # boards with a placement file that names some of their SMD parts, but not all
    partly = [b for b in graded if b["board"] and b["placement_files"] and 0 < int(b["not_in_placement"]) < int(b["smd"])]
    placed = [b for b in graded if b["board"] and b["placement_files"] and int(b["not_in_placement"]) < int(b["smd"])]
    missing = sum(int(b["not_in_placement"]) for b in placed); all_ = sum(int(b["smd"]) for b in placed)
    for answer, n, reason in itertools.product(ANSWERS, ("", "0", "1", "9"), ("", "The maker says so. d's rule: 'yes'")):
        if (D or len(B) > 2) and (n not in ("", "1") or reason): continue       # they only matter for the reason and for the names
        cases += 1; tried[g, answer] += 1
        build._smt.clear(); build._docs.clear()
        build.ANSWERS["test"] = dict(grade=g, grade_reason=why, smd=n, reason_by_hand=reason, source="BOM", by="d" if reason else "program", answer=answer)
        build.GRADES["test"] = B; build.DOCUMENTS["test"] = D
        r = dict(ROW, components=answer); s = build.smt(r)
        name = f"grade {g or 'none, ' + why}, answer {answer or 'blank'}, {n or 'no number of'} SMD parts counted"
        if s is None:
            T = [t for t in build.SMT_TEXTS if t[0] == g and answer in t[1]]
            fail(f"{'more than one sentence' if len(T) > 1 else 'no sentence'}: " + re.sub(r"[abc]\.brd", "BOARD", name.split(", " + (n or "no number"))[0])); continue
        text = f'{s["label"]}: {s["says"]}'; seen.setdefault(re.sub(r"\b[abc]\.brd", "BOARD", text), name)
        # is it true?
        optional = answer == "THT" and (has_smd or n not in ("", "0"))
        for bad, what in [(s["label"] not in build.SMT_ORDER, "a label that the filter doesn't know"),
                          (re.search(r"[{}]|\bNone\b|: ?$|: ;", text), "a gap in the text"),
                          (optional != (s["label"] == "SMD parts optional"), "SMD parts of a THT module: hidden, or invented"),
                          (optional and "can be built without SMD soldering" not in text, "doesn't say that the module needs no SMD soldering"),
                          (answer == "THT" and "needs some SMD" in text, "says that a THT module needs SMD soldering"),
                          ("d's rule" in text, "shows d's words to visitors"),
                          (optional and reason and "The maker says so" not in text, "leaves out how the SMD parts are avoided"),
                          (g and graded and not any(build.smt_placed(b) for b in graded) and "designer's placement file" in text, "names a placement file that doesn't help"),
                          (not g and answer != "THT" and any(b["reason"] in OF_A_BOARD and b["board"] not in text for b in B), "doesn't name every board without a grade"),
                          (g in ("parts-identified", "cpl-ready") and partly and (re.search("every part for the factory|shows? where", text) or f"finds {all_ - missing} of " not in text
                              or f" {all_} SMD parts" not in text or not re.search(rf"\bThe (other )?{'one' if missing == 1 else missing}( that it doesn't find)? may be on another circuit board.*Look at {'it' if missing == 1 else 'them'} before", text)), "hides that a placement file names only some of the SMD parts"),
                          (not partly and "the program finds" in text, "says that a placement file lacks parts, but it doesn't"),
                          (g and g != "no-smd" and bool(re.search("(every part.*|these \\d+|it) has a part number", text)) != (g == "parts-identified"), "the wrong grade")]:
            if bad: fail(f"{what}: {name} -> {text}")
        build.smt_cell(r); box = build.smt_box(r)
        if re.search(r"\d boards?\b(?! files?\b)|board's \d", re.sub("<[^>]+>", "", box) + text): fail(f"speaks of a number of boards, but one file can hold several: {name} -> {text}")
        if partly and len(B) > 1 and box.count("of its 4 SMD parts in a placement file<") != len(partly): fail(f"the list of boards hides that a placement file names only some of the SMD parts: {name}")
for g, a in itertools.product(GRADES | {""}, ANSWERS):
    if not tried[g, a]: fail(f"never tried: grade {g or 'none'}, answer {a or 'blank'}")
if "--show" in sys.argv:
    for t, name in sorted(seen.items()): print(f"{t}\n      for example: {name}")
report(f"{cases} situations, {len(seen)} different sentences, ")
