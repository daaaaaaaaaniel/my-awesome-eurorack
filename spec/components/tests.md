# Tests

How we find out that the program does what these pages say, and that what they say is right. The words are explained in [overview.md](overview.md).

## 1. What must be true

1. Every example in these pages gives the result that stands there.
2. The same documents always give the same saved components and results, whatever else the program did before.
3. What is saved is what the maker's document says, also in documents that nobody thought of when the rules were written.

| What could go wrong | What finds it |
|---|---|
| The code does something else than the pages say | the examples (section 2) |
| Both agree and are wrong | a look at real documents (section 4) |
| A rule is right for the documents we know, and wrong for the next one | the second count, the kind `unsure`, and questions, instead of guesses |
| An example is forgotten when a rule changes | the examples stand on the page of the rule and are read from there |

## 2. The examples

`python3 spec/components/spec_test.py` reads the examples from the pages and tries them on the code.

- **Heading:** `### Examples:` and the name of the function with its inputs, such as `values.same(a, b)`. `(invented)` behind it says that the example isn't from a real document.
- **Columns:** the inputs in the same order, then `result`. A column after that is a remark.
- **Cells** are text, without the backticks. `\|` stands for `|`.
- `data/components/examples.py` translates between these texts and the scripts, and does nothing else. It holds one function for each name.

The test also checks the pages: every page is in the overview, every link leads somewhere, every list is well formed, and no example table is unreadable.

**A new misreading becomes an example first.** The test fails, and then the code or the list is corrected.

## 3. Checks while the program works

| Check | When |
|---|---|
| the second count ([extraction.md](extraction.md), section 9) | for every document that is extracted |
| `update.py --check` finds nothing left to do | after every update of all modules |
| the same bytes when documents are done in another order, one by one, and in the Linux container instead of on the Mac | when a script for extraction changes, on the modules in `data/test-rows.tsv` |

## 4. A look at real documents

Before the results are built on a kind of document, a person or an agent compares the saved components of a few documents with the documents themselves. They are chosen to be as different as possible: an old and a new version of the drawing program, unusual headings, sub-sheets,
another language, a very large and a very small one. What was looked at and what was found is written down in section 6.

## 5. Comparison with the old scripts

d, 2026-12-23: the old results are a benchmark, not the target. For each old script, two questions:

- **Does it record something about a component that we don't save?** Then it gets a field, or a reason why not.
- **Does it notice something that our rules miss?** Then we ask what should happen. The rule is changed only when there is a reason that would hold without the old script.

The answers are written down in section 6.

## 6. What was checked, and what came of it

Not done yet.
