#!/usr/bin/env python3
"""backup_files.py: the rule on made-up paths, and --add on a made-up backup (no network): python3 data/backup_files_test.py"""
import contextlib, io, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import repofile as R, backup_files as B
ok = []
def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()):
        try: return f(*a)
        except SystemExit as e: return "stopped" if e.code else "exit"

# ---------- the rule: path -> group taken, or None when it is left out ----------
TREE = """Mods/Jump/hardware/jump.kicad_pcb Mods/Jump/hardware/gerbers/drill.TXT Mods/Jump/hardware/gerbers/top.gtl Mods/Jump/panel/panel.kicad_pcb
Mods/Slow/slow.brd Mods/Wave/wave.sch Mods/Other/other.brd OLD/Kept/kept.kicad_pcb Old2/x.sch""".split()
def rule(p, ev=False, dirs=("Mods/Jump/hardware", "Mods/Slow", "Mods/Wave", "OLD/Kept"), repo="o/r"):
    t = {q: (1, "h", "100644") for q in TREE + [p]}; got = B.Repo(repo, t, set(dirs), {"Mods/Other"}).judge(p, ev); return got[1] if got[0] else None
D = "Mods/Jump/hardware/"
for p, want in {D + "jump.kicad_pcb": "design", D + "strip.diy": "design", D + "old eagle.dch": "design", D + "lib/x.kicad_mod": None, D + "x-cache.lib": None, "Mods/Wave/wave-cache.lib": "library", "Mods/Wave/lib/other.lib": None, D + "gerbers/drill.TXT": "gerbers",
                D + "bom/ibom.html": "partslist", D + "bill_of_materials.md": "document", D + "build guide.md": "document", D + "worklog.md": None, D + "part.step": None, D + "panel/front.step": None, D + "jump_panel.kicad_pcb": None, D + "front.kicad_pcb": "design", D + "jump_panelized.kicad_pcb": "design", D + "panel/gerbers/top.gtl": "gerbers", D + "photo.jpg": None, D + "vcf.ai": None, "Mods/Wave/WAVEFORMER/saw.pdf": "document", D + "waveforms.zip": None, D + "Schematic.png": "picture",
                D + "SCH_main.json": "json", D + "fabrication-toolkit-options.json": None, D + "firmware/updater.zip": None, D + "SUPRA firmware source 3.zip": None, D + "datasheets/tl072.pdf": None,
                D + "jump-backups/jump-2024.zip": None, D + "_autosave-jump.kicad_pcb": None, D + "old/jump.kicad_pcb": None, D + "LICENSE": "credits", D + "CLAUDE.md": None, D + ".claude/x.csv": None,
                "Mods/Jump/panel/panel.kicad_pcb": None, "Mods/Jump/back/back.kicad_pcb": "neighbours", "Mods/Other/other.brd": None, "gerbers/jump.zip": "archive", "OLD/Kept/kept.kicad_pcb": "design", "OLD/gone/x.kicad_pcb": None}.items():
    ok.append((f"rule: {p} -> {want or 'left out'}", rule(p) == want))
ok += [("evidence is taken whatever its type or folder", rule(D + "old/notes.html", True) == "evidence"), ("... but never a file for AI agents", rule(D + "AGENTS.md", True) is None)]
ok.append(("a repo with one table module: the folder beside it is taken", rule("back/back.kicad_pcb", dirs=("main",)) == "neighbours"))
take, leave = {}, {("o/r", "m/backup/a.kicad_sch"): ("automatic copies and hidden files", 1, "h", "100644")}
B.Repo("o/r", {"m/backup/a.kicad_sch": (1, "h", "100644")}, {"m"}, set()).only_copies(take, leave, "o/r"); ok.append(("a module's only schematic is kept though it is in a backup folder", list(take) == [("o/r", "m/backup/a.kicad_sch")]))

ok.append(("a panel the table names is taken", rule(D + "jump_panel.kicad_pcb", True) == "evidence"))

# ---------- hardware in another repo: only from module-files.tsv, never from a sentence ----------
def companions(files, inventory=(("m/hw", "abcdef1"), ("m/other", "abcdef2"))):
    lists = {"module-files.tsv": [{"module": i, "repo": r} for i, r in files], "inventory.tsv": [{"repo": r, "head_sha": h, "description": "git submodule of m/fw"} for r, h in inventory]}
    rows = [{"id": "p1", "repo": "m/fw", "notes": "Hardware: https://github.com/m/other"}, {"id": "p2", "repo": "m/two", "notes": ""}]; keep, B.tsv = B.tsv, lambda n: lists.get(n, [])
    try: return B.companion_repos(rows)
    except SystemExit as e: return str(e)
    finally: B.tsv = keep
