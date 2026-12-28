#!/usr/bin/env python3
"""All tables of the project in one spreadsheet, all-tables.xlsx in the main project folder, with one page for each table (d, 2026-12-28:
'convert every table into a single spreadsheet with one tsv per page [...] i want no agent to read it or write to it. it should be handled
entirely programmatically. i will read it for convenience sometimes').

  .venv/bin/python data/spreadsheet.py                   make it, if a table has changed since the last time
  .venv/bin/python data/spreadsheet.py --output FILE     make it somewhere else, to try something. In a worktree, only this works
  python3 data/spreadsheet.py --install                  let Git run it by itself, after every merge, commit and change of branch in the main folder

The tables are the source, and the spreadsheet is only a copy for reading: nothing is ever read back from it, and git ignores it.
- 'Every table' means every .tsv and .csv file that git knows. Tables that a script keeps only on this Mac aren't in it.
- Three folders hold a table for each module or repo (COLLECTIONS). Each folder becomes one page, with the name of the file in the first column.
  More than 1000 pages would be of no use to anybody.
- Every value stays text, exactly as in the table, so 0805 doesn't turn into 805 and nothing is taken for a formula.
- What Excel can't hold is named on the first page, 'contents': cells over 32,767 characters are cut, and control characters are replaced.
What happened in the last run by itself is in .measure/all-tables.log. If a run fails, the last spreadsheet stays as it is."""
import collections, csv, datetime, fcntl, hashlib, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
csv.field_size_limit(10**9)
NAME = "all-tables.xlsx"; LONGEST = 32767; ROWS = 1048576
COLLECTIONS = {"data/components/current/generated-boms/": "generated BOMs", "data/components/current/saved/": "saved components", "data/derived-boms/": "derived BOMs (old)"}
FIRST = ["eurorack-open-source.csv", "data/modules.tsv"]
HOOKS = ("post-merge", "post-commit", "post-checkout"); MARK = "# made by data/spreadsheet.py --install"
HOOK = f"""#!/bin/sh
{MARK}. In the main project folder, it brings {NAME} up to date in the background. It never holds up git
[ "$(git rev-parse --absolute-git-dir)" = "$(cd "$(git rev-parse --git-common-dir)" && pwd -P)" ] || exit 0
[ -f data/spreadsheet.py ] && [ -x .venv/bin/python ] || exit 0
mkdir -p .measure
nohup .venv/bin/python data/spreadsheet.py > .measure/all-tables.log 2>&1 < /dev/null &
exit 0
"""

