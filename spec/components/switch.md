# The switch to the component program

**This page began as a plan** (2026-12-25). d has decided some points, and they are marked. The table on `main` and the public website have used the component program since 2026-12-27. The old scripts aren't deleted yet (step 9). This page says how the main table, the website and the private backup get their results from the component program, and no longer from the old scripts. That is [condition 7](../from-alpha-to-beta.md#when-is-the-beta-finished) for the finished beta. [phases.md](phases.md#beta-as-good-as-today-or-better-with-less-work-for-the-computer) says what the switch includes. [old-scripts.md](../old-scripts.md) says for each old file who needs it.

**The aim:** after a change, one command brings the table up to date, and the website and the backup read the same results. No result gets lost, and nobody has to keep the same fact in two places.

## The main idea

**Only the component program works out facts about components. Everything else reads them** ([rule for all functions](../README.md#one-rule-for-all-functions)).

| | Today | After the switch |
|---|---|---|
| The THT/SMD answer | is in `data/modules.tsv`, and an old script changes it there | is in `answers.tsv`, and nowhere else |
| Why it is so | is a sentence in the column `comp_basis`. Other scripts search this sentence for numbers and file names | is in columns of its own, one for each fact |
| Answers worked out by hand | can only be recognised by the wording of that sentence | are in a small table of their own, which the component program reads |

## Answers that were worked out by hand

**A new table, `data/components-by-hand.tsv`,** has one line for each THT/SMD answer that a person decided or read out of a document. It exists since 2026-12-25, and the component program reads it since 2026-12-26.

| Column | Example | Meaning |
|---|---|---|
| `module` | `p1267` | the module's number |
| `answer` | `THT` | `THT`, `SMD`, `both`, or the word `blank` if somebody left the field empty on purpose |
| `reason` | `the stripboard drawing shows only THT parts` | what the maker's documents show. Visitors of the website read it, so it doesn't speak of d, of us or of our program |
| `for_developers` | `components: d approved it on 2026-09-26` | what only we need: d's decision and d's words, and why the program is wrong. The website shows it only in developer mode. Each entry begins with `components: `, and several are separated by ` \| `. The rules are at the top of `data/public_text.py` |
| `documents` | `DELAY/…/PT2399+DIY+DELAY.jpg` | the files or web pages that the answer rests on, separated by ` \| `: paths in the module's repo, or web addresses. It is empty only if there are none, for example because d knows the module |
| `fingerprints` | `d3e7725341f6` | one for each document, from the version that the answer rests on. `data/by_hand.py` writes them |
| `by` | `d` | `d`, `Claude`, or `not recorded` for old answers. Nobody guesses |
| `date` | `2026-12-25` | when the answer came into our table, or when d decided it |

**The component program reads this table.** `answers.tsv` then has the final answer, and beside it what the program itself would say.

**If the two disagree, the right answer counts.** d, 2026-12-25: 'if the program disagrees with the hand results, then the table should record the correct answer, but the program doesn't necessarily need to be updated.' So neither side wins automatically. The maker's documents show who is right.

- **If the answer by hand is right,** the entry stays, and nobody has to change the program for it.
- **If the program is right,** the entry is deleted.
- **How we do this** (our reading, not d's words): an agent looks at each of these modules before the table goes to `main`, so that no disagreement is left open. Until then, the entry counts, and the full check names the module.

| The program itself | What `answers.tsv` says | What happens |
|---|---|---|
| has no answer, as for p1267 | the answer by hand | nothing. d has decided this (2026-12-25) |
| has the same answer, from the same evidence, as for p1262 | the program's answer | nothing. The entry is only a test now: if a later rule breaks the answer, we notice |
| has the same answer, from other evidence, as p07 had | the answer by hand, until an agent has looked | an agent checks whether the program's evidence shows the answer. If it does, it is added to `documents`, and the program takes over |
| has another answer, as p1215 had (`blank` by hand, `THT` from the program) | the answer by hand, until an agent has looked | the full check names the module if this is new compared with `main`, and an agent looks at the maker's documents. If the entry is right, it stays, and `for_developers` says why the program is wrong. If the program is right, the entry is deleted |

- **Why the program does this, and not the main table:** the website and the main table both show the answer. If each of them combined the two sources, they could disagree.
- **An entry counts even if the program doesn't read its documents.** p1146 and p1265 rest on web pages, and the program doesn't open those. Such a module gets a line in `answers.tsv` too: with the answer by hand if it has an entry, and otherwise with a blank and the reason that its documents are only on a web page.
- **What is in it now:** 67 entries.
  - 61 are answers that somebody read out of a document or that d decided. 15 of them are new since 2026-12-26: a BOM that only names THT parts no longer leads to `THT` by itself, so the program will have no answer for these modules. But photos, drawings or gerbers show that they are THT.
  - 4 are cases in which d overruled the old script: p243, p359, p695 and p1085.
  - p1202 and p1215 are blank on purpose.
  - The program finds 36 of the 67 by itself (2026-12-26), and has no answer for 30. One of these is p1215, which is blank on purpose. For p1202, it says `both`, and somebody has checked that this is wrong. No entry waits for somebody to look at it.
- **What isn't in it:** 19 answers for which a script had counted the parts, and a person had only named the files: p14 to p23, p25, p29 and p904 to p910. The component program finds the same answers by itself, so there is nothing to protect. Other blanks, such as 'schematic PDF only', only mean that nobody could tell. They need no entry either.
- **p1120 (`SMD`) and p569 (`THT`)** came in on 2026-12-26, after d had agreed to the reasons: 'this reasoning justifies the answers.'
- **If a maker changes a document** that an entry rests on, `python3 data/by_hand.py` names the entry, because the fingerprint no longer fits. The component program will use the same function for its report. The entry still counts until somebody has looked. Then `--looked p1267` writes the new fingerprint.
- **The tests of the program look at `program_answer`, never at `answer`.** The same is true for `diagnose.py`. Otherwise, an answer by hand would count as a success of the program.
- **When does the program take over?** An answer by hand is a temporary stand-in. As soon as the program finds the same answer from the same evidence, it takes over, and the answer by hand becomes a test (d, 2026-12-27).
  - **The program works this out by itself in every run.** Nobody marks an entry. `compared` in `answers.tsv` says which row of the table above applies ([the exact rule](spec-post-beta.md#what-if-somebody-has-worked-out-the-answer-by-hand)).
  - **An entry that is only a test stays in the table.** It is deleted only if the program turns out to be right, if the maker has changed the design and the answer no longer fits, or if the module leaves our table (d, 2026-12-28: 'ok this is a good rule').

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

**The results aren't committed after every run,** but only when they belong to a state that is meant to stay. Each version makes the repo bigger.

**What was missing in these files.** The component program has added all of it (step 2, 2026-12-26):

| File | What is missing | Who needs it |
|---|---|---|
| `answers.tsv` | `by`, `program_answer` and `reason_by_hand`, as described above | main table, website |
| `answers.tsv` | how many components the answer rests on: SMD, SMD chips, THT, THT chips, panel hardware, and those that are still unclear. Only the program knows which rows of the parts table it has counted | website. It shows these numbers today |
| `answers.tsv` | one grade for the whole module: [the lowest one](spec-post-beta.md#which-grade-does-the-whole-module-get) of its boards that have SMD components. It is `no-smd` only if no board has any. If a board that counts has no grade, for example because its file is missing, the module has none either, and the reason says so | website. Its visitors can filter by it today. The table shows the grades of all boards |
| `answers.tsv` | the repo and the commit that the results come from, such as `VoltageFoundryMod/ForgeSeries-Hardware@751f79b`. The repo has to be there too, because the files of 8 modules are in another repo than the one in `modules.tsv` (p29 and p904 to p910) | main table. It has to notice results that are out of date |
| `generated-boms/` | GitHub can't show a table if a cell has a bare straight quotation mark, as in `1/4"`. 8 of the first 475 files had one. The maker's value doesn't change, but the cell is written as in a CSV file: `"1/4"""`. GitHub shows that correctly (checked with the old BOM of p224). Every script that reads these files then has to read them in the same way | everybody who follows the link |

## Who reads what

### Main table (`data/generate.py`)

| Today | After the switch |
|---|---|
| `components` in `modules.tsv` | `answers.tsv` |
| the numbers in `comp_basis`, to check the answer | not needed. The tests of the component program check this |
| `comp_conf` and `detector_version`, to find answers that are too old | the commit in `answers.tsv` |
| `enrichment-audit.md` showed `comp_basis` | it shows the answer, where it comes from, and the reason for a blank or an answer by hand |
| requests to look at a module, such as '2 board files pooled' | only what `answers.tsv` names: new, missing and unreadable documents, and entries by hand that differ |

`generate.py` stops if a module has no line in the results, or if they come from another commit than the one in `modules.tsv`, or in `inventory.tsv` for files in another repo. Otherwise, a new module would get a blank, and nobody would know why. Modules from web pages have no commit, so only the first check applies to them.

**Two new columns.** d has decided that they come with the beta (2026-12-24), and has agreed to these names and places (2026-12-25, 'ok'):

| Column | Example | Place |
|---|---|---|
| `assembly grade` | `main: cpl-ready, control: no-smd` | 14, after `build guide` |
| `generated BOM` | a link to the module's folder in `generated-boms/`, or blank | 15 |

- **At the end,** because the columns `Panel`, `photo` and `build guide` were added there too, and nothing that counts columns breaks.
- **If a module has only one board,** the cell has only the grade, without a name. If a board has none, the cell says why, for example `control: missing`.
- **The legend row** says `parts-identified \| cpl-ready \| needs-cleanup \| no-smd` and `link`. `generate.py` adds both, because `handwritten-origin.csv` is never changed. The legend only names the grades. [Their order from best to worst](spec-post-beta.md#assembly-grade) is another one.

### Website (`site/build.py`)

| Today | After the switch |
|---|---|
| `components`, and the numbers of parts from `comp_basis` | `answers.tsv` |
| which BOMs belong to a module: worked out from file names, `comp_basis` and `html-boms.tsv` | `module-documents.tsv`: the BOMs and iBOMs that the program uses |
| which boards and schematics the viewer shows: worked out in the same way | `module-documents.tsv` |
| generated BOMs: lines in `bom-links.tsv`, and `derived-boms/` | `generated-boms.tsv` and `generated-boms/` |
| links to BOMs that people have added: `bom-links.tsv` | the same, wherever a link leads. The website shows them together with the BOMs from `module-documents.tsv`, and each file only once |
| `cpl-rows.tsv`, `cpl-audit.tsv`, `cpl-shipped.tsv` | `grades.tsv`, and the grade of the module in `answers.tsv` |
| 'Evidence': the text of `comp_basis` | a sentence made from the columns of `answers.tsv` |

- **Why the added links have to stay:** they aren't only shopping carts and online sheets. 28 of them lead to files in the makers' repos that the program doesn't know as documents of the module, such as the build guides of p512 to p517.
- **No link gets lost unnoticed.** Before the website changes, a script compares each module's page with today's: every BOM, board and schematic that it links to is still there, or its absence has an explanation.
- **The pages don't get a new design here.** They show what they show today, from new files. What the website should show at all is [an open question of its own](../website/spec.md#what-isnt-decided).
- **Two things disappear:** the number of parts on the back of a board, because it doesn't matter (d, 2026-09-28), and the version of the old detector.
- **The column `bom` in `modules.tsv` stays for now.** For 62 modules, it is the only place that says that there is a BOM, for example in a README that the program can't read. It belongs to `details`.

### Private backup (`data/backup_files.py`)

It has to keep every file that one of our answers comes from. Today, it finds these files in `comp_basis`, `part-observations.tsv`, `html-boms.tsv` and `cpl-shipped.tsv`.

- **After the switch, `module-documents.tsv` replaces all four.** It names the documents of each module, with the repo. That also solves modules whose board is in another repo.
- **The documents in `components-by-hand.tsv` are added,** because the program doesn't recognise all of them, for example the drawing of p1267. The other lists that the backup reads today stay, such as `bom-links.tsv`.
- **What doesn't count:** automatic copies, and files without components, such as most panels. No answer rests on them. The backup's own rule goes on deciding about them.
- **No file has dropped out unnoticed** (compared on 2026-12-26). The new list has 11,014 files, and the old one had 6,663. It has more because it also names all gerbers and schematics of a module. 188 files of the old list aren't in the new one. All of them are in the backup already, and each has an explanation: 95 belong to boards without components, 67 are ruled out in `skips.tsv` or `components-skips.tsv`, 17 are in a folder that isn't part of the module, and 9 are placement files without a component.
- **The 52 files that were missing in the backup are in it since 2026-12-27.** 42 were copied from this Mac (6.5 MB), and 10 were downloaded (5.7 MB), such as the drawing of p1267. All 52 were checked: right place, right contents, and no older file changed.
- **Nothing in the backup is deleted or changed.** The script only decides what is still missing there.

### Panels and photos (`data/panel_photos.py`)

If several modules share a folder, this script finds out from the board names in `comp_basis` which panel belongs to which module. Now it takes the board names from `module-documents.tsv`. For a module that has no results yet, it takes them from `data/module-files.tsv`. For the 179 modules that share a folder, no panel and no picture has lost its module. Six modules get more pictures, because their boards weren't known before (p835, p838, p941 and p1065 to p1067).

### Other scripts that read the old columns

These old scripts used the four old columns or their answers:

| Script | What happens to it |
|---|---|
| `components.sh`, `rerun_rows.py`, `prefetch.sh`, `part_observations.py`, `derive_board_bom.py`, `cpl_audit.py` | they go in step 9. The component program does their work |
| `blanks.py` | it goes in step 9. `answers.tsv` gives the reason for each blank |
| `multiboard.py` | it is deleted in step 9. It reads the old answers in `components-out.tsv`, not `modules.tsv`. Nobody uses its list any more, also not `cards.py` |
| `compare_table.py` | it compared the program with the old column. Since 2026-12-28, that column doesn't exist, so the script only says this and stops. Proposal: delete it together with the last paragraph about it in `data/components/README.md`. `answers.tsv` names the answer of the run before, and the full check compares with `main` |
| `diagnose.py` | it reads from the old column which modules have no answer. In step 2, it gets this from `answers.tsv` |

## One command for everything

`docker/run.sh python3 data/generate.py` does this in order:

1. It fills the input folder.
2. It runs the component program. Without changes, that takes about 4 minutes. The first run in a new worktree starts from nothing, because the folder `data/components/current/.state/`, which saves this time, isn't in git. Such a run takes about 11 minutes if nothing else is running, and much longer beside another large run: on 2026-12-27, it took 42 minutes beside a full check. So run it in the background, and don't stop it because it seems slow.
3. It builds the main table and says what has changed: answers, grades and generated BOMs.
4. It says which files are missing in the backup.

A run can also change the saved results of other modules, for example when a document has reached the shared file store since the last run. Look at which modules changed, and name them in the commit.

With `--table-only`, it skips the first two steps. That is for changes that have nothing to do with components, such as a new type. The website is built from the same files when they reach the branch `website`.

**Two things still need d's yes:** downloading files, and publishing.

## A new module

Until now, `commit_chunk.py` started an old script to get the answer. Now:

1. Whoever adds the module gets its texts and its card first, and then writes its row with `commit_chunk.py`, without anything about components.
   - A new repo first needs its line in `data/inventory.tsv` and its list of files in `data/trees/`, from `data/clone_all.sh`. The main folder of a repo is written as a dot.
   - `data/extract.sh` saves what the README and the licence say. It reads lines with `owner/repo`, a tab and the folder. It can download these files, so it needs d's yes. Without this step, `cards.py` writes 'no LICENSE file, no README statement', although nobody has looked.
   - `docker/run.sh python3 data/cards.py N` shows the next N folders. For certain folders, or a folder that already belongs to a module, list them in a file inside this project, one `owner/repo|folder` per line, and run `docker/run.sh env KEYS=FILE python3 data/cards.py`.
2. **The same command writes the line in `data/module-files.tsv`,** if [the list needs one](phases.md#our-list-of-the-files-of-each-module). That is the case if several modules share a folder, or if a folder has an SMD and a THT build. Whoever adds the module names the files in the decision, with `files`. If the folder belonged to one older module until now, the command asks for the files of that module too. If something is missing or wrong, it writes nothing. Nobody has to edit two tables by hand.
3. The command below brings the table up to date and finds out which documents the module has.
4. `python3 data/get_documents.py p1268` says how many of these documents have no copy here, and how big they are. With d's yes, `--get` and the number, it downloads them. Then the command below runs once more. The component program never downloads anything itself. This small script is only needed until the function `download` exists.
5. Nothing else is needed. The same command also writes which files the values in `layout` and `schematic?` rest on, or why the cell is blank. If a value and the files don't fit together, the module is on the list `data/to-look-at.tsv`.

The command is `docker/run.sh python3 data/generate.py`.

If a line in the list is needed and missing, the program names the module and stops. It never becomes a blank silently.

`cards.py` showed an answer for each new folder in advance, from the old script. That is gone, because the answer isn't needed for the decision whether we take a module.

## A newer version of a module

These steps come from the first module that was done this way (p355, 2026-12-27).

1. Find out whether it is the same circuit. If it isn't, it is a new module.
2. Correct the commit and its date in `data/inventory.tsv`. No script does this. Ask GitHub for both with one command, where REPO is `owner/repo`, and copy them from its answer:

   ```bash
   gh api repos/REPO/commits/HEAD --jq '.sha[0:7], .commit.committer.date'
   ```

   - The first line of the answer is the newest commit, shortened to seven characters. Copy it into the column `head_sha`.
   - The second line is the date of this commit. Write it into the column `updated` in the form that is used there: `2026-12-16T13:34:46Z` becomes `Dec 16, 2026`. `generate.py` can only read this form. If the date looks different, it doesn't compare it with `modules.tsv`, and doesn't say so. In most older lines, the date is the one that GitHub shows as 'Updated' in d's star list, so it can differ from the date of the commit.
   - Then delete the repo's list in `data/trees/`, and run `data/clone_all.sh` and `python3 data/repofile.py --index REPO`. Do this right away: `clone_all.sh` always takes the list of the newest commit, and not of the one in `inventory.tsv`. If the maker changes something in between, the two don't match.
3. The commit counts for all modules of this repo. Correct it in all their rows in `data/modules.tsv`: `sha` is the same as `head_sha`, and `date` is the year and the month, such as `2026-12`. `generate.py` stops if one of them differs from `inventory.tsv`. Look also at whether their files have changed.
4. Correct everything in the module's row that describes the old version, also `build_notes` and `for_developers`: a warning about the old board may be wrong for the new one. Correct its line in `data/module-files.tsv`.
5. Enter the old version's folder in `data/skips.tsv`, with the reason.
6. Look at everything that was entered by hand for the old version: `components-by-hand.tsv`, `bom-links.tsv`, and the tables for photos and panels. If the old files still exist, no script notices that such an entry is out of date.
7. Run `skip_panels.py`, `runlist.py` and `readme_links.py`. Give `panel_photos.py` one line with the module's number, repo and folder, separated by tabs. It prints its results, so copy them into the row. Start it with `--save-files`, so that it also saves the module's panel files in `data/panel-files.tsv`: the website takes its links from there. `generate.py` stops if one of these files isn't in the new list of the repo. Leave out `--checks` for a single module.
8. Run the command from 'A new module', then `get_documents.py`, as in step 4 there.

## What is a full check?

**It is one command** (d, 2026-12-27: 'no reason to do double work when the program is perfectly capable of handling it automatically'):

```bash
python3 data/full_check.py --site FOLDER
```

FOLDER is the folder with the branch `website`. With `--no-site`, the website is left out. The command takes about half an hour, changes nothing in the repo, and prints one line for each part. It says what somebody has to look at. Nobody repeats these checks by hand.

1. **Results:** the component program runs from nothing into an empty folder. Its results have to be the same as those in the repo.
2. **Tests:** all tests pass, also those of the component program and `spec_test.py`, and `by_hand.py` finds nothing to look at.
3. **Table:** everything is committed, and the table in the repo is exactly what `generate.py` builds.
4. **Changes:** it names what has changed in the table since `main`. A lost answer, a lost module, or an answer by hand that somebody has to look at counts as a fault. Somebody still has to explain the other changes.
5. **Private things:** there are none in the commits that aren't on GitHub yet.
6. **Website:** it is built from the same data and has a page for each module. No link inside it is dead, and its own tests (`site/*_test.py`) and its browser tests pass. The test of the KiCad viewer runs only if the viewer's code differs from the published website: the folder `site/kicanvas/` and the viewer's part of `site/build.py` (d, 2026-12-28: 'we can run it when we change the code for the viewer'). Otherwise, the report says that it was left out.

A part that couldn't run counts as wrong, never as fine.

For small changes, the table in [From alpha to beta](../from-alpha-to-beta.md#how-much-to-test) says how much to test. Until the switch is finished, a full check for the branch means the same, because the old script shouldn't run any more (d, 2026-12-25).

## The order of the steps

After each step, everything still works. If a step fails, the step before it still holds.

| Step | What happens | Who does it | What has to be there first |
|---|---|---|---|
| 1 | `components-by-hand.tsv` is filled from today's `modules.tsv` (done, 2026-12-25) | this session | the fork agrees to this plan |
| 2 | The component program reads this table and adds [what is missing](#which-results-are-kept-in-the-repo) (done, 2026-12-26) | the sessions for the rules and for the code | step 1 |
| 3 | `generate.py` reads the new results. The new table is compared with today's, row by row, and each kind of difference is explained. The old columns in `modules.tsv` stay for now, but the table no longer reads them (done, 2026-12-26. The new table is committed, 2026-12-27) | this session | step 2 |
| 4 | The backup (after the comparison of the two lists), `panel_photos.py`, `commit_chunk.py` and `cards.py` read the new files. The small script for downloads is written (done, 2026-12-26) | this session | step 2 |
| 5 | Somebody checks the results for personal details in the makers' notes (done, 2026-12-26: no e-mail address, no phone number and no postal address), and d decides about them (d, 2026-12-27: 'yes the results may become public'). **Only then are the results committed,** because a push takes along everything that was ever committed | an agent, d | the last round of rules is built |
| 6 | The website reads the new files, on a branch cut from `website`. The links on each module's page are compared with today's (done, 2026-12-27) | this session | steps 3 and 5, reviewed |
| 7 | Full check. d approves the changed answers and the new table (done, 2026-12-27) | d | conditions 1 to 5 of the beta |
| 8 | `main` gets everything, then the website. The website and the data have to arrive together, because the new pages need the new files. The new text of `CLAUDE.md` comes along, because every new session would otherwise follow the old rules. d sees it before (`main` and the website are done, 2026-12-27. The text of `CLAUDE.md` isn't) | the coordinator, after d's yes | step 7 |
| 9 | What nobody reads any more goes | this session, after d's yes | step 8 |

**The four old columns are no longer in `modules.tsv`** (2026-12-28, d agreed if they were really out of date). `components`, `comp_basis`, `comp_conf` and `detector_version` were deleted before the rest of step 9, so that the same fact isn't in two places. The old scripts that read them can't run any more: `rerun_rows.py`, `part_observations.py`, `derive_board_bom.py`, `cpl_audit.py` and `blanks.py`. Nobody needs them. To look something up, use the version of `modules.tsv` in commit `d6ad83af1`.

**What can go in step 9.** d, 2026-12-27: 'If they are truly useless, then delete them. But we need to verify that they are truly irrelevant/obsolete before we do that. If they contain any leads for future work, we should take note of that.'

**It has been tried** in a copy without these files (2026-12-27): all remaining tests pass, the table stays the same, and all 1,164 pages of the website too. No script that stays starts or reads one of them, only a few comments name them. [What the old files still teach us](../old-scripts.md#what-the-old-files-still-teach-us) keeps the leads.

- **The old script for the answers and its helpers:** `components.sh`, `rerun_rows.py`, `part_class.py`, `kicad_parts.py`, `eagle_parts.py`, `easyeda_parts.py`, `ibom_parts.py`, `bom_parts.py`, `html2tsv.py`, `xl2tsv.py`, `zip_json.py`, `gerber_nosmd.py`, `gerber_paste.py`, `board_backups.py`, `board_copies.py`, `prefetch.sh`, `components-out.tsv`, `blanks.py`, `multiboard.py`, `multiboard.tsv`, `known_parts.tsv`, `sch_trial.sh`, `kicad_sch_parts.py`, `classify.sh`, and their tests
- **The old parts table, BOMs and grades, with their scripts:** `part_observations.py`, `part-observations.tsv`, `part_mounts.py`, `part-mounts.tsv`, `derive_bom.py`, `derive_board_bom.py`, `derived-boms/`, `cpl_audit.py`, `cpl_check.py`, `cpl_shipped.py`, the three `cpl-` tables, and the lines for generated BOMs in `bom-links.tsv`
- **Lists that `module-files.tsv` has replaced:** `comp_pins.tsv`, `more-places.tsv`, `same-hardware.tsv` and `html-boms.tsv`

**What has to happen first:**

1. **The new `CLAUDE.md` is in place.** Today's text still tells every session to run `rerun_rows.py` and `part_class_test.py`.
2. **The 61 test cases of `part_class_test.py` become tests of the component program.** Until then, this file stays.
3. **The search for the website is decided.** Its branch still reads `part-observations.tsv`. It has to use the parts table of the component program instead.
4. **`prefetch.sh` also started `extract.sh`,** which reads licences and makers out of READMEs. Whoever adds modules then starts `extract.sh` directly.

**What stays although it looks old:** `scope.py`, `modulefiles.sh`, `moduledirs.sh` and `sheets.py`, because the scripts for panels, links and BOMs use them. `latest_files.py`, because `cards.py` uses it. `kicad_stubs.sh`, because `clone_all.sh` uses it. `flat_boards.py`, for adding modules. `test-rows.tsv`, because of its reasons. And all links in `bom-links.tsv` that people have added.

## Only d can decide

1. **Whether the results may become public.** d is asked after the check for personal details in step 5.
2. **Whether the changed answers go into the table,** in step 7. d gets one short summary, and it comes from the session that finishes the rules. d has approved the 93 new and 7 changed answers of the last run provisionally, and p1202 and p1215 stay blank (2026-12-26: 'yes i provisionally approve them blindly'). So we can build and compare the new table with them. Three answers of today's table would have become blank, and the approval doesn't cover them. So they have entries by hand now: p245 and p741 keep today's answer, and p379 changes from `SMD` to `both` (d, 2026-12-26). With the changes since then, the comparison in step 7 should show 94 new and 9 changed answers. The new ones include p1120 and p569, which d has decided. The ninth is p195, which becomes `THT` (d, 2026-12-26: 'yes version 2 should be THT based on the info'). It needs no entry by hand: the older version of its board goes into `components-skips.tsv`, and then the program says `THT` by itself. d hasn't looked at single modules. That is why none of these answers counts as decided by d, and why an agent checks each changed answer in the maker's document before step 7. The new table still needs d's yes then.

Later, d's yes is also needed for the new text of `CLAUDE.md` (step 8) and for everything that is deleted (step 9).