ok += [("a repo in module-files.tsv that isn't the module's own is found, with its pin", companions([("p1", "m/fw"), ("p1", "m/hw")]) == ({"m/hw": "abcdef1"}, {"p1": {"m/hw"}})),
       ("a link in notes or a description in the inventory doesn't count", companions([("p1", "m/fw")]) == ({}, {})),
       ("a line of a module that isn't in the table doesn't count", companions([("p9", "m/hw")]) == ({}, {})),
       ("a repo with modules of its own keeps the pin of the table", companions([("p1", "m/two")]) == ({}, {"p1": {"m/two"}})),
       ("a repo without a commit in the inventory stops the script, by name", all("p1 in m/new" in companions([("p1", "m/new")], inv) for inv in ((), (("m/new", "NONE"),))))]

# ---------- adding ----------
T = tempfile.mkdtemp(); R.STORE, R.BACK = T + "/store", T + "/stages/backup"; PIN = "b" * 40; got = []
F = {"a.kicad_pcb": b"board", "sch.json": b'{"docType":"5","schematics":[]}', "other.json": b'{"a":1}', "lfs.zip": b"version https://git-lfs.github.com/spec/v1\n", "sub/b.sch": b"sheet", "SUB": b"clash", "bad.brd": b"right"}
def put(p, d): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(d)
def entry(p, d): return {"source_repo": "o/r", "source_pin": PIN, "source_path": p, "destination": "sources/o/r/" + p, "source_git_blob": R.blob_hash(d), "bytes": len(d), "sha256": B.hashlib.sha256(d).hexdigest(), "mode": "100644", "reasons": []}
first = entry("first.pdf", b"first"); put(R.BACK + "/sources/o/r/first.pdf", b"first"); MF = R.BACK + "/ASSET-MANIFEST.json"; put(MF, (json.dumps([first], ensure_ascii=False, indent=2) + "\n").encode())
put(f"{R.STORE}/trees/o/r@{PIN[:7]}", (f"# {PIN}\n" + "".join(f"{R.blob_hash(d)}\t{p}\n" for p, d in F.items())).encode())
def fake(repo, ref, p): got.append(p); return b"wrong" if p == "bad.brd" else F[p]
R._download = fake; M = lambda: json.load(open(MF)); had = lambda p: os.path.exists(R.BACK + "/sources/o/r/" + p)
def s(*names): return {"miss": {("o/r", p): ("design", len(F[p]), R.blob_hash(F[p]), "100644") for p in names}, "pins": {"o/r": PIN[:7]}, "have": {"o/r": {"first.pdf": first}}}
ok.append(("another number than d approved: stops, nothing written", quiet(B.add, s("a.kicad_pcb"), ["all"], 2) == "stopped" and not got and M() == [first]))
ok.append(("adds, and all entries match", quiet(B.add, s("a.kicad_pcb", "sch.json", "other.json", "lfs.zip", "sub/b.sch"), ["design"], 5) is True and [x["source_path"] for x in M()] == ["first.pdf", "a.kicad_pcb", "sch.json", "sub/b.sch"] and M()[0] == first))
ok.append(("a .json that is no design and a Git LFS note are not stored", not had("other.json") and not had("lfs.zip")))
ok.append(("... and are remembered", not B.settled("other.json", 7, R.blob_hash(F["other.json"])) and not B.settled("lfs.zip", 43, R.blob_hash(F["lfs.zip"]))))
ok.append(("the old manifest is kept", any(json.load(open(f"{T}/stages/{n}")) == [first] for n in os.listdir(T + "/stages") if n.startswith("ASSET-MANIFEST.before"))))
F["pic.png"], F["deep.png"] = b"pic", b"deep"; R._trees.clear(); os.unlink(f"{R.STORE}/trees/o/r@{PIN[:7]}"); put(f"{R.STORE}/trees/o/r@{PIN[:7]}", (f"# {PIN}\n" + "".join(f"{R.blob_hash(d)}\t{p}\n" for p, d in F.items())).encode())
later = [["pic.png"], ["deep.png"], []]
def again(): x = s(*later.pop(0)); x["miss"] = {k: ("referenced", *v[1:]) for k, v in x["miss"].items()}; return x
ok.append(("--add repeats itself until nothing new is found", quiet(B.add, s("pic.png") | {"miss": {}}, ["all"], 0, again) is True and had("pic.png") and had("deep.png") and not later))
R.LARGE = 5; R.LARGE_LIST = T + "/large.tsv"; F.update({"huge.pdf": b"123456", "huge.gbr": b"12345678", "big.jpg": b"123456789"}); R._trees.clear()
os.unlink(f"{R.STORE}/trees/o/r@{PIN[:7]}"); put(f"{R.STORE}/trees/o/r@{PIN[:7]}", (f"# {PIN}\n" + "".join(f"{R.blob_hash(d)}\t{p}\n" for p, d in F.items())).encode())
put(R.LARGE_LIST, ("\t".join(R.LARGE_COLS) + "\no/r\told.pdf\t-\t7\n").encode())
ok.append(("a PDF over the limit is never added", quiet(B.add, s("huge.pdf"), ["all"], 1) == "stopped" and not had("huge.pdf")))
ok.append(("other large files are added", quiet(B.add, s("huge.gbr"), ["all"], 1) is True and had("huge.gbr")))
import contextlib, io
def said(f, *a):
    e = io.StringIO()
    with contextlib.redirect_stdout(e): x = f(*a)
    return x, e.getvalue()
