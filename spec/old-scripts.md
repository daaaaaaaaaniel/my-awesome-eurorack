# How the new programs replace the old scripts

This page keeps track of the old scripts and tables in `data/`: what each one does, which new program replaces it, and who still needs it until then. So nobody has to guess whether a file can be deleted. d asked for it on 2026-12-25. The [overview](README.md) describes the new programs.

**Three rules**

1. An old file may only be deleted when its line says 'yes', and that needs d's approval.
2. When a new program takes something over, the same change updates this table.
3. If no replacement is planned for a file, the line says so. That also shows what the new specs have forgotten.

**Checked against:** commit 88e54d33b, on 2026-12-25, with the newest pages of two other branches: `spec/components/phases.md` on `claude/read-components-once-063313` (79f98a2a9), and `spec/modules/` on `claude/modules-spec-b52236` (11a24e433). The website is the branch `website` (fd3cd8a4c).

**Changed since then:** the component program takes the files of each module from `module-files.tsv` and reads no old results for it any more (c46651d46, 2026-12-25). Its input and all its results stayed the same. The lines of seven tables below are corrected for this.

## What the old files still teach us

d, 2026-12-27: 'If they contain any leads for future work, we should take note of that.' So this section lists what we looked at before anything is deleted. A deleted file isn't gone: git keeps every old version.

| Old file | What is in it that we may need later | Where it is now |
|---|---|---|
| `part_class_test.py` | 61 components that the old script once misread, each with its module | **Nowhere else yet.** They should become tests of the component program. See below |
| `test-rows.tsv` | 100 modules of every kind, each with the reason why it is difficult | nowhere else. **The file stays** |
| `known_parts.tsv` | one part number that d identified: LCSC C286227 is a heatsink (p71, p72) | the component program already gets it right without this table |
| `comp_pins.tsv` | why some files of a module don't count | the reasons are in `components-skips.tsv`, and the files that count in `module-files.tsv` |
| `board_copies_test.py`, `board_backups_test.py`, `kicad_parts_test.py` | boards that are there twice, backups, and names with a space in them | the rules are in [the specification](components/spec-beta.md). Nobody has run these cases with the component program yet |
| `modules.tsv`, columns `comp_basis` and `comp_conf` (deleted on 2026-12-28; commit `d6ad83af1` still has them) | remarks by people about the answers of 20 modules | 19 are in `components-by-hand.tsv`. The other one (p68: the board file is empty) is what the program finds by itself |

**The 61 components, tried with the component program (2026-12-27):** for 51 of them, it gives the same result as the old script. Of the other ten, six are right in the parts table, where the program knows more than in this test. The fork of the coordinator looked the cases up in the parts table too. Four gaps remain. No answer in the main table depends on them:

- **A relay counts as panel hardware** (`Relay_THT:Relay_DPDT_Panasonic_JW2`, p462). It is soldered to the board like any other component.
- **A connector with a rare name has no kind** (`Connector-new:HW4-SMD-2.0-90D`, p912).
- **A single pad in a BOM has no kind** (`SIL-1`, p381).
- **A hole for a pot counts as panel hardware** (`Eurorack:Mech-Potentiometer-Hole_level`, p312).

**An idea in `gerber_nosmd.py`** that isn't on our other pages: solder paste is only printed where a factory places a part. Test points and solder jumpers often have an opening in the solder mask, but no paste. So for counting flat pads, the paste layer can be better than the mask layer. If there is no paste layer, that proves nothing, because Eagle doesn't write one by default.

**Measurements in the comments** of `board_copies.py` (198 modules with several boards) and `board_backups.py` (498 zips with backups): they stand only there.

**One file from `html-boms.tsv` is on no other list:** `Development/Eurorack Set 9/RectangularThing-SOICs-TWEAKS.html` (p1086), a list that the maker exported in February 2018. It belongs to an earlier version: 29 components of the board are missing in it, and others have another value, for example `R28` and `R41`. So the website doesn't link it. It links two newer BOMs by the maker.

**The last commit that has all old files** is 9eff20a5a on `main`. `git show 9eff20a5a:data/components.sh` shows one of them.

### Open issues about the old scripts

This is only a list. d decides which issues are closed or changed.

