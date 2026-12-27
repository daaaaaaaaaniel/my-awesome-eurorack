# Table: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`table` makes the main table, `eurorack-open-source.csv`. It has one row for each module, with everything that somebody needs to know about the module and that fits into one cell. Longer lists, such as the parts table and the BOMs themselves, stay in their own files, and the main table links to them (d, 2026-12-24).

`table` works nothing out itself. It only brings together what the other functions have saved.

## What is settled

- **From `components`, the main table records three results:** the THT/SMD answer, the assembly grade of each board, and a link to the generated BOMs (d, 2026-12-24). [The plan of the component program](../components/phases.md) shows how they look. The rest comes from `modules` and `details`.
- **So the main table gets more columns than today's 13.** They come with the beta. Until then, the 13 columns stay as they are.
- **Nobody edits the main table by hand.** A row changes only when its source changes (`CLAUDE.md`, 'Hard rules').

## What the assembly grades cost

All boards of a module have their grades in one cell. So the main table can't be sorted by grade, and it doesn't show at a glance which modules a factory can assemble completely. If we need such an answer, `components` has to work it out, not `table`.

## What isn't decided

- What the new columns are called, and where they stand.
- Whether `table` also makes the list that shows the evidence for each value. Today that is `enrichment-audit.md`.
