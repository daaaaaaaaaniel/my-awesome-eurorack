# Plan: a place for each kind of text, and a developer mode

**Status:** step 1, the plan. Nothing is built yet. A reviewer agreed to the first version. Then d read the ten examples and asked for two changes, which are in this version: a column for each kind of text, and one website with a developer mode. Next, d looks at [the new examples](evidence-and-notes-examples.md). Only then does the work begin.
**Checked against:** table `d6ad83af1` (branch `claude/check-small-fixes`), website `8effab6ef` (branch `claude/check-small-fixes-website`), and answers by hand `55ab056ef` (branch `claude/answers-by-hand`, not reviewed yet), on 2026-12-28.
This page and the examples are deleted when the work is done. What stays true is then in `CLAUDE.md` and at the top of the scripts.

## In short

- **Each kind of text gets its own place:** relatives of a module in `notes`, warnings for builders in `build_notes`, evidence in the columns ending in `_basis`, and our own remarks in `for_developers`.
- **The column `followup` is deleted.** Each of its texts moves into one of these places, or the report says why it was deleted.
- **The main table gets one new column, `build notes`.** d sees it in the examples first.
- **The website stays one website.** In its developer mode, it also shows `for_developers` and what our programs couldn't settle.
- **A check** refuses a text for visitors that contains internal wording. It runs whenever the table is built.

## What d said

All from 2026-12-28:

- 'ok so actually there seem to be 3 different kinds of things mixed together: info about the genealogy of a module + tips for builders + notes for developers'
- 'but it should be 3 columns, not 2, right? Or 4?'
- On the new column being empty for most modules: 'I don't think it matters if most are empty because that would be expected. These are notes for extenuating circumstances. Most modules shouldn't have them.'
- 'I think both should go on the website', with 'a developer version that includes information for me to look at, like a debug interface to help me spot issues'
- 'or maybe there's just one live version of the website, and if i add something special to the URL or if I flip a toggle box i can enter developer view mode?', 'perhaps by adding `#dev-mode` or `?developer` at the end of the URL'

## The columns

d's three kinds and the evidence make four places.

| Kind | Column in `data/modules.tsv` | Who reads it | What it says | Example |
|---|---|---|---|---|
| relatives | `notes` | visitors, also in the main table | what a module is based on, its other versions, the system it is part of, its expanders, and its firmware if that is in another repo | p324: 'See alt. version: EuroPi (surface-mount)' |
| warnings | `build_notes` (new) | visitors, also in the main table as `build notes` | known faults, traps, parts that somebody has to get elsewhere | p566: 'The footprint of the 2N3904 is wrong. …' |
| evidence | `type_basis`, `creator_basis`, `license_basis`, `prototype_basis`, `panel_basis`, `photos_basis`, `build_basis`, and new: `schematic_basis`, `layout_basis` | visitors | what a value rests on, or why the cell is blank | p185: 'The photo photos/prototype-board.jpg shows the module built on perfboard.' |
| our remarks | `for_developers` (new) | d and agents | d's decisions with d's words, what nobody has checked, how our programs handled the module | p1262: 'module: taken in although it has no eurorack panel. d, 2026-12-20: 'yes'' |

**Seven evidence columns exist, not eight.** The eighth, `comp_basis`, belongs to the old scripts. It no longer counts, and the website doesn't read it. The evidence for THT/SMD answers comes from the component program.

**The place of `build notes` in the main table:** after `build guide`, before the two columns of the component program. The header is made from `data/handwritten-origin.csv`, which nobody may edit, and `generate.py` already adds the program's columns behind it. So the new column fits there without any change to the old header.

**`data/components-by-hand.tsv` gets a column `for_developers` too.** Its `reason` then only says what the maker's documents show. d's words, and why our program is wrong, move into `for_developers`. Four reasons on the branch `claude/answers-by-hand` talk about our program today: p207, p774, p1112 and p1202.

**How `for_developers` is written.** Each entry begins with the name of the column that it is about, or with `module`. If something still has to be looked at, `open` stands before it: 'open module: nobody has checked whether it is in eurorack format'. Several entries are separated by ` | `. `generate.py` refuses any other beginning. The word `open` lets the website collect these entries.

