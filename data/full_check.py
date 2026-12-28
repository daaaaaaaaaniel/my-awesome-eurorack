#!/usr/bin/env python3
"""The full check (spec/components/switch.md, 'What is a full check?'): everything that has to be right before `main` moves.

  python3 data/full_check.py --site FOLDER    the folder with the branch `website`. Not needed if the website is in this folder
  python3 data/full_check.py --no-site        leave the website out
  --against REF                               the version to compare the table with (default: origin/main)
  --only 2,5                                  only these parts, to try something. Then it isn't a full check, and the last line says so

Runs on the Mac, takes about 30 minutes, and changes nothing in the repo. One line for each part. The details are in
.measure/full-check.txt, which git ignores. Exit code 1 if anything is wrong. A part that couldn't run counts as wrong."""
import argparse, collections, csv, fcntl, filecmp, glob, html, io, os, re, shutil, subprocess, sys, threading, time, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.chdir(ROOT); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import component_results as results, repofile
WORK = ".measure/full-check"; REPORT = ".measure/full-check.txt"; TABLE = "eurorack-open-source.csv"
PUBLISHED = "answers.tsv grades.tsv generated-boms.tsv generated-boms module-documents.tsv saved".split()
csv.field_size_limit(10**9); details = {}

def run(*cmd, cwd=None, env=None):
    p = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.returncode, p.stdout.decode("utf-8", "replace")
def git(*a, cwd=None):
    code, out = run("git", *a, cwd=cwd)
    if code: raise RuntimeError(f"git {a[0]}: {out.strip()[:200]}")
    return out
def container(*cmd): return run("docker/run.sh", *cmd)
def names(L, most=8): L = list(L); return ", ".join(L[:most]) + (f" and {len(L) - most} more" if len(L) > most else "")
def files(folder): return {os.path.relpath(os.path.join(d, f), folder) for d, _, F in os.walk(folder) for f in F if f != ".DS_Store"}

def only_one():
    """stops if another full check runs in this folder: both would use WORK, and one would delete the other's files (2026-12-27).
    The lock goes away by itself when the program ends, however it ends"""
    os.makedirs(".measure", exist_ok=True); f = open(".measure/full-check.lock", "w")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: sys.exit("full_check.py: STOPPED, nothing was checked. Another full check is running in this folder. Wait until it has finished")
    return f

# Each part returns (wrong, fine): what is wrong, as short texts, and a text for the case that nothing is.
def results_part(say):
    """1. the component program from nothing, and its results compared with those in the repo"""
    if os.path.exists(WORK): shutil.rmtree(WORK)
    os.makedirs(WORK)
    for step in (("fill_input.py", "--input", WORK + "/input"), ("update.py", "--input", WORK + "/input", "--output", WORK + "/results")):
        code, out = container("python3", "-B", "data/components/" + step[0], *step[1:]); say(out)
        if code: return [f"{step[0]} ended with an error"], ""
    new = {f for f in files(WORK + "/results") if f.split("/")[0] in PUBLISHED}
    old = {os.path.relpath(f, "data/components/current") for f in git("ls-files", "-z", "data/components/current").split("\0") if f}
    if not new: return ["the program wrote no results"], ""
    _, other, broken = filecmp.cmpfiles(WORK + "/results", "data/components/current", new & old, shallow=False)
    wrong = [(len(L), t, sorted(L)) for L, t in ((other + broken, "different"), (new - old, "not in the repo"), (old - new, "only in the repo")) if L]
    for _, t, L in wrong: say(t + ":\n  " + "\n  ".join(L))
    if not wrong: shutil.rmtree(WORK)
    return [f"{n} files {t}: {names(L, 3)}" for n, t, L in wrong], f"the same {len(new)} files as in the repo"

