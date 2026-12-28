# Plan for CLAUDE.md

d's aims, 2026-12-27: `CLAUDE.md` keeps only what all agents have to read, and points to other files for the rest. **What belongs in it, with d's words and reasons, is in `claude-md-rules.md`.** First a small repair of the worst faults, 'rather than getting stuck chasing perfection'. A complete revision comes later. This plan replaces step 2 of issue 15, 'Move it without changing what it says': much of the old text isn't true any more.

## Step 1: the small repair

It takes out what is no longer true, corrects instructions that would do harm, and says at the top that the project is in a transition.

- **Out:** the old scripts for components, the old way to generate BOMs, the parts table, the September cloud computer, the mailbox, and 'push' after each chunk.
- **Corrected:** the list of columns, the full check, what `STATE.md` is still good for, and instructions that would do harm when somebody follows them.
- **New:** the section about the transition, and who checks what, so that nothing is checked twice.

## Step 2: the complete revision

The drafts in this table are only on d's Mac, in the main project folder.

| Part | What it's about | Starting point |
|---|---|---|
| 1. `CLAUDE.md` | what every session needs, and a table that says which page to read for which job | `CLAUDE-new-draft.md` |
| 2. How d works with agents | coordinator, other sessions, reviewer, approvals, how to write to d. The rules of 22 and 23 December stay, brought up to date | the old section 'Working habits', `coordinating-draft.md` |
| 3. Pages for single jobs | The rules about which modules we take can go to `spec/modules/`, and those about the columns to `spec/details/`, each onto a page that says 'in force today'. This isn't urgent: d, 2026-12-27: 'it doesn't need to be out of CLAUDE.md, so long as its nested under a section that the agent is told to read only under specific circumstances.' It was tried for the modules and taken back, because nobody had tested whether a session opens the page (commit 58dc95a56). A third page is about coordinating and publishing | `CLAUDE-draft.md`, `coordinating-draft.md` |
| 4. Codex | when a job goes to Codex, how it starts, what it may do, and how its results are checked | nothing yet |
| 5. Everything that points to the old file | scripts, specs, `STATE.md`, issues 2, 10, 12 and 13 | the list in issue 15 |

Each part can be finished by itself. Part 3 comes before part 1, because the short file can only point to pages that exist.

**How we know that it's good:** a new session gets two or three real jobs and has to find the rules it needs. Then d looks at the whole page.

## Waiting for d: the new columns of `data/modules.tsv`

Since 2026-12-28, `followup` and the four old columns about components are deleted, and `build_notes`, `schematic_basis`, `layout_basis` and `for_developers` are new. d agreed to the columns, but hasn't seen the wording for `CLAUDE.md`. Until these sentences are changed there, `CLAUDE.md` is wrong in these places, and the top of `data/public_text.py` counts. The line numbers are those of commit `d6ad83af1`.

1. **'The deliverable', line 67, the list of columns**
   - Old: `prototype, Panel, photo, build guide, assembly grade, generated BOM`
   - New: `prototype, Panel, photo, build guide, build notes, assembly grade, generated BOM`
2. **`prototype`, line 103**
   - Old: '`generate.py` refuses a mark without one and prints it in the audit's Follow-up column.'
   - New: '`generate.py` refuses a mark without one.'
3. **Where the maker's name comes from, line 157**
   - Old: '**the user's own knowledge is a valid source** — record it with a `creator_basis` starting `user:`.'
   - New: '**d's own knowledge is a valid source.** `creator_basis` then says that the editor of this table knows it, and `for_developers` has d's words and the date.'
4. **Schematic split over several files, line 189**
   - Old: '- and the complication is noted in the row's follow-up with every schematic file named. `generate.py` adds that note automatically ("schematic split over N files") for rows that have their folder to themselves; split rows sharing a folder get it by hand.'
   - New: '- and `schematic_basis` names the schematic files. `data/file_evidence.py` writes them.'
5. **`notes`, lines 203 and 207**
   - Old: '**`notes` carries cross-references only**' and '**A required proprietary part is noted too** (user, 2026-09-26): Erica Delay's notes link the closed DSP MCU board it cannot be built without, and `License` names it `proprietary`.'
   - New: the first sentence stays. The second becomes: '**A required proprietary part is named in `build_notes`** (d, 2026-09-26 and 2026-12-28): Erica Delay can't be built without the closed DSP MCU board, and `License` names it `proprietary`.'
6. **Components, line 249**
   - Old: 'Never type them into `data/modules.tsv`: its columns `components`, `comp_basis`, `comp_conf` and `detector_version` no longer count.'
   - New: '`data/modules.tsv` has no columns for them.'
7. **Components, line 256.** The branch `claude/answers-by-hand` changes this line too. This is for the time when `components-by-hand.tsv` has the column `for_developers`.
   - Old: 'An answer that d gives goes there too, with d's words.' On the other branch: '**If d says what the answer is,** enter it in `data/components-by-hand.tsv`, with d's words.'
   - New: '**If d says what the answer is,** enter it in `data/components-by-hand.tsv`. `reason` says what the maker's documents show, and `for_developers` has d's words.'
