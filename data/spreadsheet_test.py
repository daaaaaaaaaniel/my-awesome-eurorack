"""Test of spreadsheet.py: how a table is read, the names of the pages, and a small spreadsheet that is written and read back. Run after a
change to it: python3 data/spreadsheet_test.py. Changes nothing in the project."""
import os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import spreadsheet as S
try: import openpyxl
except ImportError:
    venv = os.path.join(os.path.dirname(S.common()), ".venv/bin/python")
    if not os.path.exists(venv) or os.environ.get("AGAIN"): sys.exit("spreadsheet_test.py: STOPPED. The Python package openpyxl is missing, also in the .venv of the main project folder")
    os.environ["AGAIN"] = "1"; os.execv(venv, [venv, os.path.abspath(__file__)])
bad = []
def same(name, got, want):
    if got != want: bad.append(f"{name}: {got!r}, want {want!r}")
same("a plain table", S.rows_of("a\tb\n1\t2\n", "\t"), [["a", "b"], ["1", "2"]])
same("a quotation mark that is only a character", S.rows_of('a\tb\n"x" y\t2\n', "\t"), [["a", "b"], ['"x" y', "2"]])
same("a whole value in quotation marks that the csv format wouldn't need", S.rows_of('a\tb\n"x"\t2\n', "\t"), [["a", "b"], ['"x"', "2"]])
same("the quoting of the csv format, with a line break", S.rows_of('a\tb\n"x ""y""\nz"\t2\n', "\t"), [["a", "b"], ['x "y"\nz', "2"]])
same("no line at all", S.rows_of("", "\t"), [])
P = S.pages(["data/b.tsv", "x/l/same.tsv", "x/m/same.tsv", "data/modules.tsv", "eurorack-open-source.csv", "data/derived-boms/p1.tsv", "data/derived-boms/p2.tsv", "data/" + "n" * 40 + "1.tsv", "data/" + "n" * 40 + "2.tsv"])
names = [p[0] for p in P]
same("the order", names[:3], ["eurorack-open-source", "modules", "b"]); same("one page for a folder", (names[-1], len(P[-1][2])), ("derived BOMs (old)", 2))
same("the same name twice", [n for n in names if n.startswith("same")], ["same (l)", "same (m)"]); same("at most 31 characters, each name once", (max(map(len, names)) <= 31, len({n.lower() for n in names})), (True, len(names)))
T = {"data/odd.tsv": "a\tb\n=1+1\t#N/A\n0805\t\x01\n" + "l" * 40000 + "\t\n", "data/derived-boms/p1.tsv": "a\tb\n1\t2\n", "data/derived-boms/p2.tsv": "b\tc\n3\t4\n"}
S.tables = lambda: list(T); S.read = lambda f: S.rows_of(T[f], "\t")
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, "t.xlsx"); S.write(f); book = openpyxl.load_workbook(f); page = lambda n: [[c.value for c in r] for r in book[n]]
    same("the pages", book.sheetnames, ["contents", "odd", "derived BOMs (old)"])
    same("values stay as they are", page("odd")[:3], [["a", "b"], ["=1+1", "#N/A"], ["0805", "\ufffd"]]); same("no formula", {c.data_type for r in book["odd"]["A1:B2"] for c in r}, {"s"})
    same("too long is cut", len(page("odd")[3][0]), S.LONGEST); same("and named", book["contents"]["E4"].value, f"1 cells are cut after {S.LONGEST} characters; 1 cells had control characters")
    same("a folder on one page", page("derived BOMs (old)"), [["file", "a", "b", "c"], ["p1.tsv", "1", "2", None], ["p2.tsv", None, "3", "4"]]); same("nothing left behind", os.listdir(d), ["t.xlsx"])
print("\n".join(bad) or "spreadsheet_test.py: all fine"); sys.exit(bool(bad))
