#!/usr/bin/env python3
# KEEP THIS FILE: the component program needs it (data/components/fill_input.py imports it), and so does docker/run.sh.
"""The one place scripts get a file of a maker's repo from (d, 2026-12-22; GitHub issue #1 part 2).

  python3 data/repofile.py REPO REF PATH          the file's bytes on stdout
  python3 data/repofile.py --size REPO REF PATH   its size in bytes (nothing downloaded: a file on disk, else an HTTP HEAD)
  python3 data/repofile.py --index [REPO...]      fetch the hash lists of the pinned commits (default: every table repo)
  python3 data/repofile.py --stats                what the store holds
  python3 data/repofile.py --check                exit 3 with a message when the store or the backup is not where it was (see ready)
  python3 data/repofile.py --new-store            start an empty store, on purpose
  exit codes: 0 found, 22 no such file at that commit, 4 skipped (addressed to AI agents), 1 could not be fetched
In Python: get(repo, ref, path) -> bytes, or raises Missing / Skipped / Failed; get_or_none() reports those and returns None.

Order: (1) the private backup, only ever opened for reading, (2) the local store, (3) a download, kept in the store - except
images and zips over 5 MB, which are not kept (d, 2026-12-22). Only what a script asks for is ever fetched.
A file is identified by its git blob hash in the pinned commit and checked against it on every use, so moving a pin fetches
only what changed and a wrong or damaged copy is never used. Hash lists: <store>/trees/<owner>/<repo>@<ref>, one git clone
without file contents per pin. The store only ever ADDS files (written to a temporary name, then linked into place; an
existing file is never replaced or removed), named by hash and not by path: a maker's CLAUDE.md must not sit in a folder an
agent reads. Failed downloads are never stored and never read as an empty file.
PDFs and pictures over 20 MB are left out: never downloaded, and not in the backup (d, 2026-12-27). See left_out() and data/large-files.tsv.
Files addressed to AI agents are refused by PATH alone, before anything is opened (d, 2026-12-22). Nobody opens one to decide.

Settings (environment): EURORACK_STORE and EURORACK_BACKUP, folders; 'none' switches one off. Defaults: .file-store in the
main checkout (shared by its worktrees), and BACKUP below. With both off every file is downloaded, as before 2026-12-22.
Runs with python3 -S -E: standard library only."""
import hashlib, os, sys, threading
BACKUP = os.path.expanduser("~/Documents/Codex/2026-10-20/new-chat-4/work/run20/stages/stage3")
HERE = os.path.dirname(os.path.abspath(__file__))

class Missing(Exception): code = 22   # the commit has no such file
class Skipped(Exception): code = 4    # addressed to AI agents
class Failed(Exception): code = 1     # says nothing about the file
class LeftOut(Skipped): code = 4      # a PDF or picture over 20 MB

NAMES = {"claude.md", "claude.local.md", "agents.md", "agent.md", "gemini.md", "skill.md", "llms.txt", "llms-full.txt", ".mcp.json",
         ".cursorrules", ".windsurfrules", ".clinerules", "copilot-instructions.md", "skills-lock.json"}
SUFFIX = ("agents.md", ".instructions.md", ".prompt.md", ".mdc", ".agent.md", ".chatmode.md", "ai_directive.md")
DIRS = {".claude", ".cursor", ".codex", ".agents", ".windsurf", ".clinerules", ".roo", ".gemini", ".continue", "skills"}
TEXTS_IN, TEXTS = {"ai"}, (".md", ".txt")     # texts that lie directly in a folder with this name
def for_agents(path):
    p = path.lower().split("/")
    return (p[-1] in NAMES or p[-1].endswith(SUFFIX) or any(x in DIRS or x.startswith(".aider") for x in p[:-1]) or p[-1].startswith(".aider")
            or len(p) > 1 and p[-2] in TEXTS_IN and p[-1].endswith(TEXTS)   # not the whole folder: AI can stand for Adobe Illustrator
            or any(a == ".github" and b in ("prompts", "instructions", "agents", "skills", "chatmodes") for a, b in zip(p, p[1:]))
            or any(a == "docs" and b == "agents" for a, b in zip(p, p[1:-1])))