**Questions that only d can answer** are recorded in `data/needs-ruling.tsv`, as `CLAUDE.md` says. Three questions from `followup` are missing there today, and step 2 adds them: p12 (is it a module or a platform for developers?), p142 (does a replacement for a voice chip of the Juno-106 belong in the table?) and p610 (is it in eurorack format?).

## Where does a sentence belong?

Go through the questions in this order, for each sentence and not for each text.

1. **Is it about us?** That means: what d decided, what somebody still has to look at, how our programs work, or what we changed. → `for_developers`. A question that only d can answer → `data/needs-ruling.tsv`.
2. **Could somebody build or buy the wrong thing without it?** → `build_notes`, also if it is evidence at the same time.
3. **Does it say what a value rests on, or why a cell is blank?** → the `_basis` column of this value. For an answer by hand: `reason`.
4. **Does it name a relative of the module?** → `notes`.
5. **Does another column already say it, or is it no longer true?** → it is deleted, and the report names it. This question also comes up for evidence: if `panel_basis` names the panel file, `notes` doesn't repeat it.

Rules for the wording:

- **A warning names its consequence.** 'The picture shows version 1.4' looks unimportant. 'Don't build version 1.5 from the picture' doesn't.
- **Evidence says what a document shows.** It doesn't argue against another answer, doesn't reply to a question from the chat, and doesn't tell how we found it.
- **If a fact matters to visitors and to us,** it stands in both places, each time in words for that reader.

Cases that are hard to sort:

| Case | What happens |
|---|---|
| **d read it in a document** (p1267) | The document is the evidence, so visitors read what it shows. d's sentence moves into `for_developers` |
| **Only d knows it,** and no document says so (p126) | Visitors read: 'The repo doesn't name the maker. The editor of this table knows that …' Otherwise they would look for it in the repo in vain. The date and d's words move into `for_developers` |
| **It comes from the first version of the table,** which was written by hand (p1134) | Visitors read: 'From the first version of this table. The repo doesn't name the maker.' The number of the old row moves into `for_developers` |
| **How many boards a module has, and which version counts** (p849, p1111) | It is evidence for the layout → `layout_basis`. If an older version has known faults (p1055), a warning stands in `build_notes` too |
| **A module without a panel** (p1262) | It says why `Panel` is blank → `panel_basis` |
| **Nobody has checked something** (p610: is it in eurorack format?) | → `for_developers`, with `open`. If it matters to somebody who wants to build the module, `build_notes` says what is known, and what the maker doesn't say |

## What visitors see

- **Two boxes at the top of a module's page:** 'Build notes' first, because it has the warnings, then 'Notes'. An empty box isn't shown. The search of the list page looks in both.
- **'Evidence' gets two new lines,** Schematic and Layout.
- **'Open follow-up' is removed from the page.** Its texts are then in the places above.
- **`for_readers()` is deleted from `site/build.py`.** It cuts d's words out of texts, and there are none left. Its callers show the text as it is.
- **An answer by hand shows only its reason and its own documents,** from the columns `reason` and `documents` of `components-by-hand.tsv`. The program's own answer, documents and numbers move into developer mode, because they belong to another answer. For the Vorg, the page names `Vorg/vorg.html` today, although the answer rests on the build guide.
- **If the program has taken over an answer** (36 of 69 on the branch `claude/answers-by-hand`), the page shows the program's own evidence. Our reason from the time before is only a test then, so it stands in developer mode.
- **The page 'About'** explains the new lines and the new box.

## Developer mode

### How to turn it on

- **`?developer` at the end of any address turns it on,** for example `…/my-awesome-eurorack/?developer`. That is one of d's own suggestions, and it needs no value to remember.
- **The browser remembers it** (in `localStorage`), so it stays on from page to page.
- **A bar at the top of each page says that it is on.** It has the switch to turn it off, and a link to the list of everything to look at. Visitors don't see a switch.
- **The word is then removed from the address.** So d can copy a link for somebody else, and that person sees the normal page.

