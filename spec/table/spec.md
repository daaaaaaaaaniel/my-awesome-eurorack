# Table: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`table` makes the main table, `eurorack-open-source.csv`. It has one row for each module, with everything that somebody needs to know about the module and that fits into one cell. Longer lists, such as the parts table and the BOMs themselves, stay in their own files, and the main table links to them (d, 2026-12-24).

`table` works nothing out itself. It only brings together what the other functions have saved.

## What is settled

- **From `components`, the main table records three results:** the THT/SMD answer, the assembly grade of each board, and a link to the generated BOMs (d, 2026-12-24). [The plan of the component program](../components/phases.md) shows how they look. The rest comes from `modules` and `details`.
- **So the main table gets more columns than today's 13.** They come with the beta. Until then, the 13 columns stay as they are.
- **Warnings for builders have a column of their own, `build notes`** (d, 2026-12-28). It stands after `build guide`. Evidence and our own remarks (`for_developers`) stay in `data/modules.tsv`, and the website brings everything together. d first asked whether they belong in the main table too, and then agreed to leave them out. One reason: GitHub only shows a table [up to a size of 512 KB](https://docs.github.com/en/github/managing-files-in-a-repository/working-with-non-code-files/rendering-csv-and-tsv-data). The main table has about 440 KB, and the evidence would add about as much again.
- **Nobody edits the main table by hand.** A row changes only when its source changes (`CLAUDE.md`, 'Hard rules').

## What the assembly grades cost

All boards of a module have their grades in one cell. So the main table can't be sorted by grade, and it doesn't show at a glance which modules a factory can assemble completely. If we need such an answer, `components` has to work it out, not `table`.

## What isn't decided

- Whether we still need `enrichment-audit.md`. It shows the evidence for each value, and the website shows the same on the pages of the modules. Its last column, 'For developers', is shown there in [developer mode](../website/spec.md#what-is-settled).
