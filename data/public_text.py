#!/usr/bin/env python3
"""Texts that visitors read must not contain our internal wording. This is the only place with the rules.

  python3 data/public_text.py          check all public texts of data/modules.tsv and data/components-by-hand.tsv. Changes nothing

generate.py (also with --table-only), by_hand.py, commit_chunk.py and, on the branch website, site/build.py use it and write nothing if
it refuses a text. What only d and agents need belongs in the column for_developers, which isn't checked.

WHICH TEXT BELONGS WHERE (d, 2026-12-28). Decide for each sentence, not for each cell, and take the first line that fits:
  1. it is about us: what d decided, what nobody has checked, what our programs do -> for_developers. A question that only d can answer
     -> data/needs-ruling.tsv
  2. somebody could build or buy the wrong thing without it -> build_notes. A warning names its consequence: 'Don't build version 1.5
     from the picture. It shows version 1.4', and not only 'the picture shows version 1.4'. Empty for most modules
  3. it says what a value rests on, or why a cell is blank -> the column ending in _basis of this value, or `reason` in
     components-by-hand.tsv. It says what a document shows. It doesn't argue with anybody or tell how we found it
  4. it names a relative of the module: what it is based on, other versions, its system, expanders, firmware in another repo -> notes
  5. another column says it already, or it is no longer true -> leave it out
If a fact matters to visitors and to us, it stands in both places, in words for each. If only d knows something and no document shows
it, visitors read 'The editor of this table knows that ...', and for_developers has d's words and the date.

AN ENTRY IN for_developers begins with the name of the column that it is about, or with 'module': 'creator: ...'. If somebody still has
to look at it, 'open' stands before it: 'open panel: ...'. The list for developers on the website collects these. Several entries are
separated by ' | '. The repo is public, so nothing private may stand there either.

The check doesn't look at text between quotation marks, because makers may write all of this. Ordinary words of builders, such as 'user
manual', 'two rows of pins' and 'envelope detector', are allowed. It can't find a text that argues but has no internal word."""
import csv, glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = ("notes", "build_notes", "type_basis", "creator_basis", "license_basis", "prototype_basis", "schematic_basis", "layout_basis",
          "panel_basis", "photos_basis", "build_basis")      # of modules.tsv
ABOUT = ("module", "creator", "type", "license", "schematic", "layout", "components", "bom", "link", "notes", "build_notes", "prototype", "panel", "photo", "build")
# names of our own scripts and tables, from the folder itself. Names that a maker's file can have too are left out
COMMON = {f"{n}.py" for n in "answers blanks check common designs examples find gerbers kicad patterns peek results scope sheets solder sources tables update".split()}
OURS = sorted({os.path.basename(p) for d in ("", "components", "components/current") for e in ("py", "sh", "tsv", "json") for p in glob.glob(os.path.join(HERE, d, "*." + e))} - COMMON
              | {"STATE.md", "CLAUDE.md", "zip-contents/", "data/trees", "module-documents"}, key=len, reverse=True)
# An opening mark only counts at the start of a word and a closing one at its end, or the apostrophes in 'the maker's' would hide text
QUOTE = re.compile(r"(?:^|(?<=[\s(\[;:,/]))(?:'.+?'|\".+?\"|‘.+?’|“.+?”)(?=$|[\s)\];:,./!?])")
RULES = (
    ("d or Claude as a person", re.compile(r"(?<![\w'’&.-])d(?:'s)?(?=$|[\s,:;)'’]|\.(?:\s|$))|\b(?:[Tt]he )?user(?:'s)?(?=:| ruling| \(|\)|$)|\b[Pp]er user\b|\bClaude\b")),
    ("we, our or us", re.compile(r"\b(?:[Ww]e|[Oo]urs?|us)\b")),
    ("a file of ours", re.compile(r"(?<![\w/.-])(?:data/)?(?:components/)?(?:" + "|".join(map(re.escape, OURS)) + ")")),
    ("a date of ours", re.compile(r"\b20(?:26-(?:09|1[0-2])|2[7-9]-\d\d|[3-9]\d-\d\d)-\d\d\b")),
    ("a word of ours", re.compile(r"\b(?:handwritten|curated|pooled|stopgap|web-sourced|rowed|ruling|ruled (?:in|out|IN|OUT)|REVIEW|RECHECK ALLOWED)\b|\b(?:the|other|own|new|same) rows?\b(?! of)|\brows? of this repo\b"
                                  r"|\brow \d+|\b(?:the|our) detector\b(?! (?:circuit|output|input))|\b(?:not counted|counted (?:alone|together|board))\b|\bIN per\b|\breview (?:type|components)\b")),
    ("our program as somebody who acts", re.compile(r"\b(?:[Oo]ur|[Tt]he(?: component)?) program(?:'s)? (?:says?|said|finds?|found|leaves?|left|counts?|counted|reads?|can't|doesn't|has|answers?|takes?|took|thinks?|own)\b|\b[Aa] script (?:counted|found|says?)\b")),
    ("a module number", re.compile(r"(?<![\w.-])p(?:0\d|[1-9]\d{1,3})\b(?!\.\w)")),
)
def problems(text):
    """[(what is refused, the words)] for one text"""
    said = QUOTE.sub("''", text or ""); return [(n, m.group(0).strip()) for n, rx in RULES for m in [rx.search(said)] if m]
def sentence(where, column, text):
    return [f"{where}: {column} has {n} ({w!r}). What only we need belongs in for_developers: {text[:90]!r}" for n, w in problems(text)]
ENTRY = re.compile(rf"(?:open )?(?:{'|'.join(ABOUT)}): \S")
def entries(cell): return [e for e in (cell or "").split(" | ") if e]
def check_module(m):
    """why the texts of one line of modules.tsv can't stay as they are"""
    return [s for c in PUBLIC for s in sentence(m["id"], c, m.get(c))] + \
           [f"{m['id']}: an entry in for_developers has to begin with a column ('panel: ', 'open panel: ') or with 'module: ': {e[:80]!r}" for e in entries(m.get("for_developers")) if not ENTRY.match(e)]
def check_by_hand(r):
    """the same for one line of components-by-hand.tsv"""
    return sentence(r["module"], "reason", r["reason"]) + \
           [f"{r['module']}: an entry in for_developers has to begin with 'components: ' or 'open components: ': {e[:80]!r}" for e in entries(r.get("for_developers")) if not ENTRY.match(e)]

if __name__ == "__main__":
    if sys.argv[1:]: sys.exit(__doc__)
    def table(n, **k):
        with open(os.path.join(HERE, n), encoding="utf-8", newline="") as f: return list(csv.DictReader(f, delimiter="\t", **k))
    bad = [s for m in table("modules.tsv") for s in check_module(m)] + [s for r in table("components-by-hand.tsv", quoting=csv.QUOTE_NONE) for s in check_by_hand(r)]
    print("\n".join(bad[:60]) + f"\n{len(bad)} texts refused" if bad else "no internal wording in the texts for visitors"); sys.exit(bool(bad))