**It fits the filters of the list page.** I read `site/build.py`: `writeURL()` builds the address anew after each change, and only from the filters that it knows. So the new address no longer contains `?developer`, and it keeps the filters. The new script only has to read the address before `site.js` does. On the other pages, it removes the word itself. Links on the page, for example to a maker, also build new addresses. They work too, because the browser remembers the mode.

**If the browser doesn't allow it to remember** (some private windows), the mode is on for that one page only.

### What it shows on a module's page

A box 'For developers' at the top, and only if there is something to show:

- the entries of `for_developers`, from both tables
- for an answer by hand: who gave it and when, and what our program says, with its documents and numbers
- the question in `needs-ruling.tsv`, if there is one for this module
- documents that the program can't read, that we have no copy of, or that nobody has assigned yet

### The list of everything to look at

One page, `developer.html`, lists all modules with something to look at, sorted by kind:

| Kind | Where it comes from | Modules today |
|---|---|---|
| waits for d's decision | `data/needs-ruling.tsv` | 135 questions. 7 are about modules in the table, the others about possible new ones |
| nobody has checked it | entries with `open` in `for_developers` | known after step 2 |
| the program says something else than the answer by hand | `answers.tsv` | 2 (p774, p1202) |
| a value and the maker's files don't fit together | the script that fills in the evidence (see below) | known after step 2 |
| the program can't read a document | `answers.tsv` | 109. 23 of them have no THT/SMD answer |
| we have no copy of a document | `answers.tsv` | 169. 9 of them have no THT/SMD answer |
| a new board or schematic that nobody has assigned | `answers.tsv` | 22 |

Modules without a THT/SMD answer come first in the two long kinds, because there the document could settle something.

**`generate.py` makes this list, not the website.** By the rule for all functions, the website works nothing out itself. So `generate.py` writes a new table, `data/to-look-at.tsv`, with the module, the kind and the text. It already collects most of this today, for the column 'Follow-up' of `enrichment-audit.md`. The website only shows the table.

### How visitors are kept out of it

- **All of it lies in one file, `developer.json`.** The pages load it only in developer mode. I propose one file and not one for each module, because it is small: about 160 KB, or 33 KB as it is sent, measured with today's texts for 526 modules.
- **No page for visitors links to it.** `developer.html` also asks search engines not to list it. They could only find it if somebody else publishes a link.
- **It isn't secret.** The repo is public, and `data/modules.tsv` contains the same texts. Nothing private may be written there.
- **A small script on every page is the only thing that visitors load.** It looks whether the mode is on.

## How does a session see that a text was already corrected?

**The text itself shows why the fact matters.** On 2026-12-27, a session cut the regulator out of the note about the AMYboard (p912). The sentence didn't say what the fact was good for, so it was easy to take for a detail. The new text says: 'Don't build version 1.5 from the picture amyboard-1.4-sch.png. It shows version 1.4, which has another regulator for the negative rail.' That is much harder to cut by mistake, and it also works if a script changes only this one column.

- **Nothing has to be cut any more to make room.** What only we need has its own column.
- **If the text can't show the reason,** a sentence about it stands in `for_developers` in the same line. This is for rare cases.
- **There is no list of corrections and no extra check.** The history is in git.

## The check

A new script, `data/public_text.py`, has the rules in one place. It is used by `generate.py` (also with `--table-only`), `by_hand.py`, `commit_chunk.py` and, for `license-map.tsv`, by `site/build.py`. It looks at every column for visitors, and not at `for_developers`. If a text is refused, nothing is written, and the message names the module, the column, the words, and where the sentence belongs.

| What it refuses | Example |
|---|---|
| d as a person, 'Claude', and 'user' if it means d | 'd ruled IN', 'user: …', 'per user' |
| 'we', 'our', 'us' | 'so we keep no copy' |
| names of our own scripts and tables. It takes them from the folder `data/`, so the list stays complete by itself | 'data/photo-includes.tsv', 'STATE.md' |
| a full date since 1 September 2026, the month in which this project began | '2026-12-27' |
| words from our work, together with the words around them | 'the other rows of this repo', 'handwritten row 11', 'the detector', 'ruling', 'not counted', 'pooled' |
| our program as somebody who acts | 'The program says', 'The program leaves out', 'A script counted'. 'The program DesignSpark PCB' is allowed |
| our module numbers | 'p597' |

