# Tests

How we find mistakes in these pages and in the program. A script tries the examples; the rest is found by reading.

# The examples

**Code:** `spec_test.py`

`python3 spec/components/spec_test.py` reads the examples from the pages and tries them on the program.

- **Heading:** `### Examples:` and the function with its inputs, such as `values.same(a, b)`.
- **Columns:** the inputs in the same order, then `result`. A column after that is a remark.
- **Cells** are text, without the backticks. `\|` stands for `|`.

It also finds links that lead nowhere, tables with a missing cell, word lists with a name that isn't defined, and a function that stands under two rules.

**Code:** `examples.py`

It translates between the texts in the tables and the functions, and does nothing else.

# Reading the pages

A script can't tell whether two sentences contradict each other. So an agent reads the pages whenever a rule was changed: the changed rule, everything that links to it, and everything it links to. Before the code of a page is written, an agent reads the whole page. It asks:

1. **Is it stated once?** Search the other pages for the same subject.
2. **Can it be coded?** Say for each rule what its function gets and what it returns. Every name, field and file in it has to be defined.
3. **Is there a case without an answer,** or a row that can never be reached?
4. **What would still go wrong** if the program did exactly this?
5. **Is there a rule that only an example shows?** Then it has to be written as a rule.
6. **Is each name exact?** Ask at every 'the', 'it' and 'this' what is meant. If two answers are possible, write the name.
7. **Is it needed?** A sentence that changes nothing in the program, and doesn't explain a rule or a word, goes.

# When the program misreads something

First look at the rule. If the rule gives the wrong result, it is changed. If it gives the right one, the code is wrong. In both cases the case is added to the examples.

# A look at real documents

**The program checks itself** in one way: [the second count](extraction.md#the-second-count). That finds a missing entry, but not a wrong one. So before results are built on a kind of document, a person or an agent compares the saved components of a few documents with the documents themselves. They are chosen
to be as different as possible: an old and a new version of the drawing program, unusual headings, sub-sheets, another language, a very large and a very small one.

When a script for extraction was changed, the modules in `data/test-rows.tsv` are extracted twice, in another order and once in the Linux container. The files have to be the same to the last byte.

**The old results are a benchmark, not the target** (d, 2026-12-23). Where the new program gives another result, the maker's document shows which is right.
