#!/usr/bin/env python3
"""The one place where our scripts read the results of the component program (data/components/current/).

The program works out everything about components, and the scripts for the table, the backup and the panels only read it
(spec/README.md, 'One rule for all functions'). Nothing here changes a result.

  python3 data/component_results.py     say whether the results fit data/modules.tsv; exit 1 if they don't

In Python: answers(), grades(), boms(), documents(), problems(modules), grade_cell(), bom_link()."""
import collections, csv, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CURRENT = os.path.join(HERE, "components", "current")
SITE = "https://github.com/daaaaaaaaaniel/my-awesome-eurorack/tree/main/data/components/current/"
SEP = " | "
RUN = "run the component program: docker/run.sh python3 data/generate.py"
csv.field_size_limit(10**9)

def _rows(name):
    path = os.path.join(CURRENT, name)
    if not os.path.exists(path): raise SystemExit(f"{os.path.basename(sys.argv[0])}: STOPPED, there is no {name} in data/components/current/. First {RUN}")
    with open(path, encoding="utf-8", newline="") as f: return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
def _lists(name):
    out = collections.defaultdict(list)
    for r in _rows(name): out[r["module"]].append(r)
    return dict(out)
def answers():
    """module -> its line. What the fields mean: spec/components/spec-post-beta.md, 'What is in answers.tsv?'"""
    return {r["module"]: r for r in _rows("answers.tsv")}
def grades(): return _lists("grades.tsv")            # module -> its boards
def boms(): return {r["module"]: r for r in _rows("generated-boms.tsv")}
def documents(): return _lists("module-documents.tsv")     # module -> its documents, also those that don't count
def boards():
    """module -> the names of its boards, to tell apart modules that share a folder: the boards that count, or other documents that
    count if it has none. A module without results yet has the files that data/module-files.tsv gives it"""
    with open(os.path.join(HERE, "module-files.tsv"), encoding="utf-8", newline="") as f:
        out = {r["module"]: named(parts(r["files"])) for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    if not os.path.exists(os.path.join(CURRENT, "module-documents.tsv")): return out
    for i, L in documents().items():
        L = [d for d in L if d["used"] != "no" and d["kind"] not in ("unknown", "archive")]
        out[i] = tuple(sorted({d["document"] for d in L if d["kind"] == "board"} or {d["document"] for d in L})) or out.get(i, ())
    return out
def named(files):
    """of the files that somebody named for a module: its boards, or all of them if there are none"""
    return tuple(sorted(f for f in files if f.lower().endswith((".kicad_pcb", ".brd")))) or tuple(sorted(files))
def parts(text): return text.split(SEP) if text else []

# The lists that people keep and that the program works from (fill_input.py). generate.py saves in MADE_FROM what they were like in its
# last run. So nobody builds a table from results that don't know a change yet (2026-12-27: ten new BOMs went unnoticed).
LISTS = ("modules.tsv", "module-files.tsv", "components-skips.tsv", "skips.tsv", "skip-panels.tsv", "inventory.tsv")
MADE_FROM = os.path.join(HERE, "components-made-from.tsv")
def lists_now(modules):
    """list -> fingerprint. Of modules.tsv and inventory.tsv only the columns that the program uses: other changes don't concern it"""
    out = {}
    for name in LISTS:
        if name == "modules.tsv": data = repr([[m[c] for c in ("id", "repo", "module_dir", "sha", "date")] for m in modules]).encode()
        else:
            with open(os.path.join(HERE, name), "rb") as f: data = f.read()
        if name == "inventory.tsv": data = repr([(c[1], c[5]) for l in data.decode("utf-8").splitlines() if len(c := l.split("\t")) > 5]).encode()
        out[name] = hashlib.sha256(data).hexdigest()[:16]
    return out
def save_lists(lists):
    with open(MADE_FROM, "w", encoding="utf-8") as f: f.write("list\tfingerprint\n" + "".join(f"{k}\t{v}\n" for k, v in lists.items()))
def changed_lists(modules):
    last = {}
    if os.path.exists(MADE_FROM):
        with open(MADE_FROM, encoding="utf-8") as f: last = dict(l.rstrip("\n").split("\t") for l in f)
    return [k for k, v in lists_now(modules).items() if last.get(k) != v]

def problems(modules, A=None, hand=True):
    """why the results don't fit modules.tsv, as sentences: a module without a line, results from another commit, a list that has
    changed since the last run, or an answer by hand that has changed since (left out with hand=False). Without this, a new module would get a blank and nobody would know why"""
    A = answers() if A is None else A; out = []
    with open(os.path.join(HERE, "inventory.tsv"), encoding="utf-8", newline="") as f:
        pins = {r["repo"]: r["head_sha"] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    for m in modules:
        i = m["id"]; a = A.get(i)
        if a is None: out.append(f"{i} has no results"); continue
        if m["sha"].startswith("sha256:"): continue        # its documents are on a web page, so there is no commit
        if not a["commit"]: out.append(f"{i}: the results don't say which commit they come from")
        for c in parts(a["commit"]):
            repo, _, sha = c.rpartition("@"); want = m["sha"] if repo == m["repo"] else pins.get(repo)
            if sha != want: out.append(f"{i}: the results come from {c}, but our tables say {want or 'nothing about this repo'}")
    out += [f"{i} has results, but isn't in modules.tsv" for i in A.keys() - {m["id"] for m in modules}]
    out += [f"{k} has changed since the last run" for k in changed_lists(modules)]
    if not hand: return out
    import by_hand
    hand = {e["module"]: e for e in by_hand.read()}
    for i, a in A.items():
        e = hand.get(i); by = a["by"] if a["compared"] != "same answer, same evidence" else e and e["by"]       # then the program has taken over
        if bool(e) != bool(a["compared"]) or e and (e["by"], e["reason"], e["answer"].replace("blank", "")) != (by, a["reason_by_hand"], a["answer"]):
            out.append(f"{i}: components-by-hand.tsv has changed since the last run")
    return out

def _names(boards):
    """a short name for each board: the file name without its ending. If two are the same, the folder or archive in front too"""
    path = [os.path.splitext(b.replace(".zip!", "/"))[0].split("/") for b in boards]
    name = lambda p, k: "/".join(p[-k:]); out = []
    for p in path:
        k = next((k for k in range(1, len(p)) if sum(name(q, k) == name(p, k) for q in path) == 1), len(p)); out.append(name(p, k))
    return out
def grade_cell(lines):
    """the grades of a module's boards for the table: 'cpl-ready', or 'main: cpl-ready, control: no-smd'. A board without a grade
    has the reason instead. Blank if the module has no board and no placement file: there is nothing to grade"""
    lines = [g for g in lines if g["grade"] or g["board"]]
    said = [g["grade"] or g["reason"] for g in lines]
    if len(lines) < 2: return "".join(said)
    return ", ".join(f"{n}: {s}" for n, s in zip(_names([g["board"] for g in lines]), said))
def bom_link(line):
    """one link to the folder with all generated BOMs of a module, or nothing"""
    return SITE + f"generated-boms/{line['module']}" if line["generated_by_program"] else ""

if __name__ == "__main__":
    with open(os.path.join(HERE, "modules.tsv"), encoding="utf-8", newline="") as f: bad = problems(list(csv.DictReader(f, delimiter="\t")))
    print("\n".join(bad) or "the results fit modules.tsv"); sys.exit(bool(bad))