8. **'Generated, not hand-maintained', a new paragraph after 'They therefore cannot drift apart.'**
   - New: '**Which text belongs where** stands at the top of `data/public_text.py`. In short: `notes` names the relatives of a module, `build_notes` has warnings for builders and is empty for most modules, the columns ending in `_basis` say what a value rests on or why it is blank, and `for_developers` is for d and agents. Everything except `for_developers` is for visitors, and `generate.py` refuses our internal wording there. `data/to-look-at.tsv` lists what d or an agent should look at, and the website shows it with `?developer` at the end of the address.'

## Known faults and contradictions

Every session adds what it finds: both places that contradict each other, and what it did. An entry goes when it is settled.

- The file is still five times too long. The rules for columns, new modules and web pages belong on pages of their own.
- Reasons, dates and old cases still stand between the rules.
- `STATE.md` is even longer than this file was. d, 2026-10-24: it should be reorganised 'so that not so many distinct things end up all mixed up in a single file that never gets read'. The small repair only says what may still be added. Its old decisions have to move to where they apply, and the log can stay in git.
- The specs for `modules` and `details` say that their rules stand in `CLAUDE.md`, and `CLAUDE.md` says that these specs are only notes. Both are right for now: the rules here count until the new programs exist.
- Many open issues describe the old scripts for components, for example issues 4 and 9. Somebody has to check what still holds.
- Some rules stand only in Claude's memory on this Mac. Codex doesn't see them.
- Claude on GitHub isn't used. Both of its workflows are switched off in the settings of the repo, the second one since 2026-12-27 (d), but their files are still in `.github/workflows/`. To do, with d's yes: delete the two files and close issue 13.
- Found in the final test (2026-12-27): `cards.py` should stop, or write 'not read yet', if `extract.sh` hasn't run. `docker/run.sh` still names `rerun_rows.py` in its example. The list of hand corrections in `STATE.md` sends people to issue 4, and nobody has said whether a type that d dictates belongs in it. It isn't settled whether a list of file names counts as a download that needs d's yes. Until then, ask.
- Found in the last test (2026-12-27): the browser tests of the full check load makers' files from GitHub, and nobody has said whether that needs d's yes. `cards.py` and `extract.sh` write into files that git tracks, so their changes are easy to commit by accident. Nothing shows a session that another one already has the same job.
- `full_check.py` could refuse to run twice for the same commit. Then no rule is needed for that.

Found while p355 IRONMix moved from version 1 to version 3.0 (2026-12-27, branch `claude/ironmix-current-version-d78211`):

- **No rule says how a module that we already have moves to a newer version.** `CLAUDE.md` only has steps for new modules. What was done: `inventory.tsv` (commit and date), the file list in `data/trees/` (delete it, then `clone_all.sh`), `repofile.py --index REPO`, the row in `modules.tsv`, its line in `module-files.tsv`, the old folders in `skips.tsv`, then `skip_panels.py`, `runlist.py`, `panel_photos.py` for this row, `readme_links.py` and `generate.py`.
- **No rule says that a pinned commit gets old.** `recheck.py` only looks at repos that were left out, never at modules in the table. So no script noticed that the maker had called version 1 faulty.
- **No rule says which version counts if the newest one isn't built yet.** Here the maker's own word decided (`Readme.md`: 'current'), and the column `prototype` has the warning.
- `CLAUDE.md` says that the four old columns for components no longer count, but not what to do with them when a row changes. `spec/components/switch.md` says that they stay empty for a new module. They were emptied here, because they described version 1.
- `CLAUDE.md` doesn't mention `data/panel-includes.tsv`. It is needed when the panel lies outside of the module's folder.
- `CLAUDE.md` doesn't say that a new text in `License` also needs a line in `data/license-map.tsv` on the branch `website`. Without it, the website shows 'not mapped'.
- `CLAUDE.md` says that `readme_links.py` never touches the lines of other people in `bom-links.tsv`. It doesn't change them, but it moves its own lines to the end of the file, so a small change looks like a large one. The old order was put back.
- A manual with real assembly steps doesn't count as a build guide, because user manuals are left out. For p355, `Manual.md` is only linked as a BOM.
- `CLAUDE.md` doesn't say that sessions share the file store, and that this changes results. While p355 was worked on, another session added a file of p1153 and removed one of p774, so the run here also changed lines about these two modules. They were left out of the commit. The full check after the merge has to settle them.
- Hard rule 7 asks for d's yes before every download, but doesn't say how a session proves that it has it. A download that d had agreed to was blocked here, because the yes came through another session.
- A job can reach two sessions at once: both worked on the layouts for stripboard. No rule says where a session sees that somebody else has a job already.

## Open: how many sessions?

A proposal by Claude, not decided:

- **One coordinator,** for as long as the project runs. It keeps track, merges and asks d.
- **One session for each job, not for each program.** It does the rules and the code together, and ends when the job is done. In the beta, rules, code and the switch were three sessions, and all three checked the same results.
- **A reviewer only when a rule is new or changed.** It looks twice: at the rule before it is built, and at what nobody expected afterwards. It doesn't count anything again.
- **A new session starts from the pages and not from an old chat.** Each message to an old session loads its whole history again. So a job is only finished when its pages say what the next session has to know.