# d, 2026-12-27: 'PDFs and images over 20 MB should be excluded and announced as such in the output of the code that an agent would read, and other
# files over 20 MB such as gerbers should still be included, but the file output should indicate that they are large.' This is the only place with
# the rule. Whoever knows the size gives it. Without a size, data/large-files.tsv decides: backup_files.py writes the files there that our tables
# would need, and a 'yes' in its column 'keep' is an exception, with the reason. get() needs neither: the download stops when the file is too big.
LARGE = 20_000_000
PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".heic")
LARGE_LIST = os.path.join(HERE, "large-files.tsv"); LARGE_COLS = ["repo", "path", "fingerprint", "bytes", "keep", "reason"]; _large = {}
def large_files():
    """(repo, path) -> its line in data/large-files.tsv"""
    if LARGE_LIST not in _large:
        L = [l.split("\t") for l in (_read(LARGE_LIST) or b"").decode("utf-8").splitlines()[1:]]
        bad = [l[:2] for l in L if len(l) != len(LARGE_COLS) or l[4] not in ("", "yes") or l[4] and not l[5].strip()]
        if bad: raise SystemExit(f"repofile.py: STOPPED, data/large-files.tsv needs {len(LARGE_COLS)} columns, and a reason for each 'yes': {bad[:3]}")
        _large[LARGE_LIST] = {(l[0], l[1]): dict(zip(LARGE_COLS, l)) for l in L}
    return _large[LARGE_LIST]
def may_be_left_out(repo, path): return path.lower().endswith((".pdf",) + PICTURES) and large_files().get((repo, path), {}).get("keep") != "yes"
def left_out(repo, path, size=None, h=None):
    """is this a PDF or picture over 20 MB, and no exception? h: the file's hash, if known, because another version can be smaller"""
    if not may_be_left_out(repo, path): return False
    if size is not None: return size > LARGE
    x = large_files().get((repo, path)); return bool(x) and (h is None or x["fingerprint"] == h)
def _leave_out(repo, path): return LeftOut(f"{repo} {path}: a PDF or picture over 20 MB (exceptions: data/large-files.tsv)")

_lost = [None]   # a worktree whose main checkout cannot be reached
def _main_checkout():
    """the main checkout's folder: a worktree's .git is a file naming it (no git process needed)"""
    top = os.path.dirname(HERE); g = os.path.join(top, ".git")
    if os.path.isfile(g):
        d = open(g).read().split("gitdir:", 1)[-1].strip()
        if "/.git/worktrees/" in d:
            if os.path.isdir(d.split("/.git/worktrees/")[0]): return d.split("/.git/worktrees/")[0]
            _lost[0] = d.split("/.git/worktrees/")[0]
    return top
def _setting(name, default):
    v = os.environ.get(name) or default
    return None if v == "none" else v
STORE = _setting("EURORACK_STORE", os.path.join(_main_checkout(), ".file-store"))
BACK = _setting("EURORACK_BACKUP", BACKUP)
if BACK and not os.path.isfile(os.path.join(BACK, "ASSET-MANIFEST.json")):
    if os.environ.get("EURORACK_BACKUP"): sys.exit(f"repofile.py: EURORACK_BACKUP holds no backup (no ASSET-MANIFEST.json): {BACK}")   # asked for by name: say so
    BACK = None

_ready = [False, False]; _said = threading.Lock()
def ready():
    """A new copy of the repo has no store: start one and say so. But stop before anything is downloaded when there should be one -
    EURORACK_STORE names it, or this is a worktree whose main checkout is out of reach (a container started without
    docker/run.sh) - or when the backup it was used with is gone: everything would be downloaded again unseen (d, 2026-12-22)"""
    if _ready[0] or not STORE: return
    mark = os.path.join(STORE, "used-with-backup"); why = None
    git = os.path.join(_main_checkout(), ".git"); had = os.path.join(git, "file-store-used-with-backup")   # outlives the store; a new clone has none
    if not os.path.isdir(os.path.join(STORE, "trees")):
        if os.environ.get("EURORACK_STORE") or _lost[0] or (not BACK and os.path.exists(had) and os.environ.get("EURORACK_BACKUP") != "none"):
            why = f"no file store at {STORE}" + ("" if BACK else ", and no backup") + ". If a new, empty one is right: python3 data/repofile.py --new-store"
        else:
            with _said:
                if not os.path.isdir(os.path.join(STORE, "trees")):
                    os.makedirs(os.path.join(STORE, "trees"), exist_ok=True)
                    print(f"note: new file store at {STORE}: " + ("files the backup lacks are" if BACK else "there is no backup, so all files are") +
                          " downloaded the first time a script needs them", file=sys.stderr, flush=True)
    elif not BACK and os.path.exists(mark) and os.environ.get("EURORACK_BACKUP") != "none":
        why = "the backup this store was used with is not there. If going on without it is right: set EURORACK_BACKUP=none"
    if why:
        with _said:   # once, however many threads ask
            if not _ready[1]: _ready[1] = True; print(f"repofile.py: STOPPED, nothing downloaded: {why}\n  In the Linux container, start with docker/run.sh, which connects both.", file=sys.stderr, flush=True)
        sys.exit(3)
    if BACK:
        if not os.path.exists(mark): _add(mark, b"")
        if os.path.isdir(git) and not os.path.exists(had): _add(had, b"")
    _ready[0] = True