| Issue | What the component program has settled | What still holds |
|---|---|---|
| [4](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/4), known THT/SMD faults | plug-in boards (p183, p1207), p918, p1068, versions and copies of a file, and gerbers behind a BOM that doesn't settle the answer | p1202 and p1215 (template instead of a board), and p1065 to p1067 (one board, three modules) still need a person |
| [9](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/9), faster detector | all of it | nothing |
| [12](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/12), how much to check | [a table for the component program](from-alpha-to-beta.md#how-much-to-test), and one command for the full check | other scripts have no such table |
| [16](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/16), boards in another repo | all eight modules have their boards, also on the website | nothing |
| [30](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/30), parts table out of date | one run makes all results, and `generate.py` stops if they don't fit the table | nothing |
| [31](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/31), read the components once | the table, the website and the backup use the results | the search on the website, and deleting the old files |
| [3](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/3), one entry for each part | `part-numbers.tsv` has the part numbers | the idea itself. It is in [phases.md](components/phases.md) under 'Full version' |
| [20](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/20), a generated BOM for every module | nothing | the idea. It is in `phases.md` |
| [28](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/28), parts connected with wires | nothing | the idea. It is in `phases.md` |
| [29](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/29), search for a kind of part | nothing | the idea |
| [2](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/2) and [22](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/22) | only the parts about THT/SMD answers | the rest. Nobody has compared them point by point |

## How to read the table

- **Where the files are:** in `data/`, unless another folder is named.
- **Replaced by:** 'probably' means that no page of the new program says so yet. **Nothing planned** means that no page mentions this work.
- **Who else still needs it:** the scripts, programs and people that would miss the file. 'By hand' means that no script starts it, but somebody does, mostly because `CLAUDE.md` says so.
- **`component program`** is the new program in `data/components/`. [Its README](../data/components/README.md#files-outside-this-folder-that-must-stay) lists every old file that it needs, with the reasons. If this page and the README differ, the README counts.

| Can it go? | Meaning |
|---|---|
| yes | d has approved it. No line says this yet |
| ask d | nothing uses it any more. It is on the [short list for d](#short-list-for-d) |
| not yet | something still needs it, or its replacement isn't finished |
| no | it is evidence or a record that we may still need |

## The table

| Old file | What it does | Replaced by | Who else still needs it | Can it go? |
|---|---|---|---|---|
| **The base of everything** | | | | |
| `repofile.py`, `repofile_test.py` | finds our copy of a maker's file, or downloads it. Knows which files are addressed to AI agents | probably `crawler`, `download` and `backup` | component program, `docker/run.sh`, 15 old scripts | not yet |
| `modules.tsv` | the modules, with all their details and the evidence | `modules`, `components` and `details`, each for its part | component program, website, most old scripts | not yet |
| `inventory.tsv` | the makers' repos, with the pinned commit of each | probably `crawler` | component program, website, most old scripts | not yet |
| `clone_all.sh` | saves the list of files of each new repo in `trees/` | `crawler` | by hand, for new repos | not yet |
| `trees/` | the saved lists of files | `crawler` | website, most old scripts. Not the component program | not yet |
| **THT/SMD answer** | | | | |
| `components.sh` | works out the THT/SMD answer | `components`, when the beta is finished | `rerun_rows.py`, `commit_chunk.py`, `prefetch.sh` | not yet |
| `part_class.py`, `part_class_test.py` | decides what each component is | `components` | `components.sh`, `board_copies.py`, `derive_board_bom.py` | not yet |
| `kicad_parts.py`, `kicad_parts_test.py` | reads KiCad boards | `components` | `components.sh` | not yet |
| `eagle_parts.py` | reads Eagle boards | `components` | `components.sh` | not yet |
| `easyeda_parts.py` | reads EasyEDA files | `components` | `components.sh` | not yet |
| `ibom_parts.py` | reads iBOMs | `components` | `components.sh`, `part_observations.py` | not yet |
| `bom_parts.py` | reads the rows of a BOM | `components` | `components.sh` | not yet |
| `html2tsv.py` | turns a BOM in an HTML file into a table | `components` | `components.sh`, `part_observations.py` | not yet |
| `xl2tsv.py` | turns a spreadsheet into a table | `components` | `components.sh` | not yet |
| `sheets.py` | reads spreadsheets, and stops if it can't | `components` for BOMs. The other users: nothing planned | 7 old scripts, such as `find_boms.py` and `cpl_audit.py` | not yet |
| `zip_json.py` | takes EasyEDA files out of archives | `components` | `components.sh` | not yet |
| `gerber_nosmd.py` | finds out from gerbers whether a board has SMD parts | `components` | `components.sh` | not yet |
| `latest_files.py` | leaves out older versions of a file | `components`. Perhaps `modules` later, for all functions | `components.sh`, `cards.py`, `part_observations.py` | not yet |
| `board_backups.py`, `board_backups_test.py` | leaves out backup copies of a board | `components`. Perhaps `modules` later | `components.sh` | not yet |
| `board_copies.py`, `board_copies_test.py` | counts a board that is there twice only once | `components` | `components.sh` | not yet |
| `kicad_stubs.sh`, `kicad-stubs.tsv` | finds empty KiCad boards and takes them out of `trees/` | `components`, which leaves out empty boards itself | `clone_all.sh`, `components.sh` | not yet |
| `known_parts.tsv` | part numbers that people have identified. So far one, a heatsink | probably `components`. Its word lists don't have this number yet | `part_class.py`, `components.sh` | not yet |
| `comp_pins.tsv` | which of several files belong to a module | `modules`, when its beta is finished | `rerun_rows.py`, `part_observations.py`, `cpl_audit.py` | not yet |
| `html-boms.tsv` | BOMs whose names don't show that they are BOMs | probably `modules` | website, `components.sh`, 3 more old scripts | not yet |
| **Parts table, BOMs and assembly grades** | | | | |
| `part_observations.py` | makes the old parts table | `components` | `derive_board_bom.py`. Nobody runs the script itself any more (d, 2026-12-25) | not yet |
| `part-observations.tsv` | the old parts table | `components` | `backup_files.py`, `part_mounts.py`, the new search of the website | not yet |
| `part_mounts.py`, `part-mounts.tsv` | lists for each part number whether it is SMD or THT | `components`, with `part-numbers.tsv` | nobody | ask d |
| `derive_bom.py` | generates BOMs from KiCad files | `components` | `kicad_parts.py`, `derive_board_bom.py`, `part_observations.py` | not yet |
| `derive_board_bom.py` | generates BOMs from Eagle and EasyEDA files | `components` | by hand | not yet |
| `derived-boms/` | the generated BOMs | `components` | website | not yet |
| `bom-links.tsv` | links to BOMs, also to shopping carts and generated BOMs | `details` for carts and online sheets, `components` for generated BOMs | website, 6 old scripts | not yet |
| `cpl_audit.py`, `cpl_check.py`, `cpl_shipped.py` | work out the assembly grades | `components` | by hand | not yet |
| `cpl-audit.tsv`, `cpl-rows.tsv`, `cpl-shipped.tsv` | the assembly grades | `components` | website, `generate.py`, `backup_files.py` | not yet |
| **What is a module?** | | | | |
| `scope.py`, `modulefiles.sh`, `moduledirs.sh` | find the folders of modules and the files in them | `modules`, when its beta is finished | 10 old scripts directly, and `components.sh` and `extract.sh` | not yet |
| `triage.tsv` | which repos we take, and why not | `modules`, when its beta is finished | `flat_boards.py`, `recheck.py`, `runlist.py`, `triage_md.py` | not yet |
| `triage_md.py` | makes the page `triage.md` from `triage.tsv` | probably `modules`, with `repos.tsv` | by hand | not yet |
| `skips.tsv` | folders without a row of their own, and why | `modules`, when its beta is finished | component program, 6 old scripts | not yet |
| `needs-ruling.tsv` | questions for d | `modules`, for the questions about modules | `questions.py`, `cards.py`, `commit_chunk.py`, `full_check.py`, people | not yet |
| `questions.py`, `questions_test.py` | find out which modules of the table a question for d is about, by its repo and folder. They aren't old, but new since 2026-12-28 | `modules`, for the questions about modules | `generate.py`, for `to-look-at.tsv` | not yet |
| `skip_panels.py`, `skip-panels.tsv` | work out which module a folder from `skips.tsv` belongs to | probably `modules` | table: component program, `panel_photos.py`, `backup_files.py`. Script: by hand | not yet |
| `module-files.tsv` | which files belong to which module. It isn't old, but new since 2026-12-25. People keep it for now | `modules`, when its beta is finished | component program, `component_results.py`, `commit_chunk.py` (reads and writes it), `backup_files.py` | not yet |
| `components-skips.tsv` | files that the component program leaves out. It isn't old, but new since December | probably `modules` | component program | not yet |
| `more-places.tsv`, `same-hardware.tsv` | corrections for the input of the component program, from December | `module-files.tsv`, which has their content and their notes | nobody | ask d |
| `flat_boards.py` | lists folders with several boards | probably `modules`, with its report | by hand, for example for [issue 18](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/18) | not yet |
| **Adding new modules** | | | | |
| `runlist.py`, `runlist.tsv` | list the folders that nobody has looked at yet | probably `modules`, with its report | `commit_chunk.py`, `prefetch.sh`, `cards.py` | not yet |
| `prefetch.sh`, `components-out.tsv` | collect everything about new folders in advance | probably `modules` and `components` | `multiboard.py`, `blanks.py`, which nobody uses either | ask d |
| `multiboard.py`, `multiboard.tsv` | guess why a folder has several boards | probably `modules` | nobody (checked on 2026-12-28) | ask d |
| `file_evidence.py`, `file_evidence_test.py` | writes which files the values in `layout` and `schematic?` rest on, and says which links `schematic?` may hold. It isn't old, but new since 2026-12-28 | `details`, which takes the files from `components` in the same way | `generate.py`, in every run | not yet |
| `extract.sh`, `readme-extracts/` | take licence, maker and similar lines out of READMEs | `details` for the licences (d, 2026-12-26), probably also for the rest | `prefetch.sh`, `cards.py`, by hand | not yet |
| `cards.py`, `commit_chunk.py`, `drafts/current.json` | prepare the row of a new module, and write it after somebody has decided | probably `modules` and `details`. How they share this work isn't planned | by hand, for new modules | not yet |
| `deferred.tsv` | folders that were postponed. It is empty now | probably `modules`, with the kind `set aside` | `cards.py`, `commit_chunk.py` | not yet |
| other files in `drafts/` | decisions from September and October that are already in the main table | nothing planned, and nothing needed | nobody | ask d |
| **Changes and copies of the makers' files** | | | | |
| `backup_files.py`, `backup_files_test.py` | decide which files belong in the private backup, and add them | `backup` | `generate.py`, and by hand | not yet |
| `recheck.py`, `recheck_test.py`, `rechecks.tsv`, `recheck-done.tsv` | look for changes in repos that we have left out for now | `crawler` finds the changes, `modules` reports them | `generate.py` can stop without a recheck | not yet |
| `web_fetch.py`, `web-sources.tsv`, `web-links.tsv` | save web pages that modules rest on, and what they link to | not decided. The [notes on the crawler](crawler/spec.md#what-isnt-decided) have the question | `generate.py` | not yet |
| **Details of the modules** | | | | |
| `panel_files.py`, `panel_files_test.py`, `panel-files.tsv` | the list of all panel files, one line for each file, and the program that reads and writes it. It isn't old, but new since 2026-12-28 | `details` | `panel_photos.py --save-files` writes the list. `generate.py`, `backup_files.py` and the website read it | not yet |
| `panel_photos.py`, `panel_shared_test.py`, `panel_svg_test.py` | find panels, HP, photos and build guides | probably `details` | `commit_chunk.py` | not yet |
| `panel-includes.tsv`, `panel-excludes.tsv`, `panel-sizes.tsv` | decisions about single panels, made by hand | probably `details`. No page mentions these tables yet | `panel_photos.py`, `backup_files.py` | not yet |
| `photo-includes.tsv`, `photo-excludes.tsv` | decisions about single photos, made by hand | probably `details`. No page mentions these tables yet | `panel_photos.py`, `generate.py`, `backup_files.py` | not yet |
| `photo_check.py` | tells photos from drawings | probably `details` | `panel_photos.py` | not yet |
| `photo-check-labels.tsv` | pictures that somebody has sorted by eye, to test the photo check | probably `details` | no script. [Issue 8](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/8) needs it | no |
| `photo-checks.tsv` | what the photo check found for each picture | probably `details` | no script. People look here why a photo is missing | not yet |
| `find_boms.py` | lists places where a BOM could be hidden | probably `details` | `cards.py`, `panel_photos.py` | not yet |
| `readme_links.py`, `readme-links.tsv` | collect links to shops, videos and communities from READMEs | probably `details` | script: `find_boms.py`. Table: only the script itself | not yet |
| `readme-links-add.tsv`, `readme-links-drop.tsv`, `readme-links-fix.tsv`, `tindie-products.tsv` | corrections of these links, made by hand | probably `details`. No page mentions these tables yet | `readme_links.py` | not yet |
| `readme_links_preview.py` | makes a test page of these links | nothing planned | nobody | ask d |
| `design_licence_scan.py`, `design-licences.tsv` | find licences that are written into design files | `details` (d, 2026-12-26) | script: by hand. Table: `backup_files.py`, and evidence in `modules.tsv` | not yet |
| `peek.py` | shows quickly what a module does | nothing planned | nobody | ask d |
| **Main table and checks** | | | | |
| `public_text.py`, `public_text_test.py` | say which text belongs in which column, and refuse internal wording in texts for visitors. They aren't old, but new since 2026-12-28 | `details` for the rules, `checking` for the check | `generate.py`, `commit_chunk.py`, `site/build.py` | not yet |
| `to-look-at.tsv` | lists everything that d or an agent should look at. New since 2026-12-28. `generate.py` makes it, so nobody edits it | `checking` | the website, in developer mode | not yet |
| `generate.py` | makes the main table and `enrichment-audit.md`, and stops if something is wrong | `table`, and probably `checking` for the checks | `rerun_rows.py`, and by hand | not yet |
| `rerun_rows.py` | works out all THT/SMD answers again and compares them | `components`, and probably `checking` for the comparison. The full check is `full_check.py` now | nobody | not yet |
| `test-rows.tsv` | 100 modules of every kind, for quick tests | nothing planned. The [plan of the beta](components/phases.md) uses it too | `rerun_rows.py`, people | not yet |
| `handwritten-origin.csv` | the first rows of the table. Its first two lines are still the header and the legend | probably `table` for these two lines. The rest is an archive | `generate.py`, `runlist.py` | no |
| `handwritten-map.tsv` | which new row replaced which of the first rows | nothing planned | `generate.py` stops without it | not yet |
| `curated-panel-photos.tsv` | old panel and photo values of the first rows | nothing planned, and nothing needed. It is only a record | nobody | ask d |
| **Commercial modules** | | | | |
| `eurorackdiy-sheet-compare.tsv` | compares d's EurorackDIY sheet with our lists | nothing planned. No function makes the commercial list yet | no script. [Issues 18](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/18) and [27](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/27) need it | no |
| `nlc-schematics.tsv` | where the schematics of Nonlinear Circuits are | nothing planned | no script. [Issue 27](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/27) needs it | no |
| `beers-schematics.tsv`, `vendor-schematic-checks.tsv` | which other shops publish schematics | nothing planned | no script. The second one is a source of the commercial list | no |
| **Old trials and evidence** | | | | |
| `passb-trial-sch.tsv` | results of a trial with KiCad schematics | nothing planned | evidence for p328 and p357 in `modules.tsv` | no |
| `sch_trial.sh`, `kicad_sch_parts.py` | the scripts of this trial | `components`, which reads KiCad schematics | nobody, except each other | ask d |
| `passb-trial.tsv` | results of a trial with ten modules without an answer | nothing planned, and nothing needed | nobody | ask d |
| `gerber_paste.py` | first attempt to read gerbers. `gerber_nosmd.py` came after it | `components` | nobody | ask d |
| `blanks.py`, `blanks.tsv` | list the folders without a THT/SMD answer in September | `components`, which gives a reason for each blank | nobody | ask d |
| `classify.sh` | sorted the repos by their file types at the very beginning | probably `modules` | nobody | ask d |
| `pilot-sample.tsv` | the repos that were drawn for the first test in September | nothing planned, and nothing needed | nobody | ask d |
| `zip-contents/` | lists what is in the archives of two makers | nothing planned | no script. Evidence for modules in `modules.tsv` | no |
| **Only on the branch `website`** | | | | |
| `license_map_draft.py`, `license-map.tsv` | propose groups for licences, and the table with them | `details` (d, 2026-12-26) | script: by hand. Table: website | not yet |
| `type_categories_draft.py`, `type-categories.tsv` | propose groups for types of modules, and the table with them | nothing planned | script: by hand. Table: website | not yet |

## Short list for d

Nothing uses these files any more. On 2026-12-25, we searched the scripts on all branches, the workflows on GitHub, the component program and the website. Git keeps every deleted file, so each of them could be brought back.

| Files | What speaks for deleting them | What to know first |
|---|---|---|
| `blanks.py`, `blanks.tsv` | the list is from September. All but 2 of its 563 folders have an entry in `modules.tsv`, `skips.tsv` or `needs-ruling.tsv` by now | [issue 2](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/2) already asks whether the list is needed |
| `classify.sh` | the decisions about the repos are in `triage.tsv` | `STATE.md` still names the command |
| `gerber_paste.py` | `gerber_nosmd.py` does this work | |
| `sch_trial.sh`, `kicad_sch_parts.py` | `sch_trial.sh` can't run on the Mac. It also downloads files without checking whether they are addressed to AI agents | issue 2 wants to look at the results once more first. The results themselves, `passb-trial-sch.tsv`, have to stay |
| `readme_links_preview.py` | it only made a test page in September | |
| `peek.py` | it was a helper for the big run in September, and no page tells anybody to use it | it still works, so somebody could start it by hand |
| `part_mounts.py`, `part-mounts.tsv` | nothing reads the table, and the component program makes a better one | issues [3](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/3) and [30](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/30) mention them. It would be safer to wait until the beta is finished |
| `passb-trial.tsv`, `pilot-sample.tsv`, `curated-panel-photos.tsv` | they are only records of finished work | `STATE.md` names all three. On some old branches, an older `generate.py` still reads the last one |
| `more-places.tsv`, `same-hardware.tsv` | `module-files.tsv` has taken over their content and their notes, and no script reads them | they exist only on branches that aren't merged yet |
| `drafts/`, except `current.json` | the decisions are already in the main table | |

## What the new specs don't cover yet

These are gaps that this table has shown. They are recorded here until a page of the new programs has them.

- **Decisions made by hand about single photos, panels and links.** They are in nine small tables, from `panel-includes.tsv` to `tindie-products.tsv`. If `details` doesn't take them over, the same mistakes come back.
- **Preparing the row of a new module.** `cards.py` and `commit_chunk.py` do this today. `modules` reports a new module, and `details` collects its details, but no page says how the row comes about.
- **Modules from web pages.** Nobody has decided which program saves these pages and notices changes.
- **The tables behind the commercial list.** The [overview](README.md#what-has-no-place-in-this-overview-yet) already says that no function makes this list.
- **The groups for the types of modules** on the website. The website is meant to work nothing out itself, but no other function makes these groups.
- **The heatsink C286227.** Only `known_parts.tsv` knows what this number stands for, and only the old scripts read it.

## Connections that are easy to miss

A search for `import` doesn't find all of these:

- `generate.py` imports `backup_files.py` and `web_fetch.py`. Without either of them, it ends with an error.
- `panel_photos.py` imports `find_boms.py`, and that one imports `readme_links.py`. So photos and panels depend on the script for links.
- `part_observations.py` runs a piece of `ibom_parts.py`, and `rerun_rows.py` reads the number of the version from the text of `generate.py`.
- `kicad_parts.py` takes a function from `derive_bom.py`. So the THT/SMD answer depends on the script for BOMs.
- The website runs none of the old scripts. But it reads some of their tables, such as `bom-links.tsv`.
- The backup finds out from `part-observations.tsv`, `cpl-shipped.tsv` and other tables which files it has to keep. If one of them goes, the backup misses files, and nobody notices.