**Ordinary words of builders are allowed:** 'user manual', 'two rows of pins', 'envelope detector'.

**The check doesn't look at text between quotation marks,** because makers may write all of this. A maker's README says 'designed for a single row', for example. An opening mark only counts at the start of a word, and a closing mark only at its end. Otherwise, the apostrophes in 'the maker's drawing was chosen; d ruled it in, and it's fine' would hide the middle.

**Tried out with a draft:**

- **It refuses these texts today:** 191 modules in `creator_basis`, 70 in `license_basis`, 52 in `photos_basis`, 29 in `notes`, 23 in `panel_basis`, 22 in `type_basis`, one in `prototype_basis`, and 15 reasons in `components-by-hand.tsv`. Five notes in `license-map.tsv` have internal wording too.
- **No false alarms so far.** I looked at the refused texts in `type_basis`, `creator_basis`, `notes` and `reason`. All of them have internal wording.
- **It would have stopped three of the four notes of 27 December:** p355, p566 and p912. It doesn't stop p625 ('layout stripboard, not perfboard: …'). That text argues with somebody, but it has no internal word. No list of words can find this. The rule 'Evidence says what a document shows' has to prevent it.

**A second, small check:** if `layout` has a value or `schematic?` says `x`, the evidence may not be empty. It runs after the component program, because the evidence comes from there. `generate.py` already has the same rule for panels and prototypes.

## How the existing texts are sorted

`followup` has a text for 292 modules, and there are 155 different ones. The brief says 286, because the file was counted without its rules for quotation marks. `notes` has a text for 337 modules, and there are 247 different ones. I sorted all of them once, as a trial. The list is `followup-and-notes-sorted-draft.tsv` in the shared notes folder of these sessions. It says where each text belongs, but doesn't have the new wording yet. One text can be split over several places.

| Place after | Modules, from `followup` | Modules, from `notes` | Together |
|---|---|---|---|
| `notes` | 3 | 254 | 255 |
| `build_notes` | 25 | 9 | 32 |
| `layout_basis` | 196 | 54 | 250 |
| `schematic_basis` | 51 | 0 | 51 |
| another evidence column | 10 | 7 | 17 |
| `for_developers` | 73 | 41 | 114 |
| deleted, at least in part | 103 | 19 | 122 |

- **`build_notes` has a text for 32 modules.** That is less than 3 percent, as d expects.
- **`notes` stays as it is for 238 modules.** 99 change, and 83 of these are empty afterwards, because they only named boards, files or our decisions.
- **What is deleted** already stands in another column or is out of date. 40 modules say 'License blank', but 25 of them have a licence today, so the website shows something wrong there. 25 texts of `followup` are deleted completely (50 modules). The report of step 2 names each one with the reason.

**What a script can do:**

- **All of `panel_basis`, `photos_basis` and most of `license_basis`.** The internal additions always look the same. `panel_photos.py` is changed too, or it would write them again.
- **Most of `creator_basis`,** because a few sentences are used for many modules. One sentence covers 49 modules, for example.
- **The evidence for layout and schematic.** It comes from `module-documents.tsv`, a result of the component program. This table already says which boards, gerbers and schematics belong to a module, which ones count, and why others don't, for example 'old version' or 'backup'. A second search by file names could contradict it on the same page.

| Value | Modules | What the script does |
|---|---|---|
| `layout` has a value | 915 | The table lists a board or gerbers for 878 of them. Most of the other 37 are drawings and photos of builds without a circuit board. For those, `layouts.py` finds candidates by their names, and somebody looks at them |
| `schematic?` says `x` | 487 | The table lists a schematic for 467 of them. 12 of the other 20 are modules by Erica Synths (p14 to p25), whose files are in archives. Their notes of today say so |
| `layout` is blank | 249 | It only writes that there is no board file if that is certain: the component program lists no board, no gerbers, no archive and no document of an unknown kind, and the folder has no type of file that the script doesn't know. In a trial, this was the case for 161 modules |

