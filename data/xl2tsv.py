"""xlsx / ods / xls (first sheet) -> TSV on stdout, for bom_parts.py: the command-line form of sheets.table().
Exit 3 = a tool is missing, 4 = the file cannot be read; both say why on stderr and print no table."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheets
try: t = sheets.table(sys.argv[1], open(sys.argv[1], "rb").read())
except sheets.MissingTool as e: print(e.msg, file=sys.stderr); sys.exit(3)
except sheets.Unreadable as e: print(e, file=sys.stderr); sys.exit(4)
try: csv.writer(sys.stdout, delimiter="\t", lineterminator="\n").writerows(t)
except BrokenPipeError: pass
