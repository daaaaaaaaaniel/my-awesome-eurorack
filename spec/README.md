# What the project's programs have to do

This page gives an overview of the functions that the project needs, with one line for each (d, 2026-12-24). It lists functions, not programs. It isn't decided whether each function gets a program of its own, or whether one program does several of them. For example, one program could find, download and back up the makers' files (d, 2026-12-24).

Two pages help with the work on all of these functions:

- [How to evaluate a spec](evaluating-a-spec.md) helps to decide whether a page in this folder is good enough to build from.
- [From alpha to beta](from-alpha-to-beta.md) describes how a working alpha becomes a finished beta.

[How the new programs replace the old scripts](old-scripts.md) says for each old file in `data/` whether something still needs it.

**Still missing:** a page about how to begin a spec, and how to get from there to an alpha (d, 2026-12-24).

## One rule for all functions

**Each fact is worked out by one function only, and all the others read it** (d, 2026-12-24).

- **Why:** if two functions work out the same fact, they can disagree. For example, the website could show a BOM from version 2 of a module next to a schematic from version 1.
- **What it costs:** a mistake reaches every function that reads the fact. But it has to be corrected in one place only.

## A second rule: routine updates run without an agent

**A routine update is every update that neither corrects a bug nor adds a feature,** for example when a maker has changed a board. d, 2026-12-28: 'I want the updated programs to aim for minimal agent reliance.' And on the same day: 'Agents are meant to work as developers and debuggers, but not meant to be a part of the long term operation of the site.'

- **A program never waits for an agent.** If it can't work something out, it leaves the field blank, records the reason, and goes on.
- **Texts on the website come from fields that a program fills in.** Nobody has to write or correct a sentence for each module.
- **Agents develop the programs and look for bugs.** If the same work by hand is needed in every update, something is missing in a program.

**What still needs d's yes:** downloads and publishing.

## A third rule: every column has a reason

**This section is a proposal. d hasn't approved it yet** (written on 2026-12-29).

**Every column of a table that a program saves is listed in the program's spec, with its meaning and its reason.** The reason says who needs the column: the website, another program, a person who decides something with it, or a planned feature, with a link to its plan.

- **Why:** when the columns of the component program were made, nobody wrote down what they are for. So nobody can tell today which of them are needed, and what some of them mean.
- **Without a reason, there is no column.** Nothing is lost, because we keep the copies of the makers' files. If a fact is needed later, a program can read it from them again.
- **Each fact is recorded in one place.** The table in 'Who works out what' names this place, and everything else reads the fact there.
- **Columns with the same name mean the same thing.** If they don't, the names of the files have to show the difference.
- **Information that only helps to find a mistake in a program belongs in a separate report,** for example in `extraction-report.tsv`. A table of results shouldn't have such columns, because then its readers have to find out first which columns matter to them. But if a field is blank, the reason stays beside it, because the reader needs it.
- **If two programs, or two parts of one program, work out numbers that should agree, a program compares them after every run.** It names each case in which they differ, and the reason if it knows one. For example, `answers.tsv` and `grades.tsv` both count SMD components. A difference is fine if the maker marked a component as 'not fitted'. Without such a reason, one of the numbers is probably wrong, and somebody has to look at it. If a number is only copied from one table to another, comparing the two shows nothing, because a mistake is copied too.

**What isn't done yet:** the component program doesn't follow this rule. The reasons for its columns still have to be written, and d reviews them before any column changes. After that, `spec_test.py` can check whether the columns in the spec and in the program are the same.

## The functions

| Function | What it does | Page |
|---|---|---|
| **components** | reads documents and extracts component information. From this, it makes the parts table, which lists the components of each module. It also works out the THT/SMD answer, the generated BOMs and the assembly grade of each board | [specification](components/spec-post-beta.md), [its patterns](components/crutch-post-beta.md), [versions](components/phases.md), [ideas that were tried](components/trials.md). Archived from the alpha: [specification](components/spec-alpha.md), [patterns](components/crutch-alpha.md) |
| **crawler** | makes the list of files of each maker's repo, finds what has changed in these repos, and finds repos that d has newly starred | [first notes](crawler/spec.md) |
| **download** | gets the files from GitHub after d's yes, and saves them on this computer together with the newer list of files | in the notes on the crawler |
| **backup** | keeps private copies of files that could disappear | [first notes](backup/spec.md) |
| **modules** | records which repos we take. It finds possible modules in them, and records what is a module, what isn't, and where the files of each module are | [first notes](modules/spec.md) |
| **details** | collects what isn't about components: maker, type, licence, schematic and layout, panel and HP, photos, build guides, links, notes, and whether the module is a prototype | [first notes](details/spec.md) |
| **table** | makes the main table, `eurorack-open-source.csv`, with one row for each module. It works nothing out itself, it only brings together what the other functions have saved | [first notes](table/spec.md) |
| **website** | shows the modules, their details and their documents | [first notes](website/spec.md) |
| **checking** | brings together what has to be checked before results are published, and what d has to decide | [first notes](checking/spec.md) |

## Where gaps are recorded