def tests_part(say):
    """2. all tests, by their exit codes"""
    T = [[t] for t in sorted(glob.glob("data/*_test.py"))] + [["spec/components/spec_test.py"], ["-m", "unittest", "discover", "-s", "data/components/tests"], ["data/by_hand.py"]]
    bad = []
    for t in T:
        code, out = container("python3", "-B", *t); say(f"--- {' '.join(t)}: exit code {code}\n{out[-3000:]}")
        if code or "Ran 0 tests" in out: bad.append(os.path.basename(t[-1]))
    return ([f"failed: {names(bad)}"] if bad else []), f"{len(T)} test runs"

def table_part(say):
    """3. generate.py builds the table without an error, and nothing in the repo changes"""
    wrong = []; dirty = git("status", "--porcelain").splitlines()
    if dirty: wrong.append(f"{len(dirty)} files aren't committed: {names([l[3:] for l in dirty], 3)}")
    before = {f: open(f, "rb").read() for f in (TABLE, "enrichment-audit.md")}
    code, out = run(sys.executable, "data/generate.py", "--table-only"); say(out)
    if code: wrong.append("generate.py ended with an error: " + out.strip()[:160].replace("\n", " "))
    for f, b in before.items():
        if open(f, "rb").read() != b: wrong.append(f"{f} isn't what generate.py builds"); open(f, "wb").write(b)
    return wrong, "the table in the repo is what generate.py builds"

def rows_of(ref):
    """id -> row of the table, at a commit or as it is here (None)"""
    text = lambda f: git("show", f"{ref}:{f}") if ref else open(f, encoding="utf-8", newline="").read()
    ids = [m["id"] for m in csv.DictReader(io.StringIO(text("data/modules.tsv")), delimiter="\t")]
    rows = list(csv.DictReader(io.StringIO(text(TABLE))))[1:]      # the first one is the legend
    if len(ids) != len(rows): raise RuntimeError(f"{ref or 'here'}: {len(rows)} rows in the table, {len(ids)} modules in modules.tsv")
    return dict(zip(ids, rows))

def answers_at(ref):
    """module -> its line in the results of the program, at a commit"""
    return {r["module"]: r for r in csv.DictReader(io.StringIO(git("show", f"{ref}:data/components/current/answers.tsv")), delimiter="\t", quoting=csv.QUOTE_NONE)}
def to_compare(now, last):
    """the answers by hand that differ from the program's, or rest on other evidence, if that wasn't so in `last`. What was so there has
    already been looked at. Also those that the program had taken over in `last` and has no answer for now (spec-post-beta.md, 'What if somebody has worked out the answer by hand?')"""
    state = lambda r: (r["answer"], r["program_answer"], r["compared"] if "compared" in r else "another answer")      # results from before 2026-12-28 don't have the column
    lost = lambda i, r: r["compared"] == "no answer from the program" and i in last and last[i].get("compared") == "same answer, same evidence"      # the program had taken over
    return [i for i, r in now.items() if lost(i, r) or r["compared"] in ("same answer, other evidence", "another answer") and (i not in last or state(r) != state(last[i]))]

def changes_part(say):
    """4. what has changed in the table. A lost answer or module is a fault; the rest is for people to look at"""
    a, b = rows_of(args.against), rows_of(None); wrong, said = [], []
    for t, L in (("lost modules", [i for i in a if i not in b]), ("lost answers", [i for i in a if i in b and a[i]["components"] and not b[i]["components"]]),
                 ("answers by hand whose document has changed", [i for i, r in results.answers().items() if r["look"]])):
        if L: wrong.append(f"{len(L)} {t}: {names(L)}"); say(f"{t}: {' '.join(L)}")
    both = [i for i in b if i in a]
    def tell(t, L):
        if L: said.append(f"{len(L)} {t}" + (f" ({names(L, 12)})" if len(L) < 13 else "")); say(f"{t}: {' '.join(L)}")
    now = results.answers(); L = to_compare(now, answers_at(args.against))
    if L: said.append(f"{len(L)} answers by hand to compare with the maker's documents: " + names([f"{i} ({now[i]['answer'] or 'blank'} by hand, {now[i]['program_answer'] or 'nothing'} by the program{', from other evidence' if now[i]['compared'] == 'same answer, other evidence' else ''})" for i in L])); say(said[-1])
    tell("new modules", [i for i in b if i not in a])
    tell("new answers", [i for i in both if b[i]["components"] and not a[i]["components"]])
    tell("changed answers", [i for i in both if a[i]["components"] and b[i]["components"] not in ("", a[i]["components"])])
    for c in list(dict.fromkeys(k for r in (next(iter(a.values())), next(iter(b.values()))) for k in r)):
        if c != "components": tell(f"other cells in '{c}'", [i for i in both if (a[i].get(c) or "") != (b[i].get(c) or "")])
    for i in both:
        for c in b[i]:
            if (a[i].get(c) or "") != b[i][c]: say(f"  {i} {c}: {(a[i].get(c) or '')[:150]!r} -> {b[i][c][:150]!r}")
    return wrong, ", ".join(said) or "no difference"

