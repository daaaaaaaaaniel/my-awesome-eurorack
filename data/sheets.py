#!/usr/bin/env python3
"""The one spreadsheet reader (xlsx / ods / xls). d, 2026-12-21: a spreadsheet must never read as empty because it could
not be read ('we shouldn't let this happen again': without openpyxl every .xlsx placement file had become an empty one).

  MissingTool  openpyxl / xlrd / soffice is not there -> the whole script stops (it is a SystemExit) and says what to do.
               Call require('.xlsx', '.xls', '.ods') before any output file is written.
  Unreadable   this one file is damaged -> the caller names it and the row keeps its previous result; never an empty table.

  python3 data/sheets.py --require .xlsx .ods     exit 3 with a message when a tool is missing (for shell scripts)
xl2tsv.py is the command-line form of rows(): exit 3 = tool missing, 4 = file unreadable, message on stderr."""
import io, os, re, shutil, subprocess, sys, tempfile, zipfile
EXT = re.compile(r"\.(xlsx|ods|xls)$", re.I)
HOW = "Run it in Docker (CLAUDE.md, 'Running on macOS') or with the .venv first on PATH: PATH=\"$PWD/.venv/bin:$PATH\". Nothing was written."

class MissingTool(SystemExit):
    def __init__(self, tool, ext):
        self.msg = f"STOPPED: {tool} is missing, so {ext} spreadsheets cannot be read. {HOW}"
        super().__init__(self.msg)
class Unreadable(Exception): pass

def soffice():
    return shutil.which("soffice") or shutil.which("libreoffice")
def require(*exts):
    """stop now if a tool these file types need is missing"""
    for e in exts:
        e = e.lower()
        if e in (".xlsx", ".ods"):
            try: import openpyxl
            except ImportError: raise MissingTool("the Python package openpyxl", e) from None
        if e == ".ods" and not soffice(): raise MissingTool("LibreOffice (soffice)", e)
        if e == ".xls":
            try: import xlrd
            except ImportError: raise MissingTool("the Python package xlrd", e) from None

def rows(name, data):
    """first sheet as lists of strings, blank rows left out; name gives the type, data the bytes"""
    ext = os.path.splitext(name)[1].lower(); require(ext)
    if not data: raise Unreadable(f"{name}: no bytes")
    try:
        if ext == ".xls":
            import xlrd
            sh = xlrd.open_workbook(file_contents=data, logfile=io.StringIO()).sheet_by_index(0)
            return [[str(c).strip() for c in sh.row_values(i)] for i in range(sh.nrows)]
        if ext == ".ods":
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "sheet.ods"); open(p, "wb").write(data)
                if not zipfile.is_zipfile(p): raise Unreadable(f"{name}: not an .ods file")   # soffice would import any text
                r = subprocess.run([soffice(), "--headless", f"-env:UserInstallation=file://{d}/profile", "--convert-to", "xlsx", "--outdir", d, p],
                                   capture_output=True, text=True, timeout=120)
                x = os.path.join(d, "sheet.xlsx")
                if not os.path.exists(x): raise Unreadable(f"{name}: soffice wrote nothing ({(r.stderr or r.stdout).strip()[:120]})")
                data = open(x, "rb").read()
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
        # empty rows are dropped while reading: an .ods can convert to a million of them, which filled Docker's memory and
        # killed the run without a message (L71/0x01_max261, 2026-12-21)
        out = []
        for r in ws.iter_rows(values_only=True):
            if any(c is not None for c in r):
                r = ["" if c is None else str(c).replace("\t", " ").replace("\n", " ").strip() for c in r]
                if any(r): out.append(r)
        return out
    except (Unreadable, MissingTool): raise
    except Exception as e: raise Unreadable(f"{name}: {type(e).__name__}: {str(e)[:120]}") from None

# the header row and its columns only: title rows above it hide the header from bom_parts.py, and some sheets have unrelated
# tables pasted to the right (Deftaudio pin lists)
HW = re.compile(r"^(qty|quantity|qnty|count|anzahl|designators?|references?|refs?|location|part ?(number|no\.?)?|value|description|footprint|package)$", re.I)
def table(name, data):
    rs = rows(name, data)
    hi = next((i for i, r in enumerate(rs[:15]) if sum(bool(HW.match(c)) for c in r) >= 2), 0)
    hdr = rs[hi] if rs else []
    last = max([j for j, c in enumerate(hdr) if c] or [len(hdr) - 1])
    for j in range(1, last + 1):   # a gap of 3+ empty header cells ends the table
        if not any(hdr[j:j+3]) and j + 3 <= last: last = j - 1; break
    return [r[:last + 1] for r in rs[hi:] if any(r[:last + 1])]

if __name__ == "__main__":
    if sys.argv[1:2] == ["--require"]:
        try: require(*sys.argv[2:])
        except MissingTool as e: print(e.msg, file=sys.stderr); sys.exit(3)
