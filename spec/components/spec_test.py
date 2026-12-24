#!/usr/bin/env python3
"""Tries the examples in the pages of this folder on the program, and finds a few mistakes in the pages (described in tests.md).

  python3 spec/components/spec_test.py [--code=FOLDER]     FOLDER holds examples.py; default data/components
exit code 0: everything passed; 1: something is wrong; 3: the pages are in order, but there is no program to try them on yet"""
import importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CODE = next((a[7:] for a in sys.argv[1:] if a.startswith("--code=")), os.path.join(HERE, "..", "..", "data", "components"))
HEAD = re.compile(r"^#+ Examples: `([\w.]+)\((.*?)\)`( \(invented\))?$")

def cells(line):
    """the cells of a table row, without backticks; '\\|' is a '|' inside a cell"""
    return [c.strip().replace("\\|", "|").strip("`") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]

def tables(text):
    """(line number of its heading row, rows of cells) of every table; the line below the headings is left out"""
    out, lines, n = [], text.split("\n"), 0
    while n < len(lines):
        if lines[n].startswith("|"):
            start = n
            while n < len(lines) and lines[n].startswith("|"): n += 1
            out.append((start + 1, [cells(l) for i, l in enumerate(lines[start:n]) if i != 1]))
        n += 1
    return out

def anchor(heading):
    """the link GitHub gives to a heading"""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")

def examples(name, text, wrong):
    """(function, inputs, wanted result, place) of every example of a page"""
    found, lines, starts = [], text.split("\n"), dict(tables(text))
    for n, line in enumerate(lines, 1):
        if not re.match(r"#+ Examples:", line): continue
        head = HEAD.match(line); at = min((s for s in starts if s > n), default=0)
        if not head or not at: wrong.append(f"{name}:{n}: heading not understood, or no table below it"); continue
        columns, inputs = starts[at][0], [x.strip() for x in head[2].split(",")]
        if columns[:len(inputs) + 1] != inputs + ["result"]: wrong.append(f"{name}:{at}: the columns {columns} are not {inputs} and result"); continue
        found += [(head[1], r[:len(inputs)], r[len(inputs)], f"{name}:{at + 1 + i}") for i, r in enumerate(starts[at][1:], 1) if len(r) == len(columns)]
    return found

def check_pages(pages):
    """what is wrong with the pages and lists, in words"""
    wrong, code = [], {}
    names = {p: {anchor(h) for h in re.findall(r"^#+ (.*)$", t, re.M)} for p, t in pages.items()}
    for page, text in pages.items():
        if page != "overview.md" and f"({page})" not in pages["overview.md"]: wrong.append(f"{page} is not in the overview")
        for to, part in re.findall(r"\]\(([^)#:]*)#?([^)]*)\)", text):
            to = to or page
            if to not in pages or part and part not in names[to]: wrong.append(f"{page}: the link {to}#{part} leads nowhere")
        for f in re.findall(r"^\*\*Code:\*\* `([^`]+)`", text, re.M):
            if f in code: wrong.append(f"{page}: {f} stands under two rules, also on {code[f]}")
            code[f] = page
        for n, rows in tables(text):
            if any(len(r) != len(rows[0]) for r in rows): wrong.append(f"{page}:{n}: a row with a missing or an extra cell")
            if rows[0][0].startswith("When") and rows[-1][0] != "anything else": wrong.append(f"{page}:{n}: a choice without 'anything else' at the end")
    uses = {}   # the table 'Word list / The column / holds only names from' on shared-rules.md
    for n, rows in tables(pages["shared-rules.md"]):
        if rows[0][0] == "Word list" and len(rows[0]) == 3: uses = {r[0]: (r[1], *re.search(r"\(([^#)]+)#([^)]+)\)", r[2]).groups()) for r in rows[1:]}
    def defined(page, part):
        text = pages[page]; at = next(text[:m.start()].count("\n") + 1 for m in re.finditer(r"^#+ (.*)$", text, re.M) if anchor(m[1]) == part)
        return {x for r in next(rows for n, rows in tables(text) if n > at)[1:] for x in re.split(r"`?, `?", r[0])}
    kinds = defined("counting.md", "names-kinds-of-component")
    for f in sorted(os.listdir(os.path.join(HERE, "lists"))):
        rows = [l.split("\t") for l in open(os.path.join(HERE, "lists", f), encoding="utf-8").read().split("\n") if l]
        if any(len(r) != len(rows[0]) or not all(r) for r in rows): wrong.append(f"lists/{f}: a line with a missing or an extra field")
        if len({tuple(r) for r in rows}) != len(rows): wrong.append(f"lists/{f}: the same line twice")
        if not any(f"lists/{f}" in t for t in pages.values()): wrong.append(f"lists/{f}: no rule uses it")
        if f in uses:
            column, page, part = uses[f]; ok = defined(page, part) | (kinds if f == "reference-letters.tsv" else set())
            for x in sorted({r[rows[0].index(column)] for r in rows[1:]} - ok): wrong.append(f"lists/{f}: '{x}' isn't defined on {page}")
    return wrong

def main():
    pages = {f: open(os.path.join(HERE, f), encoding="utf-8").read() for f in sorted(os.listdir(HERE)) if f.endswith(".md")}
    wrong = check_pages(pages); found = [e for name, text in pages.items() for e in examples(name, text, wrong)]
    print(f"{len(pages)} pages, {len(found)} examples of {len({x[0] for x in found})} functions")
    script = os.path.join(CODE, "examples.py"); tried = os.path.exists(script)
    if tried:
        sys.path.insert(0, CODE); spec = importlib.util.spec_from_file_location("examples", script)
        code = importlib.util.module_from_spec(spec); spec.loader.exec_module(code)
        for function, inputs, want, place in found:
            if function not in code.RUN: wrong.append(f"{place}: examples.py has no function {function}"); continue
            try: got = code.RUN[function](*inputs)
            except Exception as e: got = f"{type(e).__name__}: {e}"
            if got != want: wrong.append(f"{place}: {function}({', '.join(inputs)}) gives '{got}', the page says '{want}'")
    for w in wrong: print("WRONG  " + w)
    if not wrong: print("all right" if tried else "the pages are in order; there is no program yet, so no example was tried")
    sys.exit(1 if wrong else 0 if tried else 3)
if __name__ == "__main__": main()