def private():
    """(what, pattern). The names of this Mac and of the backup are read here, so that they stand in no file of the repo"""
    home = os.path.expanduser("~"); P = [("e-mail address", r"[A-Za-z0-9._%+-]+@(?!(users\.noreply\.)?github\.com|anthropic\.com)[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.(com|org|net|de|at|ch|fr|nl|uk|eu|io|me|info|edu|se|no|it|es|jp|au|ca|us|dev|co)\b"),
        ("folder of a computer", r"/Users/[A-Za-z0-9]|[A-Z]:\\+Users\\|" + re.escape(home) + r"|\b" + re.escape(os.path.basename(home)) + r"\b"),
        ("key or token", r"gh[pousr]_[A-Za-z0-9]{30}|github_pat_\w{30}|sk-[A-Za-z0-9_-]{30}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|xox[abprs]-[\w-]{10}|BEGIN [A-Z ]*PRIVATE KEY"),
        ("session", r"\blocal_[0-9a-f]{8}-[0-9a-f]{4}|claude\.ai/code/session")]
    places = {os.path.realpath(p) for p in (repofile.BACK, repofile.BACKUP) if p} | {p for p in (repofile.BACK, repofile.BACKUP) if p}
    if places: P.append(("place of the backup", "|".join(re.escape(x) for p in places for x in (p, "/".join(p.split("/")[-2:])))))
    return [(w, re.compile(p)) for w, p in P]

def private_part(say):
    """5. nothing private in the commits that aren't on GitHub yet: texts, added lines, and the addresses of the authors"""
    refs = ["HEAD"] + ([git("rev-parse", "HEAD", cwd=args.site).strip()] if args.site else []); P = private(); found = collections.Counter()
    if not git("branch", "-r").strip(): raise RuntimeError("no copy of GitHub's branches here, so nobody knows what is on GitHub")
    new = git("rev-list", *refs, "--not", "--remotes=origin").split()
    for l in git("log", "--no-walk=unsorted", "--format=%h %ae %ce", *new).splitlines() if new else []:
        if any(not x.endswith(("@users.noreply.github.com", "noreply@github.com")) for x in l.split()[1:]): found["commits with another mail address"] += 1; say(l.split()[0] + " author or committer")
    if new:
        p = subprocess.Popen(["git", "log", "--no-walk=unsorted", "-p", "--cc", "--text", "--no-color", "--format=\1%h%n%B", *new], stdout=subprocess.PIPE); at = f = ""
        for l in p.stdout:
            l = l.decode("utf-8", "replace")
            if l[0] == "\1": at, f, text = l[1:].strip(), "its text", True; continue
            if l.startswith("diff --"): text = False
            if l.startswith("+++ "): f = l[6:].strip(); continue
            if text or re.match(r" ?\+", l):
                for w, r in P:
                    if r.search(l): found[w] += 1; say(f"{at} {f}: {w}")       # the thing itself isn't repeated
        if p.wait(): raise RuntimeError("git log ended with an error")
    return [f"{n} times: {w}" for w, n in found.items()], f"{len(new)} commits aren't on GitHub yet, nothing private in them"