big = s("huge.pdf")["miss"]; x, e = said(B.check, {"miss": s("huge.gbr")["miss"], "big": big, "have": {"o/r": {"huge.pdf": 1}}, "evidence": {("o/r", "huge.pdf"): {"p1"}}})
ok.append(("--check names large files, and one that is left out isn't missing", x and "LEFT OUT, over 20 MB" in e and "It's still in the backup" in e and "LARGE, will be added" in e and "missing from the backup: 0" in e))
said(B.remember_large, {"big": big}); L = open(R.LARGE_LIST).read().splitlines()
ok.append(("a newly found one is written down, the others stay", len(L) == 3 and L[2] == "o/r\told.pdf\t-\t7" and L[1].startswith("o/r\thuge.pdf\t") and R.left_out("o/r", "huge.pdf")))
ok.append(("... only once", said(B.remember_large, {"big": big})[1] == "")); R.LARGE = 20_000_000
n = len(M()); ok.append(("a download that does not match the maker's hash is refused and reported", quiet(B.add, s("bad.brd"), ["all"], 1) is False and not had("bad.brd") and len(M()) == n))
ok.append(("a name that differs only in capitals from a folder is not written", quiet(B.add, s("SUB"), ["all"], 1) is True and len(M()) == n))
put(R.BACK + "/sources/o/r/bad.brd", b"someone else's"); quiet(B.add, s("bad.brd"), ["all"], 1); ok.append(("an existing file is never replaced", open(R.BACK + "/sources/o/r/bad.brd", "rb").read() == b"someone else's" and len(M()) == n))
ok.append(("--verify reports a file without an entry", quiet(B.verify) is False))
open(R.BACK + "/sources/o/r/bad.brd", "wb").write(b"right"); got.clear(); ok.append(("a run that was cut short is taken up: right file in place, only the entry is added", quiet(B.add, s("bad.brd"), ["all"], 1) is True and not got and len(M()) == n + 1))
open(R.BACK + "/sources/o/r/a.kicad_pcb", "wb").write(b"b0ard"); ok.append(("--verify reports a damaged file", quiet(B.verify) is False))
ok.append(("no temporary files left", not [f for d, _, fs in os.walk(R.BACK) for f in fs if ".adding" in f or f.endswith(".tmp")]))
# ---------- the reminder in generate.py: never stops it, never silent about a damaged list ----------
good = open(MF, "rb").read(); n = B.brief(); ok.append(("the reminder counts what is missing", n.startswith("note: ") and "WARNING" not in n))
def warns(what): b = B.brief(); return isinstance(b, str) and b.startswith("WARNING: ") and "\n" not in b and what in b
for name, d in {"cut off": b"{", "empty file": b"", "not text": b"\xff\xfe\x00", "an object": b"{}", "no entries": b"[]", "numbers": b"[1, 2]", "entries without names": b"[{}]", "a name that is no text": b'[{"destination": "x", "source_repo": 5, "source_path": "x"}]'}.items():
    put(MF, d); ok.append((f"a damaged list ({name}): the reminder says so and where", warns(MF)))
    ok.append((f"... and --check, --add, --verify stop", [quiet(B.backup), quiet(B.add, s("a.kicad_pcb"), ["all"], 1), quiet(B.verify)] == ["stopped"] * 3 and open(MF, "rb").read() == d))
os.unlink(MF); os.mkdir(MF); ok.append(("a list that can't be opened: the reminder says so", warns(MF))); os.rmdir(MF); put(MF, good)
keep, R.BACK, R.BACKUP, env = R.BACK, None, R.BACK, os.environ.pop("EURORACK_BACKUP", None)
ok.append(("the backup's folder is there but its list is gone: the reminder says so", warns(MF)))
R.BACKUP = T + "/none"; ok.append(("no backup on this machine: silent", B.brief() is None)); R.BACK = keep
if env is not None: os.environ["EURORACK_BACKUP"] = env
gone = B.modules()[0]["repo"]; B.scope._tree(gone); tree, B.scope._T[gone] = B.scope._T[gone], None; ok.append(("a missing file list in data/trees/ is named", gone in B.brief() and "WARNING" in B.brief())); B.scope._T[gone] = tree
real, B.evidence = B.evidence, lambda *a: 1 / 0; ok.append(("any other fault: the reminder says so", warns("ZeroDivisionError"))); B.evidence = real
# the whole look at the real table, with made-up lists of files (no network): it once stopped at the modules from web pages, which have no repo
B.backup = lambda: (B.collections.defaultdict(dict), {}); B.listing = lambda repo, ref: {}; B.settled = lambda *a: True
try: got = B.survey(); ok.append(("the real table gets past the check of the results", got["gone"] == [] and len(got["rows"]) < len(B.all_modules())))
except SystemExit as e: ok.append((f"the real table gets past the check of the results: {str(e)[:120]}", False))
for name, r in ok: print("ok  " if r else "FAIL", name)
bad = sum(not r for _, r in ok); print(f"{len(ok) - bad} of {len(ok)} ok"); sys.exit(1 if bad else 0)
