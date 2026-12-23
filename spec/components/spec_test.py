#!/usr/bin/env python3
"""Tries the examples in the pages of this folder on the code, and checks the pages themselves (described in tests.md).

  python3 spec/components/spec_test.py [--code=FOLDER]     FOLDER holds examples.py; default data/components
exit code 0: everything passed; 1: something failed; 3: the pages are in order, but there is no code to try them on yet"""
import importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CODE = next((a[7:] for a in sys.argv[1:] if a.startswith("--code=")), os.path.join(HERE, "..", "..", "data", "components"))
HEAD = re.compile(r"^#+ Examples: `([\w.]+)\((.*?)\)`( \(invented\))?$")

def cells(line):
    """the cells of a table row, without backticks; '\\|' is a '|' inside a cell"""
    return [c.strip().replace("\\|", "|").strip("`") if c.strip() != "`" else "`" for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]

def examples(name, text):
    """(function, inputs, wanted result, place) of every example of a page; raises ValueError for a table that can't be read"""
    lines = text.split("\n")
    for n, line in enumerate(lines):
        if not re.match(r"#+ Examples:", line): continue
        head = HEAD.match(line)
        if not head: raise ValueError(f"{name}:{n + 1}: heading not understood: {line}")
        i = next((k for k in range(n + 1, len(lines)) if lines[k].startswith(("|", "#"))), None)
        if i is None or lines[i].startswith("#"): raise ValueError(f"{name}:{n + 1}: no table under the heading")
        columns, inputs = cells(lines[i]), [x.strip() for x in head[2].split(",")]
        if columns[:len(inputs) + 1] != inputs + ["result"]: raise ValueError(f"{name}:{i + 1}: columns {columns} are not {inputs} and result")
        for k in range(i + 2, len(lines)):
            if not lines[k].startswith("|"): break
            row = cells(lines[k])
            if len(row) != len(columns): raise ValueError(f"{name}:{k + 1}: {len(row)} cells in a table of {len(columns)} columns")
            yield head[1], row[:len(inputs)], row[len(inputs)], f"{name}:{k + 1}"

def check_pages(pages):
    """what is wrong with the pages and lists, in words"""
    wrong = []; overview = pages["overview.md"]
    for name, text in pages.items():
        if f"`{name}`" not in overview: wrong.append(f"{name} is not in the overview's list of pages")
        for link in re.findall(r"\]\(([^)#:]+)\)", text):
            if not os.path.exists(os.path.join(HERE, link)): wrong.append(f"{name}: the link {link} leads nowhere")
        fence = 0
        for n, line in enumerate(text.split("\n"), 1):   # a table row must have as many cells as its heading
            if line.startswith("|"):
                size = len(cells(line)); fence = fence or size
                if size != fence: wrong.append(f"{name}:{n}: {size} cells in a table of {fence} columns")
            else: fence = 0
    for f in sorted(os.listdir(os.path.join(HERE, "lists"))):
        rows = [l.split("\t") for l in open(os.path.join(HERE, "lists", f), encoding="utf-8").read().split("\n") if l]
        if any(len(r) != len(rows[0]) or not all(r) for r in rows): wrong.append(f"lists/{f}: a line with a missing or an extra field")
        if len({tuple(r) for r in rows}) != len(rows): wrong.append(f"lists/{f}: the same line twice")
        if not any(f in t for t in pages.values()): wrong.append(f"lists/{f}: no page mentions it")
    return wrong

def main():
    pages = {f: open(os.path.join(HERE, f), encoding="utf-8").read() for f in sorted(os.listdir(HERE)) if f.endswith(".md")}
    wrong = check_pages(pages); found = []
    for name, text in pages.items():
        try: found += examples(name, text)
        except ValueError as e: wrong.append(str(e))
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
    if not wrong: print("all right" if tried else "the pages are in order; there is no code yet, so no example was tried")
    sys.exit(1 if wrong else 0 if tried else 3)
if __name__ == "__main__": main()