A gap is recorded as soon as somebody uncovers it, and it stays recorded until it is resolved (d, 2026-12-24).

- **Gaps between the functions:** on this page, in the sections 'What has no place in this overview yet' and 'Where functions still overlap'.
- **Gaps in the component program:** in [phases.md](components/phases.md), under 'Known shortcomings' and 'Not decided yet'. If a pattern fills a gap for now, in [crutch-post-beta.md](components/crutch-post-beta.md).
- **Gaps in another function:** in its notes, under 'What isn't solved' and 'What isn't decided'.

**Ideas that were tried out** aren't gaps, but they are recorded too, also those that didn't work. For the component program, they are in [trials.md](components/trials.md).

## Scripts that still read sentences by agents

d, 2026-12-28: 'agents are writing free text that programs process. We need to reign this in with rules'. The rule stands in `CLAUDE.md`, under 'Working habits'. These scripts still break it, or read a sentence without taking a fact about a module from it:

| Text by an agent | Script that reads it, and why | What replaces it | Where it stands |
|---|---|---|---|
| reasons in `data/skips.tsv` | `skip_panels.py`, `panel_photos.py`, `backup_files.py` and `fill_input.py` of the component program, to find out which module a folder belongs to, or whether it can be ignored | `modules` works it out from the list of files and the folder's position ([what is still missing](modules/spec.md#what-isnt-solved)) | d agrees (2026-12-28) |
| 'RECHECK ALLOWED' in `data/skips.tsv` and `data/triage.tsv` | `recheck.py`, to know which left-out repos it should look at again | `crawler` looks for changes in all left-out repos, so nobody marks them. Repos that d excluded stay out | d agrees (2026-12-28) |
| the words 'gone from GitHub' in a question in `data/needs-ruling.tsv` | `full_check.py`, so that the browser tests leave out modules whose repo is gone (today p186 and p235) | `crawler` saves whether a repo can still be reached, and `full_check.py` reads that | proposal |
| the wording in `License` | `site/build.py`, to put the module into a group on the website | `details` works out the license and its group ([its rule for the spelling](details/spec.md#licences)) | proposal. d, 2026-12-28: 'this is close to having my approval' |
| 'GitHub owner' in `creator_basis` | `generate.py`, to check that the maker's name is spelled as on GitHub | nothing for now. `cards.py` writes these words itself, and without them only this check is skipped | |
| 'open' before a remark in `for_developers` | `generate.py`, to list what somebody has to look at | nothing. No fact about a module is taken from it | |

## What has no place in this overview yet

- **When the regular rules take over from an entry made by hand.** People have given some answers by hand, for example THT/SMD answers and decisions about single photos. d, 2026-12-23: 'How do we know when to be finished with hand-management of a specific item, so that the regular rules can take over for it?' For THT/SMD answers, d has decided it (2026-12-27), and [the plan for the switch](components/switch.md#answers-that-were-worked-out-by-hand) has the rule. For photos and other entries, it isn't decided.
- **The list of commercial DIY modules, and the list of cases.** No function makes them yet. [The notes on `modules`](modules/spec.md#what-is-settled) say what counts when we decide which modules go into the commercial list.

## Who works out what

The rule settles these cases, in which two functions need the same fact:

| Fact | Worked out by | Read by |
|---|---|---|
| Which files a maker's repo contains | `crawler`. It makes one full list for each repo, with every file | all functions. Each one ignores the files that it doesn't need |
| What has changed in a repo | `crawler`, also for repos that we have left out | `download`, `modules` |
| Which boards, schematics, gerbers and BOMs a module has, and which of them count, for example only the newest version | `components`, for now. It saves this in `module-documents.tsv` | `details`. It adds what `components` doesn't read: schematics as PDFs or pictures, and links to shopping carts and online sheets |
| What a document says about its components, including part numbers and order numbers (proposal, belongs to the third rule) | `components`. It saves this in `data/components/current/saved/` | the later steps of `components`, and the planned list of all parts of a module |
| The licence of a module, its evidence, and its group for the website | `details` | `table`, `website` and `checking`. d needs it to decide between the main table and the commercial list |

## Where functions still overlap

These are notes, not solutions. In the first four cases, two functions still work out the same fact:

- **Which files belong to a module:** `modules` records the folder of a module. `components` works out which documents in this folder belong to the module, and `details` has to do the same for photos, panels and licences.
- **Which version counts:** `components` decides this only for the documents that it reads. For schematics as PDFs or pictures and for panels, `details` would have to decide it.
- **Which files are missing:** `components` works this out for its results, and `download` has to know it too.
- **Where a new module could be:** `components` reports boards and schematics that belong to no module, and `modules` looks for possible modules.

There is a proposal for all of them except the missing files: `modules` works them out once for everybody. d hasn't decided this yet. It stands in [the notes on `modules`](modules/spec.md#proposal-not-decided).

The rule doesn't settle the other two cases, because they aren't about a fact:

- **Deleted files:** both `download` and `backup` keep files that a maker has deleted.
- **Generated BOMs:** if a module's only BOM is a shopping cart or an online sheet, `components` still generates a BOM.
