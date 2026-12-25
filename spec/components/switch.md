# The switch to the component program

**This page is a plan, not decided yet** (2026-12-25). Nothing on it is built. It says how the main table, the website and the private backup get their results from the component program, and no longer from the old scripts. That is [condition 7](../from-alpha-to-beta.md#when-is-the-beta-finished) for the finished beta. [phases.md](phases.md#beta-as-good-as-today-or-better-with-less-work-for-the-computer) says what the switch includes. [old-scripts.md](../old-scripts.md) says for each old file who needs it.

**The aim:** after a change, one command brings the table up to date, and the website and the backup read the same results. No result gets lost, and nobody has to keep the same fact in two places.

## The main idea

**Only the component program works out facts about components. Everything else reads them** ([rule for all functions](../README.md#one-rule-for-all-functions)).

| | Today | After the switch |
|---|---|---|
| The THT/SMD answer | is in `data/modules.tsv`, and an old script changes it there | is in `answers.tsv`, and nowhere else |
| Why it is so | is a sentence in the column `comp_basis`. Other scripts search this sentence for numbers and file names | is in columns of its own, one for each fact |
| Answers worked out by hand | can only be recognised by the wording of that sentence | are in a small table of their own, which the component program reads |

## Answers that were worked out by hand

**A new table, `data/components-by-hand.tsv`,** has one line for each THT/SMD answer that didn't come from a program.

| Column | Example | Meaning |
|---|---|---|
| `module` | `p1267` | the module's number |
| `answer` | `THT` | `THT`, `SMD`, `both`, or the word `blank` if somebody left the field empty on purpose |
| `reason` | `the stripboard drawing shows only THT parts` | what the answer is based on, with the document. If d decided it, it quotes d |
| `by` | `d` | `d`, `Claude`, or `not recorded` for old answers. Nobody guesses |
| `date` | `2026-12-25` | when it was worked out, or empty if that isn't known |

**The component program reads this table, and the entry always counts.** `answers.tsv` then has the final answer, and beside it what the program itself would say.

| The program itself | What `answers.tsv` says | What happens |
|---|---|---|
| has no answer, as for p1267 | the answer by hand | nothing. d has decided this (2026-12-25) |
| has the same answer, as for p1262 | this answer | nothing. The entry is a free test: if a later rule breaks the answer, we notice |
| has another answer, as for p1215 (`blank` by hand, `THT` from the program) | the answer by hand | the report names the module until somebody has looked: is the entry or the program wrong? If the entry is wrong, it is deleted. If it is right, the entry says so in `reason`, and names the program's answer |

- **Why the program does this, and not the main table:** the website and the main table both show the answer. If each of them combined the two sources, they could disagree.
- **An entry without documents counts too.** p1146 and p1265 rest on web pages, and the program doesn't read those. If such a module has an entry, it gets a line in `answers.tsv`.
- **What goes in at first:** the 60 answers whose evidence doesn't come from the old script, the 3 where a person overruled it (p243, p359 and p1085), and p1202 and p1215, whose fields were left blank on purpose. Other blanks, such as 'schematic PDF only', only mean that nobody could tell. They need no entry.
- **What it doesn't notice:** that a maker has changed the document that an entry is based on. The report of `modules` will name changed documents later.

## Which results are kept in the repo

They stay where the program writes them, in `data/components/current/`. Git ignores this folder today. The switch makes an exception for the files below. A copy in another folder would be a second place for the same facts.

| File | Who reads it |
|---|---|
| `answers.tsv` | main table, website |
| `grades.tsv` | main table, website |
| `generated-boms.tsv` and `generated-boms/` | main table, website |
| `module-documents.tsv`: which documents each module has, and which of them count | website, backup, script for panels and photos |
| `parts-table.tsv`, 24 MB | only the new search of the website. So it comes in together with the search, and not before |
| `saved/`, 19 MB | nobody but the program. But d has decided to keep the saved components in our repo (2026-12-23) |

Everything else in this folder stays out, and so does the input.

**What is missing in these files,** so the component program has to add it:

| File | What is missing | Who needs it |
|---|---|---|
| `answers.tsv` | `by`, `program_answer` and `reason_by_hand`, as described above | main table, website |
| `answers.tsv` | how many components the answer rests on: SMD, SMD chips, THT, THT chips, panel hardware, and those that are still unclear. Only the program knows which rows of the parts table it has counted | website. It shows these numbers today |
| `answers.tsv` | one grade for the whole module: the lowest one of its boards that have SMD components. It is `no-smd` only if no board has any | website. Its visitors can filter by it today. The table shows the grades of all boards |
| `answers.tsv` | the commit of the maker's repo that the results come from | main table. It has to notice results that are out of date |
| `generated-boms/` | GitHub shows a table only if no cell has a straight quotation mark, such as in `1/4"`. 8 of the 475 files have one | everybody who follows the link |

## Who reads what

### Main table (`data/generate.py`)

| Today | After the switch |
|---|---|
| `components` in `modules.tsv` | `answers.tsv` |
| the numbers in `comp_basis`, to check the answer | not needed. The tests of the component program check this |
| `comp_conf` and `detector_version`, to find answers that are too old | the commit in `answers.tsv` |
| `enrichment-audit.md` shows `comp_basis` | it shows the answer, where it comes from, and the reason for a blank or an answer by hand |
| requests to look at a module, such as '2 board files pooled' | only what `answers.tsv` names: new, missing and unreadable documents, and entries by hand that differ |

`generate.py` stops if a module has no results, or if they come from another commit than the one in `modules.tsv`. Otherwise, a new module would get a blank, and nobody would know why.

**Two new columns.** d has decided that they come with the beta (2026-12-24). The names and places are proposals:

| Column | Example | Place |
|---|---|---|
| `assembly grade` | `main: parts-identified, control: no-smd` | 14, after `build guide` |
| `generated BOM` | a link to the module's folder in `generated-boms/`, or blank | 15 |

- **At the end,** because the columns `Panel`, `photo` and `build guide` were added there too, and nothing that counts columns breaks.
- **If a module has only one board,** the cell has only the grade, without a name. If a board has none, the cell says why, for example `control: missing`.
- **The legend row** says `parts-identified \| cpl-ready \| needs-cleanup \| no-smd` and `link`. `generate.py` adds both, because `handwritten-origin.csv` is never changed.

### Website (`site/build.py`)

| Today | After the switch |
|---|---|
| `components`, and the numbers of parts from `comp_basis` | `answers.tsv` |
| which BOMs belong to a module: worked out from file names, `comp_basis` and `html-boms.tsv` | `module-documents.tsv`: the BOMs and iBOMs that the program uses |
| which boards and schematics the viewer shows: worked out in the same way | `module-documents.tsv` |
| generated BOMs: lines in `bom-links.tsv`, and `derived-boms/` | `generated-boms.tsv` and `generated-boms/` |
| shopping carts, online sheets and BOMs on other websites: `bom-links.tsv` | the same. The program doesn't open web pages |
| `cpl-rows.tsv`, `cpl-audit.tsv`, `cpl-shipped.tsv` | `grades.tsv`, and the grade of the module in `answers.tsv` |
| 'Evidence': the text of `comp_basis` | a sentence made from the columns of `answers.tsv` |

- **The pages don't get a new design here.** They show what they show today, from new files. What the website should show at all is [an open question of its own](../website/spec.md#what-isnt-decided).
- **Two things disappear:** the number of parts on the back of a board, because it doesn't matter (d, 2026-09-28), and the version of the old detector.
- **The column `bom` in `modules.tsv` stays for now.** For 62 modules, it is the only place that says that there is a BOM, for example in a README that the program can't read. It belongs to `details`.

### Private backup (`data/backup_files.py`)

It has to keep every file that one of our answers comes from. Today, it finds these files in `comp_basis`, `part-observations.tsv`, `html-boms.tsv` and `cpl-shipped.tsv`.

- **After the switch, `module-documents.tsv` replaces all four.** It names the documents of each module, with the repo. That also solves modules whose board is in another repo.
- **No file drops out unnoticed.** Before the change, the two lists are compared. A first look found that every file named in a tally of the old script is there, apart from three schematics of p328. 32 of 2,178 files of the old parts table aren't, mostly old versions, or boards that somebody has ruled out. Each one gets an explanation.
- **Nothing in the backup is deleted or changed.** The script only decides what is still missing there.

### Panels and photos (`data/panel_photos.py`)

If several modules share a folder, this script finds out from the board names in `comp_basis` which panel belongs to which module. After the switch, it takes the board names from `module-documents.tsv`. For a module that has no results yet, it takes them from `data/module-files.tsv`.

## One command for everything

`docker/run.sh python3 data/generate.py` does this in order:

1. It fills the input folder.
2. It runs the component program. Without changes, that takes about 4 minutes, and from nothing about 11.
3. It builds the main table and says what has changed: answers, grades and generated BOMs.
4. It says which files are missing in the backup.

With `--table-only`, it skips the first two steps. That is for changes that have nothing to do with components, such as a new type. The website is built from the same files when they reach the branch `website`.

**Two things still need d's yes:** downloading files, and publishing.

## A new module

Today, `commit_chunk.py` starts an old script to get the answer. After the switch:

1. Whoever adds the module writes its row with `commit_chunk.py`, as today, but without anything about components.
2. **The same command writes the line in `data/module-files.tsv`,** if [the list needs one](phases.md#our-list-of-the-files-of-each-module). That is the case if several modules share a folder, or if a folder has an SMD and a THT build. Whoever adds the module names the files. Nobody has to edit two tables by hand.
3. The missing files are downloaded after d's yes, with their number and size. Today, the old script downloaded them by itself. The component program never downloads anything, so a small script has to take the missing documents of the new modules and get them through `data/repofile.py`. It is only needed until the function `download` exists.
4. The command above does the rest.

If a line in the list is needed and missing, the program names the module and stops. It never becomes a blank silently.

`cards.py` shows an answer for each new folder in advance, from the old script. That goes away, because the answer isn't needed for the decision whether we take a module.

## What is a full check?

Until now, it meant running every module again with `rerun_rows.py`. After the switch, it means all of this:

1. The component program runs from nothing, into an empty folder. The results are the same as those in the repo.
2. All tests pass: those of the component program, `spec_test.py`, and those of the old scripts that are still in use.
3. `generate.py` builds the table without an error.
4. Every changed answer, grade and generated BOM since the last check has an explanation.
5. The website builds and has a page for each module.

For small changes, the table in [From alpha to beta](../from-alpha-to-beta.md#how-much-to-test) says how much to test. Until the switch is finished, a full check for the branch means the same five points, because the old script shouldn't run any more (d, 2026-12-25).

## The order of the steps

After each step, everything still works. If a step fails, the step before it still holds.

| Step | What happens | Who does it | What has to be there first |
|---|---|---|---|
| 1 | `components-by-hand.tsv` is filled from today's `modules.tsv` | this session | the fork agrees to this plan |
| 2 | The component program reads this table and adds [what is missing](#which-results-are-kept-in-the-repo) | the sessions for the rules and for the code | step 1 |
| 3 | `generate.py` reads the new results. The new table is compared with today's, row by row, and each kind of difference is explained. The old columns in `modules.tsv` stay for now, but the table no longer reads them | this session | step 2 |
| 4 | The backup, `panel_photos.py`, `commit_chunk.py` and `cards.py` read the new files. The small script for downloads is written | this session | step 2 |
| 5 | Somebody checks the results for personal details in the makers' notes, and d decides about them. **Only then are the results committed,** because a push takes along everything that was ever committed | an agent, d | the last round of rules is built |
| 6 | The website reads the new files, on a branch cut from `website` | this session | steps 3 and 5, reviewed |
| 7 | Full check. d approves the changed answers and the new table | d | conditions 1 to 5 of the beta |
| 8 | `main` gets everything, then the website. The website and the data have to arrive together, because the new pages need the new files | the coordinator, after d's yes | step 7 |
| 9 | What nobody reads any more goes, and `CLAUDE.md` describes the new program | this session, after d's yes | step 8 |

**Until step 9, `comp_basis` and the old columns are still in `modules.tsv`,** although they are out of date. That is on purpose: the website that is online reads them until step 8. In step 9, `components`, `comp_basis`, `comp_conf` and `detector_version` are removed, so that the same fact isn't in two places.

**What can go in step 9,** each with d's yes:

- **The old script for the answers and its helpers:** `components.sh`, `rerun_rows.py`, `part_class.py`, the readers for the file types, `latest_files.py`, `board_backups.py`, `board_copies.py`, `gerber_nosmd.py`, `prefetch.sh`, and their tests
- **The old parts table, BOMs and grades, with their scripts:** `part-observations.tsv`, `part-mounts.tsv`, `derived-boms/`, the three `cpl-` tables, and the lines for generated BOMs in `bom-links.tsv`
- **Lists that `module-files.tsv` has replaced:** `comp_pins.tsv`, `more-places.tsv`, `same-hardware.tsv` and `html-boms.tsv`
- **What has to stay although it looks old:** `scope.py` and `sheets.py`, because the scripts for panels, links and BOMs in other places use them, and the shopping carts in `bom-links.tsv`

## Only d can decide

1. **The names and places of the two new columns.** Recommendation: `assembly grade` and `generated BOM`, at the end of the table.
2. **Whether the results may become public,** after the check for personal details in step 5.
3. **Whether the changed answers go into the table,** in step 7. d gets one short summary.