def blob_hash(d): return hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest()
def _read(p):
    try:
        with open(p, "rb") as f: return f.read()
    except (FileNotFoundError, NotADirectoryError): return None
def _add(path, data):
    """add a file whole or not at all; one already there is left as it is"""
    if os.path.exists(path): return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "wb") as f: f.write(data)
    try: os.link(tmp, path)
    except FileExistsError: pass
    finally: os.unlink(tmp)

# ---------- hash lists ----------
_lock = threading.Lock(); _locks = {}; _trees = {}
def _git(*a):
    import subprocess
    return subprocess.run(["git", "-c", "credential.helper=", *a], stdin=subprocess.DEVNULL, capture_output=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
def _clone_list(repo, ref):
    """ls-tree of the pinned commit; None when the repo is gone"""
    import shutil, tempfile
    d = tempfile.mkdtemp()
    try:
        for depth in (["--depth", "1"], []):   # the pin is usually the newest commit; else every commit's lists
            r = _git("clone", "-q", "--filter=blob:none", "--no-checkout", *depth, f"https://github.com/{repo}", f"{d}/c")
            if r.returncode:
                e = r.stderr.decode("utf-8", "replace")
                if "not found" in e.lower() or "could not read Username" in e: return None
                raise Failed(f"{repo}: git clone: {e.strip()[-200:]}")
            full = _git("-C", f"{d}/c", "rev-parse", "--verify", "-q", ref + "^{commit}")
            if full.returncode == 0:
                full = full.stdout.decode().strip(); r = _git("-C", f"{d}/c", "ls-tree", "-r", "-z", full)
                if r.returncode: raise Failed(f"{repo}@{ref}: git ls-tree: {r.stderr.decode('utf-8', 'replace')[-200:]}")
                L = [x.split(b"\t", 1) for x in r.stdout.split(b"\0") if x]
                return b"# " + full.encode() + b"\n" + b"".join(m.split()[2] + b"\t" + p + b"\n" for m, p in L if m.split()[1] == b"blob" and b"\n" not in p)
            shutil.rmtree(f"{d}/c")
        raise Failed(f"{repo}: commit {ref} is not on any branch of the repo")
    finally: shutil.rmtree(d, ignore_errors=True)
def _backup_list(repo, ref):
    """a repo gone from GitHub (p186, p235): the backup's own record of the pinned commit, which may lack files"""
    if not BACK: return None
    import json
    L = [x for x in json.load(open(os.path.join(BACK, "ASSET-MANIFEST.json"), encoding="utf-8"))
         if x.get("source_repo") == repo and x.get("source_git_blob") and x["source_pin"].startswith(ref)]
    if L: return (f"# {L[0]['source_pin']} partial: repo gone, from the backup's manifest\n" + "".join(f"{x['source_git_blob']}\t{x['source_path']}\n" for x in L)).encode()
def tree(repo, ref):
    """the pinned commit's hash list as bytes, or None (repo gone and not in the backup)"""
    with _lock: lk = _locks.setdefault((repo, ref), threading.Lock())
    with lk:
        if (repo, ref) in _trees: return _trees[repo, ref]
        p = os.path.join(STORE, "trees", f"{repo}@{ref}"); t = _read(p)
        if t is None:
            t = _clone_list(repo, ref) or _backup_list(repo, ref)
            if t is not None: _add(p, t)
        _trees[repo, ref] = t
        return t
def _hash_of(t, path):
    i = t.find(b"\t" + path.encode("utf-8", "surrogateescape") + b"\n")
    return t[i - 40:i].decode() if i > 0 else None

# ---------- the backup, by hash ----------
_bidx = [None]
def _backup_by_hash(h):
    """a file of another repo or path with the same contents. The list is derived from the manifest, once per manifest"""
    with _lock:
        if _bidx[0] is None:
            m = os.path.join(BACK, "ASSET-MANIFEST.json"); s = os.stat(m)
            p = os.path.join(STORE, "backup-index", f"{s.st_size}-{s.st_mtime_ns}"); b = _read(p)
            if b is None:
                import json
                b = "".join(f"{x['source_git_blob']}\t{x['destination']}\n" for x in json.load(open(m, encoding="utf-8")) if x.get("source_git_blob")).encode()
                _add(p, b)
            _bidx[0] = b"\n" + b
    i = _bidx[0].find(b"\n" + h.encode() + b"\t")
    return None if i < 0 else os.path.join(BACK, _bidx[0][i + 42:_bidx[0].index(b"\n", i + 1)].decode())
def _on_disk(repo, path, h):
    """(bytes, blob path) of a checked copy, else (None, where a download goes)"""
    if BACK:
        for find in (lambda: os.path.join(BACK, "sources", repo, path), lambda: _backup_by_hash(h)):
            p = find(); d = _read(p) if p else None
            if d is not None and blob_hash(d) == h: return d, None
    q = os.path.join(STORE, "blobs", h[:2], h); d = _read(q)
    if d is not None and blob_hash(d) != h: raise Failed(f"{repo} {path}: the stored copy is damaged - move it away and run again: {q}")
    return d, q

def _keep(path, d):
    """images and zips over 5 MB are used but not kept (d, 2026-12-22): one the backup lacks is downloaded each time"""
    p = path.lower()
    return not (p.endswith(PICTURES) or p.endswith(".zip") and len(d) > 5_000_000)

# ---------- downloading ----------
def _url(repo, ref, path):
    import urllib.parse
    return f"https://raw.githubusercontent.com/{repo}/{ref}/{urllib.parse.quote(path)}"
def _download(repo, ref, path):
    import subprocess, time
    u = _url(repo, ref, path); why = ""; limit = ["--max-filesize", str(LARGE)] if may_be_left_out(repo, path) else []
    for n in range(4):
        if n: time.sleep(2 ** n)
        try: r = subprocess.run(["curl", "-sS", "-m", "120", *limit, "-w", "\n%{http_code}", u], stdin=subprocess.DEVNULL, capture_output=True)
        except FileNotFoundError: raise Failed("curl is not installed")
        body, _, code = r.stdout.rpartition(b"\n"); code = code.decode("ascii", "replace")
        # bigger than --max-filesize: curl stops before anything comes, with code 63, but with 56 on macOS (HTTP/2)
        if limit and (r.returncode == 63 or b"file size exceeded" in r.stderr or len(body) > LARGE): raise _leave_out(repo, path)
        if r.returncode == 0 and code == "200": return body
        if r.returncode == 0 and code in ("404", "410"): raise Missing(f"{repo} {path}: HTTP {code} at {ref}")
        why = f"curl {r.returncode}, HTTP {code}"
    raise Failed(f"{repo} {path}: {why}")

def _pinned(ref): return len(ref) >= 7 and all(c in "0123456789abcdef" for c in ref)   # a branch name can move: never stored
def get(repo, ref, path):
    if for_agents(path): raise Skipped(f"{repo} {path}: addressed to AI agents, not opened")
    ready(); t = tree(repo, ref) if STORE and _pinned(ref) else None
    if t is None: return _download(repo, ref, path)
    h = _hash_of(t, path)
    if h is None:
        if b" partial:" in t[:60]: return _download(repo, ref, path)
        raise Missing(f"{repo} {path}: not in commit {ref}")
    if left_out(repo, path, h=h): raise _leave_out(repo, path)
    d, q = _on_disk(repo, path, h)
    if d is None:
        d = _download(repo, ref, path)
        if blob_hash(d) != h: raise Failed(f"{repo} {path}: the download does not match the commit's hash")
        if _keep(path, d): _add(q, d)
    return d
def get_or_none(repo, ref, path):
    """get(), with a line on stderr for a file that was skipped or could not be fetched. A missing file is just None"""
    try: return get(repo, ref, path)
    except Missing: return None
    except (Skipped, Failed) as e: say(e); return None
def here(repo, ref, path):
    """the file if a copy of it is on this computer, else None. Never downloads the file. Refuses the same files as get()"""
    if for_agents(path): raise Skipped(f"{repo} {path}: addressed to AI agents, not opened")
    t = tree(repo, ref); h = _hash_of(t, path) if t else None
    if h and left_out(repo, path, h=h): raise _leave_out(repo, path)
    return _on_disk(repo, path, h)[0] if h else None
NOTES = ("left out: ", "unreadable: ", "not fetched: ", "skipped: ", "note: ", "repofile.py: ")
def show_notes(err):
    """pass on a helper script's messages: a script that captures its helpers' output must not hide a skipped or unfetched file"""
    for l in dict.fromkeys(err.splitlines()):
        if l.startswith(NOTES): print(l, file=sys.stderr, flush=True)
def say(e): print(("left out: " if isinstance(e, LeftOut) else "skipped: " if isinstance(e, Skipped) else "not fetched: ") + str(e), file=sys.stderr, flush=True)
def size(repo, ref, path):
    if for_agents(path): raise Skipped(f"{repo} {path}: addressed to AI agents, not opened")
    ready(); t = tree(repo, ref) if STORE and _pinned(ref) else None; h = _hash_of(t, path) if t else None
    if h:
        d = _on_disk(repo, path, h)[0]
        if d is not None: return len(d)
    import subprocess
    r = subprocess.run(["curl", "-sSI", "-m", "30", _url(repo, ref, path)], stdin=subprocess.DEVNULL, capture_output=True, text=True); L = r.stdout.replace("\r", "").split("\n")
    code = ([l.split()[1] for l in L if l.startswith("HTTP/")] or ["none"])[-1]   # last status line: a proxy adds its own 200 first
    n = [l.split(":", 1)[1].strip() for l in L if l.lower().startswith("content-length:")]
    if code != "200" or not n: raise (Missing if code == "404" else Failed)(f"{repo} {path}: HTTP {code}")
    return int(n[-1])

def main(a):
    if a[:1] == ["--check"]: ready(); return 0
    if a[:1] == ["--new-store"]:
        if not STORE: sys.exit("no store")
        os.makedirs(os.path.join(STORE, "trees"), exist_ok=True); print("store:", STORE); return 0
    if a[:1] == ["--stats"]:
        if not STORE: sys.exit("no store")
        for k in ("blobs", "trees", "backup-index"):
            s = [os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(os.path.join(STORE, k)) for f in fs]
            print(f"{k}: {len(s)} files, {sum(s) / 1e6:.1f} MB")
        print("store:", STORE); print("backup:", BACK or "none"); return 0
    if a[:1] == ["--index"]:
        if not STORE: sys.exit("no store")
        ready(); import concurrent.futures as cf
        L = [l.rstrip("\r\n").split("\t") for l in open(os.path.join(HERE, "inventory.tsv"), encoding="utf-8")][1:]
        want = set(a[1:])
        if not want:
            L2 = open(os.path.join(HERE, "modules.tsv"), encoding="utf-8").read().split("\n"); i = L2[0].split("\t").index("repo")
            want = {x.split("\t")[i] for x in L2[1:] if x.count("\t") >= i}
        jobs = [(x[1], x[5]) for x in L if len(x) > 5 and x[1] in want and x[5]]; bad = 0
        def one(j):
            try: return j, tree(*j) is not None, "repo gone, not in the backup"
            except Failed as e: return j, False, str(e)
        with cf.ThreadPoolExecutor(8) as ex:
            for j, ok, why in ex.map(one, jobs):
                if not ok: bad += 1; print("no hash list:", j[0], "-", why, file=sys.stderr)
        print(f"hash lists: {len(jobs) - bad} of {len(jobs)} repos"); return 1 if bad else 0
    sz = a[:1] == ["--size"]
    if len(a) != 3 + sz: sys.exit(__doc__)
    try:
        if sz: print(size(*a[1:]))
        else: d = get(*a); sys.stdout.buffer.write(d); sys.stdout.buffer.flush()
    except Missing as e: return e.code
    except (Skipped, Failed) as e: say(e); return e.code
    except BrokenPipeError: os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
    return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