**If the value and the files don't fit together,** the script writes no evidence, but a line in `data/to-look-at.tsv`. So d and the agents see it in developer mode. For example, 49 modules have 'gerbers' in `layout`, but the component program lists none for them. p324 shows why blank cells need care: its board files end in `.pcb`, and the component program doesn't list them at all.

**What has to be written by hand:** 130 texts of `followup`, 80 of `notes`, 15 reasons, and what remains of `creator_basis` and `type_basis`. That is about 300 texts.

**New modules:** the component program runs after the module is in the table. So the same script fills in the evidence after that run, and `generate.py` asks for it. `cards.py` creates the new columns, and `commit_chunk.py` accepts texts for them.

## Still open: do evidence and our remarks belong in the main table?

d, 2026-12-28: 'I am not sure. I thought that the point of the big table is to consolidate everything.' Until d answers, both stay in `data/modules.tsv`. If they moved into the main table, only `generate.py` and the list of columns in `CLAUDE.md` would change. The sorting, the check and the website would stay the same, because they work with `data/modules.tsv`. The main table would get nine evidence columns and `for_developers`, so 26 columns and not 16. **The evidence has a practical problem:** GitHub only shows a table [up to a size of 512 KB](https://docs.github.com/en/github/managing-files-in-a-repository/working-with-non-code-files/rendering-csv-and-tsv-data). The main table has 442 KB today, and the seven evidence columns that exist have another 413 KB. So GitHub would no longer show it as a table. `for_developers` alone would still fit. The notes on the main table (d, 2026-12-24) also help here: it has 'everything that somebody needs to know about the module and that fits into one cell' (`spec/table/spec.md`), and longer lists stay in files of their own. My recommendation: leave both out, and let the website bring everything together.

## What `CLAUDE.md` will say

Nothing changes there until d has seen it. These places change in the same commit as the columns, because otherwise `CLAUDE.md` would tell sessions to write what the check refuses. The line numbers are those of `d6ad83af1`.

**New, in 'Generated, not hand-maintained',** which only sessions read that change the table or its sources:

> **Which text belongs where.** In `data/modules.tsv`, `notes` names the relatives of a module: what it is based on, other versions, its system, expanders. `build_notes` has warnings for builders, and is empty for most modules. A warning names its consequence. The columns ending in `_basis` say what a value rests on, or why it is blank. `for_developers` is for d and agents: d's decisions and words, what nobody has checked (`open …`), and how our programs handled the module. Every column except `for_developers` is for visitors. The website shows `for_developers` only in developer mode, but the file is public. `data/components-by-hand.tsv` works in the same way: `reason` is for visitors, `for_developers` for us. A question that only d can answer is recorded in `data/needs-ruling.tsv`.

**Changed:**

| Line | Today | New |
|---|---|---|
| 67 | the list of columns | with `build notes` after `build guide`, if d agrees |
| 104 | 'prints it in the audit's Follow-up column' | 'prints it in the audit's column 'For developers'' |
| 157 | 'record it with a `creator_basis` starting `user:`' | 'say in `creator_basis` that the editor of this table knows it, and put d's words into `for_developers`' |
| 189 | 'the complication is noted in the row's follow-up with every schematic file named. `generate.py` adds that note automatically (…); split rows sharing a folder get it by hand.' | '`schematic_basis` names every schematic file. `generate.py` lists modules with several schematic files in the audit, so that somebody can check them.' |
| 203 | '`notes` carries cross-references only' | The rule stays. The sentence about a required proprietary part changes: such a part is named in `build_notes` |
| 256 | 'An answer that d gives goes there too, with d's words.' The branch `claude/answers-by-hand` changes this sentence as well | '… `reason` says what the maker's documents show. d's words, and why the program is wrong, belong in `for_developers`.' |

`spec/components/switch.md`, 'Answers that were worked out by hand', gets the same change for `reason`, and a line for the new column. The branch `claude/answers-by-hand` says there that `reason` tells why the program is wrong. That sentence then names `for_developers`.

## What 'optional' means

`spec/components/spec-beta.md`, 'What if the SMD components are optional?', gets this paragraph:

> **When is SMD soldering optional?** If there is a way to build the module without it. This is also the case if THT parts have to take the place of the SMD parts. d, 2026-12-27, about the Vorg (p774): 'It is optional, because you have the option to leave it out. If you leave it out, you must use THT transistors instead. That makes the SMD soldering optional.'

The program's rule and its results don't change.

## Does it fit the later programs?

- **`details`** will save each value together with its evidence. The `_basis` columns are exactly that, and now every value has one. The evidence for boards and schematics comes from `components`, as `spec/details/spec.md` says. The program can overwrite its own columns at any time, because no notes by people are in them. They stand in `for_developers`, which no program writes.
- **`table`** will bring together what others have saved. It takes `notes` and `build_notes`.
- **`website`** works nothing out itself. That is why `generate.py` makes the list of everything to look at.
- **If something isn't clear,** the `_basis` column says what was found and why it doesn't settle the value.

## Where this meets other sessions

1. **Answers by hand** (`claude/answers-by-hand`) changes `by_hand.py`, its test, `switch.md` and `answers.tsv`. This work should start after that branch is merged, because it moves sentences from the same `reason` texts into `for_developers`.
2. **Assembly grades** (`claude/all-documents-rule-bf3ad4` and `claude/placement-files-website`) change `smt()` in `site/build.py`. I change only the one line there that calls `for_readers()`. In `spec-beta.md`, I add one paragraph in another section.
3. **`data/components/current/answers.tsv`** contains the reasons by hand. Whoever is merged second runs `generate.py` again.
4. **The number of circuit boards** may become a new column of the main table too. Both columns are added by `generate.py`, in the same place in the code.

## What it costs

- **Once:** I expect about two hours. Most of that is waiting for runs, and the full check alone takes about 30 minutes. The work changes `generate.py`, `by_hand.py`, `cards.py`, `commit_chunk.py`, `panel_photos.py`, `site/build.py`, their tests, `spec/components/switch.md` and `CLAUDE.md`.
- **For good:** three more columns in `modules.tsv` (four new ones, one deleted), one more in `components-by-hand.tsv`, one more in the main table, one small script for the check, one generated table, and the developer mode. For a new module, a script fills in the evidence for schematic and layout. `build_notes` and `for_developers` stay empty for most modules.
- **Table and website have to be merged together.** Today's website stops with an error if `followup` is missing.
- **It can be done in two parts.** First the columns, the check and the pages for visitors, then the developer mode. Between the two, our remarks would be in the tables, but not on the website.
- **No download is needed.** The lists of files are in the repo.

**`enrichment-audit.md` stays for now.** It gets the new columns, with 'For developers' in place of 'Follow-up'. Once the developer mode works, it shows almost the same as this file, and d can decide whether we still need it.

**How I will check it:**

- A script compares every value before and after. Only `notes` and the new column may differ.
- Every old text is either in a new place or in the list of deleted texts.
- A test tries the check with the four notes of 27 December, with quotes by makers, with apostrophes, and with ordinary words of builders.
- A test makes sure that no page for visitors contains a text from `for_developers`.
- In a browser: turn developer mode on and off, with and without filters in the address, and on a module's page.
- I build the website and look at the pages of the ten modules, in both modes.
- The full check runs once, at the end.

## Values that may be wrong

I found these on the way. This job doesn't change them. In step 2, each gets an entry with `open` in `for_developers`, so d sees them in developer mode.

- **Four modules may lack a prototype mark:** p455 (README: awaiting PCBs, not fully tested), p457 and p458 (README: In Design), and p772 (README: coming soon). `prototype` is empty for all four.
- **p324 has two board files, but `layout` is blank.** The README names the program, DesignSpark PCB.
- **p566 is 12HP wide according to its build guide, but `Panel` is blank.** Our rules only take the width from panel files, the README or the name of the module.