def viewer_code(build):
    """the part of site/build.py that belongs to the KiCad viewer (its box on the page and kc-embed.js), or None if it can't be found"""
    found = re.search(r"^# ---- KiCanvas.*?(?=^# ----)", build, re.M | re.S)
    return found and found[0]

def viewer_changes(S, published="origin/website"):
    """what has changed in the viewer's code since the published website. Its test runs only then (d, 2026-12-28: 'i don't think we need to
    run it every time, but we can run it when we change the code for the viewer'). If this can't be told, that counts as a change"""
    changed = git("diff", "--name-only", published, "--", "site/kicanvas", cwd=S).split("\n")[:-1]
    old, new = viewer_code(git("show", published + ":site/build.py", cwd=S)), viewer_code(open(os.path.join(S, "site/build.py"), encoding="utf-8").read())
    return changed + (["the viewer's part of site/build.py"] if not old or old != new else [])

def site_part(say):
    """6. the website: its own tests, a page for each module, no dead link inside it, and its browser tests"""
    S = args.site or ROOT; D = os.path.join(S, "docs"); wrong = []
    if not os.path.exists(os.path.join(S, "site/build.py")): return ["the website isn't here: use --site FOLDER, or --no-site to leave it out"], ""
    other = [f for f in ("data/modules.tsv", "data/bom-links.tsv", "data/components-skips.tsv", TABLE) if open(f, "rb").read() != open(os.path.join(S, f), "rb").read()]
    mine, its = (dict(l.split("\t")[::-1] for l in git("ls-tree", "-r", "HEAD", "data/components/current", cwd=x).splitlines()) for x in (ROOT, S))
    if other or mine != its: wrong.append("it is built from other data than this folder has: " + names(other or ["the results of the program"]))
    code, built = run(sys.executable, "site/build.py", cwd=S); say(built)
    if code: return wrong + ["site/build.py ended with an error"], ""
    for f in sorted(glob.glob(os.path.join(S, "site/*_test.py"))):      # after the build, because developer_test.py reads the new pages (2026-12-28)
        code, out = run(sys.executable, f, cwd=S); say(out)
        if code: wrong.append(f"{os.path.basename(f)} failed: {out.strip().splitlines()[0][:200]}")
    wrong += [l[:200] for l in built.splitlines() if not l.startswith("wrote ")]
    ids = {m["id"]: m for m in csv.DictReader(open("data/modules.tsv", encoding="utf-8", newline=""), delimiter="\t")}; pages = {}; dead = []; n = 0
    for f in glob.glob(D + "/**/*.html", recursive=True):
        t = open(f, encoding="utf-8").read(); i = re.search(r"row <code>(p\d+)</code>", t)
        if i: pages[i[1]] = (os.path.basename(os.path.dirname(f)), t)
        for u in set(re.findall(r'(?:href|src|data-raw)="([^"#?:]+)(?=["#?])', re.sub(r"<script\b(?![^>]*\bsrc).*?</script>", "", t, flags=re.S))):
            if u.startswith("//"): continue
            n += 1; p = os.path.normpath(os.path.join(os.path.dirname(f), urllib.parse.unquote(html.unescape(u))))
            if not (os.path.isfile(p) or os.path.isfile(p + "/index.html")): dead.append(f"{os.path.relpath(f, D)} -> {u}")
    if dead: wrong.append(f"{len(dead)} dead links inside it: {names(dead, 2)}"); say("dead:\n  " + "\n  ".join(dead))
    if set(ids) != set(pages): wrong.append(f"modules without a page: {names(set(ids) - set(pages))}" if set(ids) - set(pages) else f"pages without a module: {names(set(pages) - set(ids))}")
    # the browser tests open a fixed choice of pages, without those whose repo is gone from GitHub (data/needs-ruling.tsv)
    gone = {l.split("\t")[0] for l in open("data/needs-ruling.tsv", encoding="utf-8") if "gone from GitHub" in l}
    P = [(s, t) for i, (s, t) in sorted(pages.items()) if i in ids and ids[i]["repo"] not in gone]
    pick = lambda what, most: (lambda L: [L[k * len(L) // most] for k in range(most)] if len(L) > most else L)([s for s, t in P if what in t])
    kinds = sorted({k for _, t in P for k in re.findall(r'class="bomfile"[^>]*data-kind="(\w+)"', t)})
    lib = os.environ.get("NODE_PATH") or os.path.join(os.path.dirname(os.path.abspath(git("rev-parse", "--git-common-dir").strip())), ".measure/playwright/node_modules")
    if not os.path.isdir(os.path.join(lib, "playwright")): return wrong + ["the browser tests couldn't run: no Playwright (NODE_PATH)"], ""
    viewer = viewer_changes(S); say("the viewer's code: " + ("changed: " + names(viewer) if viewer else "the same as on the published website, so viewer.test.js was left out"))
    tests = (("site/bomtest/bom.test.js", list(dict.fromkeys(s for k in kinds if k != "pdf" for s in pick(f'data-kind="{k}"', 5)))), ("site/bomtest/pdf.test.js", pick('data-kind="pdf"', 3)))
    if viewer: tests += (("site/kicanvas/test/viewer.test.js", pick('id="kicanvas"', 10)),)
    for t, L in tests:
        code, out = run("node", t, *L, cwd=S, env={"NODE_PATH": lib, "CHANNEL": os.environ.get("CHANNEL", "chrome")}); say(f"--- {t}: exit code {code}\n{out}")
        if code or not L or not re.search(r"^ok ", out, re.M): wrong.append(f"{os.path.basename(t)} failed: {names(re.findall(r'^FAIL (.{1,60})', out, re.M) or [out.strip()[-120:]], 3)}")
    return wrong, f"{len(pages)} pages, {n} links inside it, {len(kinds)} kinds of BOMs tried in the browser, " + ("and the KiCad viewer too" if viewer else "the KiCad viewer left out because its code hasn't changed")

PARTS = [("1 results", results_part), ("2 tests", tests_part), ("3 table", table_part), ("4 changes", changes_part), ("5 private things", private_part), ("6 website", site_part)]
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--site"); p.add_argument("--no-site", action="store_true"); p.add_argument("--against", default="origin/main"); p.add_argument("--only")
if __name__ == "__main__":
    args = p.parse_args(); lock = only_one(); start = time.time(); args.site = args.site and os.path.abspath(args.site); bad = []
    todo = [x for x in PARTS if (not args.only or x[0][0] in args.only.split(",")) and not (args.no_site and x[1] is site_part)]
    def one(name, part):
        L = details[name] = []
        try: wrong, fine = part(lambda s: L.append(str(s)))
        except Exception as e: wrong, fine = [f"couldn't run: {type(e).__name__}: {str(e)[:200]}"], ""
        if wrong: bad.append(name)
        print(f"{name}: " + ("WRONG. " + "; ".join(wrong) if wrong else "fine. " + fine) + (f". Also: {fine}" if wrong and part is changes_part and fine else ""), flush=True)
    first = threading.Thread(target=lambda: [one(*x) for x in todo if x[1] is results_part]); first.start()      # the long one, beside the others
    for x in todo:
        if x[1] is not results_part: one(*x)
    first.join(); os.makedirs(".measure", exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f: f.write("\n".join(f"===== {n}\n" + "\n".join(L) for n, L in sorted(details.items())))
    left = [n for n, _ in PARTS if n not in [t[0] for t in todo]]
    print(f"{'WRONG: ' + ', '.join(sorted(bad)) if bad else 'All fine'} at commit {git('rev-parse', '--short', 'HEAD').strip()}, {round((time.time() - start) / 60)} minutes."
          + (f" Left out: {', '.join(left)}." if left else "") + (" Not a full check." if args.only else "") + f" Details: {REPORT}")
    sys.exit(bool(bad))
