#!/usr/bin/env python3
"""Safety rules of repofile.py, with a made-up repo, backup and store (no network): python3 data/repofile_test.py"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import repofile as R
T = tempfile.mkdtemp(); R.STORE, R.BACK = T + "/store", T + "/backup"; REF = "a" * 40; got = []
F = {"board.kicad_pcb": b"board", "copy.txt": b"same text", "front.jpg": b"photo", "big.zip": b"z" * 5_000_001, "small.zip": b"z", "docs/CLAUDE.md": b"x", "bad.sch": b"right"}
def put(p, d): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(d)
put(R.BACK + "/sources/o/r/board.kicad_pcb", b"board"); put(R.BACK + "/sources/other/repo/t.txt", b"same text"); put(R.BACK + "/sources/o/r/bad.sch", b"wrong")
json.dump([{"source_repo": "other/repo", "source_git_blob": R.blob_hash(b"same text"), "destination": "sources/other/repo/t.txt"}], open(R.BACK + "/ASSET-MANIFEST.json", "w"))
put(f"{R.STORE}/trees/o/r@{REF}", ("# x\n" + "".join(f"{R.blob_hash(d)}\t{p}\n" for p, d in F.items())).encode())
def fake(repo, ref, path): got.append(path); return F[path]
D0 = R._download; R._download = fake
def get(p): got.clear(); return R.get("o/r", REF, p) == F[p], len(got)
def fails(p, e):
    got.clear()
    try: R.get("o/r", REF, p)
    except e: return not got
    return False
before = sorted((p, os.stat(p).st_mtime_ns) for d, _, fs in os.walk(R.BACK) for p in (os.path.join(d, f) for f in fs))
ok = [("backup copy used", get("board.kicad_pcb") == (True, 0)), ("same contents in another backup repo used", get("copy.txt") == (True, 0)),
      ("backup copy with the wrong contents not used", get("bad.sch") == (True, 1)), ("... and kept in the store", get("bad.sch") == (True, 0)),
      ("small zip kept", (get("small.zip"), get("small.zip")) == ((True, 1), (True, 0))), ("image not kept", (get("front.jpg"), get("front.jpg")) == ((True, 1),) * 2),
      ("zip over 5 MB not kept", (get("big.zip"), get("big.zip")) == ((True, 1),) * 2), ("unknown path is missing, nothing downloaded", fails("nope.txt", R.Missing)),
      ("file for AI agents refused by path", fails("docs/CLAUDE.md", R.Skipped))]
def here_refuses(p):
    try: R.here("o/r", REF, p)
    except R.Skipped: return True
    return False
R._add(f"{R.STORE}/blobs/{R.blob_hash(b'x')[:2]}/{R.blob_hash(b'x')}", b"x"); got.clear()     # so there is a copy that could be opened
ok += [("only what is here: a copy is used", R.here("o/r", REF, "board.kicad_pcb") == b"board"), ("... nothing is downloaded", R.here("o/r", REF, "front.jpg") is None and not got),
       ("... and a file for AI agents is refused too", here_refuses("docs/CLAUDE.md"))]
q = f"{R.STORE}/blobs/{R.blob_hash(b'z')[:2]}/{R.blob_hash(b'z')}"; R._add(q, b"other"); ok.append(("stored file never replaced", open(q, "rb").read() == b"z"))
put(q, b"damaged"); ok.append(("damaged stored file stops the run", fails("small.zip", R.Failed)))
# ---------- PDFs and pictures over 20 MB (d 2026-12-27) ----------
R.LARGE_LIST = T + "/large.tsv"; big = R.blob_hash(b"big")
def listed(*L): put(R.LARGE_LIST, "".join("\t".join(l) + "\n" for l in [R.LARGE_COLS, *L]).encode()); R._large.clear()
listed(["o/r", "keep.pdf", big, "30000000", "yes", "why"], ["o/r", "front.jpg", R.blob_hash(b"photo"), "30000000", "", ""])
ok += [("over the limit: PDFs and pictures only", R.left_out("o/r", "a.PDF", 20_000_001) and R.left_out("o/r", "a.png", 20_000_001) and not R.left_out("o/r", "a.pdf", 20_000_000) and not R.left_out("o/r", "a.gbr", 90_000_000)),
       ("an exception stays", not R.left_out("o/r", "keep.pdf", 30_000_000)), ("without a size, the list decides", R.left_out("o/r", "front.jpg") and not R.left_out("o/r", "other.jpg")),
       ("another version of the file is another file", not R.left_out("o/r", "front.jpg", None, "0" * 40)), ("get() refuses one on the list", fails("front.jpg", R.LeftOut))]
listed(["o/r", "keep.pdf", big, "1", "yes", ""]); bad = False
try: R.large_files()
except SystemExit: bad = True
ok.append(("an exception without a reason stops the run", bad)); listed(["o/r", "keep.pdf", big, "30000000", "yes", "why"])
import subprocess; real = subprocess.run; calls = []
def curl(size, code=63, said=b""):
    def run(cmd, **k):
        calls.append(cmd); n = int(cmd[cmd.index("--max-filesize") + 1]) if "--max-filesize" in cmd else None
        return subprocess.CompletedProcess(cmd, code if n and size > n else 0, b"" if n and size > n else b"data\n200", said if n and size > n else b"")
    return run
def download(p, size, *how):
    subprocess.run = curl(size, *how); calls.clear()
    try: return D0("o/r", REF, p)
    except R.LeftOut: return "left out"
    finally: subprocess.run = real
ok += [("a download of a large PDF stops, without a second try", download("x.pdf", 30_000_000) == "left out" and len(calls) == 1), ("... also with the code that curl has on macOS", download("x.pdf", 30_000_000, 56, b"curl: (56) Maximum file size exceeded") == "left out" and len(calls) == 1), ("a small one comes", download("x.pdf", 1000) == b"data"),
       ("a large gerber comes", download("x.gbr", 30_000_000) == b"data"), ("an exception comes", download("keep.pdf", 30_000_000) == b"data")]
listed()
def broken(*a): raise R.Failed("no network")
R._download = broken; os.unlink(q); ok.append(("failed download is an error and is not stored", fails("small.zip", R.Failed) and not os.path.exists(q)))
R._download = lambda *a: b"<html>"; ok.append(("download with the wrong contents refused", fails("small.zip", R.Failed) and not os.path.exists(q)))
ok.append(("backup untouched", before == sorted((p, os.stat(p).st_mtime_ns) for d, _, fs in os.walk(R.BACK) for p in (os.path.join(d, f) for f in fs))))
def stops():
    R._ready[0] = False
    try: R.ready(); return False
    except SystemExit as e: return e.code == 3
S, B = R.STORE, R.BACK; os.environ.pop("EURORACK_BACKUP", None); sys.stderr = open(os.devnull, "w")
ok.append(("store and backup present: runs, and remembers the backup", not stops() and os.path.exists(S + "/used-with-backup")))
R.BACK = None; ok.append(("backup gone since: stops", stops())); os.environ["EURORACK_BACKUP"] = "none"; ok.append(("... unless it is switched off on purpose", not stops()))
R.STORE = T + "/elsewhere"
os.environ["EURORACK_STORE"] = R.STORE; ok.append(("named store missing: stops and makes none", stops() and not os.path.exists(R.STORE))); del os.environ["EURORACK_STORE"]
R._lost[0] = "/x"; ok.append(("main checkout out of reach: stops and makes none", stops() and not os.path.exists(R.STORE))); R._lost[0] = None
R._main_checkout = lambda: T; os.makedirs(T + "/.git"); os.environ.pop("EURORACK_BACKUP"); had = T + "/.git/file-store-used-with-backup"
open(had, "w").close(); ok.append(("store and backup both gone since: stops and makes none", stops() and not os.path.exists(R.STORE))); os.unlink(had)
ok.append(("new copy of the repo: starts a store by itself", not stops() and os.path.isdir(R.STORE + "/trees"))); R.STORE, R.BACK = S, B; sys.stderr = sys.__stderr__
import contextlib, io
e = io.StringIO()
with contextlib.redirect_stderr(e): R.show_notes("skipped: a/b CLAUDE.md: x\nnoise\nnot fetched: a/b c.csv: y\nskipped: a/b CLAUDE.md: x\n")
ok.append(("a helper's skipped / not fetched messages are passed on", e.getvalue() == "skipped: a/b CLAUDE.md: x\nnot fetched: a/b c.csv: y\n"))
AI = ["CLAUDE.md", "AMY_AGENTS.md", "a/agents.MD", ".claude/settings.json", "x/.agents/skills/y.json", ".github/prompts/a.md", "llms.txt", "a/b.mdc", ".mcp.json",
      "MODULE_AI_DIRECTIVE.md", "docs/x_ai_directive.md", "Demos/AI/README.md", "ai/notes.TXT"]
NOT = ["README.md", ".github/README.md", "bummbummgarage.github.io/index.md", "agent-orange/board.brd", "claude/board.kicad_pcb", ".github/workflows/a.yml",
       "panel/AI/front.ai", "AI/v1/README.md", "AI.md", "ai_directives.md", "MIDI/README.md", "AI/BOM.csv"]
ok.append(("paths for AI agents", all(map(R.for_agents, AI)) and not any(map(R.for_agents, NOT))))
for n, r in ok: print("ok  " if r else "FAIL", n)
sys.exit(not all(r for _, r in ok))