def git(*a): return subprocess.run(["git", *a], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout.decode()
def common(): return os.path.realpath(os.path.join(ROOT, git("rev-parse", "--git-common-dir").strip()))
def tables(): return [f for f in git("ls-files", "-z", "*.tsv", "*.csv").split("\0") if f and os.path.isfile(os.path.join(ROOT, f))]

def rows_of(text, delimiter):
    """the rows of a table. Some are written with the quoting of the csv format, in others a quotation mark is only a character. It is the csv
    format if writing the rows again gives exactly the same text"""
    class Same(list):
        def write(self, s): self.append(s)
    text = text.replace("\r\n", "\n")
    try: quoted = list(csv.reader(text.splitlines(True), delimiter=delimiter, strict=True))
    except csv.Error: quoted = None
    if quoted is not None:
        out = Same(); csv.writer(out, delimiter=delimiter, lineterminator="\n").writerows(quoted)
        if delimiter == "," or "".join(out).rstrip("\n") == text.rstrip("\n"): return quoted
    return [l.split(delimiter) for l in text.rstrip("\n").split("\n")] if text else []

def read(f):
    with open(os.path.join(ROOT, f), encoding="utf-8", newline="") as h: return rows_of(h.read(), "," if f.endswith(".csv") else "\t")

def pages(files):
    """[(name of the page, what it is made from, [files])], the big table first. A name has at most 31 characters and exists once"""
    single = [f for f in files if not f.startswith(tuple(COLLECTIONS))]; single.sort(key=lambda f: (FIRST.index(f) if f in FIRST else len(FIRST), os.path.basename(f), f))
    base = lambda f: os.path.splitext(os.path.basename(f))[0]; often = collections.Counter(base(f).lower() for f in single); used = {"contents"}; out = []
    def add(name, what, F):
        name = re.sub(r"[\[\]:*?/\\]", "-", name)[:31]; n = 2; new = name
        while new.lower() in used: new = f"{name[:31 - len(str(n)) - 1]} {n}"; n += 1
        used.add(new.lower()); out.append((new, what, F))
    for f in single: add(base(f) if often[base(f).lower()] == 1 else f"{base(f)} ({os.path.basename(os.path.dirname(f))})", f, [f])
    for folder, name in COLLECTIONS.items():
        if F := sorted(f for f in files if f.startswith(folder)): add(name, f"{folder} ({len(F)} files)", F)
    return out

def content(files, folder=None):
    """header and rows of a page. For a folder, the columns of all its tables, and in front the name of the file"""
    if not folder: R = read(files[0]); return (R[0] if R else []), R[1:]
    columns = {}; rows = []
    for f in files:
        R = read(f)
        for i, c in enumerate(R[0] if R else []): columns.setdefault(c, len(columns))
        for r in R[1:]: rows.append((f[len(folder):], {columns[c]: v for c, v in zip(R[0], r)}))
    return ["file", *columns], [[f, *(d.get(i, "") for i in range(len(columns)))] for f, d in rows]

def write(target):
    import sheets; sheets.require(".xlsx")
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE as CONTROL
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter as letter
    book = Workbook(write_only=True); bold = Font(bold=True); first = book.create_sheet("contents"); P = pages(tables())
    def start(sheet, widths):
        for i, w in enumerate(widths, 1): sheet.column_dimensions[letter(i)].width = w
    def cell(sheet, v, font=None):
        if not font and v[:1] not in ("=", "#"): return v or None      # openpyxl takes these two for a formula or an error
        c = WriteOnlyCell(sheet, v); c.data_type = "s"
        if font: c.font = font
        return c
    start(first, (34, 62, 10, 10, 60))
    first.append([f"All tables of the project, for reading. Made by data/spreadsheet.py on {datetime.datetime.now():%Y-%m-%d at %H:%M}. Changes made here are lost, because the tables are the source."]); first.append([])
    first.append([cell(first, h, bold) for h in ("page", "made from", "rows", "columns", "what is different from the table")])
    for name, what, F in P:
        head, rows = content(F, next((c for c in COLLECTIONS if F[0].startswith(c)), None)); sheet = book.create_sheet(name); sheet.freeze_panes = "A2"; cut = changed = 0
        wide = max([len(head), *map(len, rows)]) if head or rows else 0; some = [head] + rows[:200]
        start(sheet, [min(60, max(8, 2 + max((len(r[i].split("\n")[0]) for r in some if i < len(r)), default=0))) for i in range(wide)])
        if wide: sheet.auto_filter.ref = f"A1:{letter(wide)}{min(len(rows) + 1, ROWS)}"
        for n, r in enumerate([head, *rows[:ROWS - 1]]):
            line = []
            for v in r:
                if len(v) > LONGEST: v = v[:LONGEST]; cut += 1
                if CONTROL.search(v): v = CONTROL.sub("\ufffd", v); changed += 1
                line.append(cell(sheet, v, None if n else bold))
            sheet.append(line)
        notes = [t for t in (cut and f"{cut} cells are cut after {LONGEST} characters", changed and f"{changed} cells had control characters", len(rows) >= ROWS and f"only the first {ROWS - 1} of {len(rows)} rows") if t]
        first.append([name, what, len(rows), wide, "; ".join(notes)])
    new = f"{target}.new"
    try: book.save(new); os.replace(new, target)
    finally:
        if os.path.exists(new): os.remove(new)
    return len(P)

def state():
    """changes when a table or this script changes"""
    h = hashlib.sha256()
    for f in sorted(tables()) + [os.path.relpath(os.path.abspath(__file__), ROOT)]: s = os.stat(os.path.join(ROOT, f)); h.update(f"{f}\0{s.st_size}\0{s.st_mtime_ns}\n".encode())
    return h.hexdigest()

def install():
    folder = os.path.join(common(), "hooks"); os.makedirs(folder, exist_ok=True)
    foreign = [h for h in HOOKS if os.path.exists(p := os.path.join(folder, h)) and MARK not in open(p, encoding="utf-8").read()]
    if foreign: sys.exit(f"spreadsheet.py: STOPPED, nothing was installed. These hooks are already used for something else: {', '.join(foreign)}")
    for h in HOOKS:
        p = os.path.join(folder, h)
        with open(p, "w", encoding="utf-8") as f: f.write(HOOK)
        os.chmod(p, 0o755)
    print(f"installed: Git now keeps {NAME} in the main project folder up to date")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--install"]: install(); sys.exit()
    if len(a) == 2 and a[0] == "--output": print(f"{write(os.path.abspath(a[1]))} pages in {a[1]}"); sys.exit()
    if a: sys.exit(__doc__)
    if os.path.dirname(common()) != os.path.realpath(ROOT): sys.exit(f"spreadsheet.py: nothing was made. {NAME} is only made in the main project folder. To try something here: --output FILE")
    os.nice(10); os.makedirs(os.path.join(ROOT, ".measure"), exist_ok=True); target = os.path.join(ROOT, NAME); last = os.path.join(ROOT, ".measure/all-tables.state")
    with open(os.path.join(ROOT, ".measure/all-tables.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX); now = state()      # a second run waits, and then usually has nothing left to do
        if os.path.exists(target) and os.path.exists(last) and open(last).read() == now: print("no table has changed"); sys.exit()
        n = write(target)
        with open(last, "w") as f: f.write(now)
    print(f"{n} pages in {NAME}, {datetime.datetime.now():%Y-%m-%d %H:%M}")
