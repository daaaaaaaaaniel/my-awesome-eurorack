# Component program: ideas that were tried out

This page records ideas for the component program that somebody has tried out on real modules, and what came of them. The other pages only say what holds now. Here you can see why a rule is as it is, and which ideas have already failed, so that nobody has to try them again.

**When you add an entry:** as soon as a trial is finished, also if the idea isn't used. Say which results it was tried on, because a later trial with better results can come to another conclusion. Entries stay, even if the rule changes later. The newest one stands at the top.

| Date | Idea | Tried on | What it showed | What followed |
|---|---|---|---|---|
| 2026-12-24 | If another document leaves the THT/SMD answer open, gerbers can settle it as `THT` | the first complete run with the alpha's rules, 1,161 modules | 244 answers were blank because a document leaves something open. 27 of them become `THT`. The main table has an answer for 12 of these modules, and it is always `THT` | [the rule](spec-beta.md#when-do-gerbers-show-that-everything-is-tht) |
| 2026-12-24 | If the gerbers show a flat pad, `THT` is ruled out | the same run | Of 80 modules whose board names only THT components, 16 have a flat pad in their gerbers. The idea would have settled only two more blanks, p16 and p25, as `both`. The main table says `THT` for both modules | not used |
| 2026-12-24 | Gerbers only count if there are at least as many of them as documents of the kind that the program uses | the same run | It stops 3 of 30 modules: p207 rightly, because one of its two boards has no gerbers that count, but p15 and p19 without need | [a pattern](crutch-beta.md#gerbers-for-every-board) |
| 2026-12-24 | If the first kind of document leaves the answer open, the program uses only the next kind | the test of the alpha, 987 modules, with incomplete input | It settles 13 of 148 blanks, but at least 3 of these answers differ from the main table | not used |
| 2026-12-24 | If a document doesn't say what a single component is, or how it is soldered, the program looks it up in the module's other documents | the same test | It settles 3 of 148 blanks. The main table has an answer for 2 of these modules, and it is the same. Most of the 148 modules have only one document that names components | planned [for later in the beta](phases.md#beta-as-good-as-today-or-better-with-less-work-for-the-computer) |
| 2026-12-24 | A cell only counts as references if the whole cell consists of them | BOMs that we have on this computer | The BOMs of p28 and p243 would lose their references, because the makers also wrote other words into these cells | only used [if the heading of the column isn't known](spec-beta.md#how-does-the-program-read-boms-and-placement-files) |
