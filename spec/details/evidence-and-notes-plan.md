# Plan: evidence for visitors, notes for agents

**Status:** step 1, the plan. Nothing is built yet. A reviewer has agreed to the design, and the changes that the review asked for are in this version. Next, d looks at [the ten examples](evidence-and-notes-examples.md) and answers one question. Only then does the work begin.
**Checked against:** table `d6ad83af1` (branch `claude/check-small-fixes`), website `8effab6ef` (branch `claude/check-small-fixes-website`), on 2026-12-28.
This page and the examples go when the work is done. What stays true moves to `CLAUDE.md` and to the top of the scripts.

## In short

- **The column `followup` goes.** Its texts move to the columns where they belong.
- **Three columns are new in `data/modules.tsv`:** `schematic_basis` and `layout_basis` for visitors, and `for_agents` for us.
- **`data/components-by-hand.tsv` gets a column `for_agents` too.** Its column `reason` is for visitors from then on.
- **One rule for both tables:** `for_agents` is for us, and every other text is for visitors. The website never shows `for_agents`.
- **The main table gets no new column.** But the text in its column `notes` would change for about 70 modules, and that needs d's yes.
- **A check** refuses a text for visitors that contains internal wording. It runs whenever the table is built.

`for_agents` isn't secret. The repo is public, so anybody can open the file and read it. It only isn't shown as information about the module.

## The question for d

It stands word for word in [the examples](evidence-and-notes-examples.md#the-question): may `notes` also hold warnings and tips for builders, and may our internal remarks go out of it? It changes a rule. `CLAUDE.md` says today: '`notes` carries cross-references only'. The recommendation is yes.

**If d says no,** this happens:

- **The remarks for builders go into a further column, `for_builders`,** in `data/modules.tsv` only. The website shows it in the box 'Notes', below the text of `notes`.
- **The internal wording stays in `notes` for 29 modules,** and so it stays on the website. The aim that visitors only see texts for visitors isn't reached in this one place.
- **The check leaves out `notes`,** because it would refuse these 29 texts.

## What the texts look like today

- **`followup` has a text for 292 modules.** The brief says 286, because the file was counted without its rules for quotation marks. There are 155 different texts.
- **Many texts are out of date.** 40 modules say 'License blank', but 25 of them have a licence today. So the website shows something wrong there.
- **Many repeat what the page says elsewhere,** for example 'README: NOT TESTED', which already stands beside the prototype mark.
- **Internal wording is in the evidence columns too.** The table shows how many modules the draft of the check refuses today:

| Column | Modules | Different texts | What is in them |
|---|---|---|---|
| `creator_basis` | 191 | 59 | 'user: d 2026-09-28 …', 'as the other rows of this repo', 'handwritten CSV row 14' |
| `license_basis` | 70 | 58 | '(d 2026-09-28 21:45; data/design-licences.tsv)' |
| `photos_basis` | 52 | 52 | 'added by d (data/photo-includes.tsv)' |
| `panel_basis` | 23 | 23 | '(d 2026-09-28 09:06)' |
| `type_basis` | 22 | 22 | 'handwritten row 11' |
| `prototype_basis` | 1 | 1 | p887, a quote by d |
| `notes` | 29 | 20 | 'IN per d's standing ruling', 'not counted' |
| `reason` in `components-by-hand.tsv` | 15 | 15 | 'd decided that it stays THT', 'The program leaves out the panel board' |

The website also shows the column `note` of `data/license-map.tsv`, which only exists on the branch `website`. Five of its notes have internal wording.

## The columns

| Column | For | What it says | Example |
|---|---|---|---|
| `schematic_basis` (new) | visitors | why the cell says `x` or is blank, why this file is linked and not another one, or which other files belong to the schematic. If the link explains itself, it stays empty | p912: 'The schematic of version 1.5 is only in the Eagle file amyboard-v1.5.sch.' |
| `layout_basis` (new) | visitors | which files the layout rests on, or why the cell is blank | p185: 'The photo photos/prototype-board.jpg shows the module built on perfboard.' |
| the other columns ending in `_basis` | visitors | the same as today, without internal wording | p126: see the examples |
| `notes` | visitors | what somebody has to know before they buy or build, and no other column says: known faults, parts from elsewhere, other versions, designs it is based on | p566: 'The footprint of the 2N3904 is wrong. …' |
| `for_agents` (new) | us | d's decisions with d's words, what nobody has checked yet, and how our programs handled the module | p1262: 'module: taken in although it has no eurorack panel. d, 2026-12-20: 'yes'' |
| `reason` in `components-by-hand.tsv` | visitors | what the maker's documents show | p359: 'The board has only two pots and three jacks. …' |
| `for_agents` in `components-by-hand.tsv` (new) | us | who decided it and in which words, what our program says and why it is wrong, and when the entry can go | p359: 'd decided that it stays THT (2026-12-19)' |

**How `for_agents` is written in `modules.tsv`.** Each entry begins with the name of the column that it is about, or with `module`. Several entries are separated by ` | `. `generate.py` refuses an entry without such a beginning.

**Questions for d don't go into `for_agents`.** They go into `data/needs-ruling.tsv`, and `CLAUDE.md` says that a question anywhere else doesn't count as recorded. Three questions from `followup` aren't there today, and step 2 adds them: p12 (is it a module or a platform for developers?), p142 (does a replacement for a voice chip of the Juno-106 belong in the table?) and p610 (is it in eurorack format?).

**Answers by hand.** The reason for visitors stands in `reason`, and everything for us stands in `for_agents` of the same line. If an entry is deleted later, its notes go with it.

**Why our program is wrong goes into `for_agents`,** never into `reason`. The session for answers by hand has deleted the column `rejected` on its branch `claude/answers-by-hand` (`c1cb758fb`), and adds a sentence about our program to `reason`, for example for p774. That is right for now, because `for_agents` doesn't exist yet. Step 2 moves these sentences into `for_agents`, unchanged. If this plan is merged first, the check refuses such a sentence in `reason`, so it can't get in without anybody noticing.

## Where does a sentence go?

Go through the questions in this order, for each sentence and not for each text.

1. **Is it about us?** That means: what d decided, what somebody still has to look at, how our programs work, or what we changed. Then it goes into `for_agents`. A question that only d can answer goes into `data/needs-ruling.tsv`.
2. **Could somebody build or buy the wrong thing without it?** Then it goes into `notes`, also if it is evidence at the same time. `notes` is at the top of the page, and the evidence is in a closed box near the bottom. A short form may stand in the evidence too.
3. **Does it say what a value rests on, or why a cell is blank?** Then it goes into the `_basis` column of this value. For THT/SMD answers by hand, it goes into `reason`.
4. **Is it useful for a builder in another way, and no other column says it?** Then it goes into `notes`.
5. **Does the page already say it, or is it no longer true?** Then it goes nowhere, and the report lists it.

**A warning names its consequence.** 'The picture shows version 1.4' looks unimportant. 'Don't build version 1.5 from the picture' doesn't.

**If a fact matters to both,** it stands in both places, each time in words for that reader.

**Evidence says what a document shows.** It doesn't argue against another answer, doesn't reply to a question from the chat, and doesn't tell how we found it.

Cases that are hard to sort:

| Case | What happens |
|---|---|
| **d read it in a document** (p1267) | The document is the evidence, so visitors read what it shows. d's sentence goes into `for_agents` |
| **Only d knows it,** and no document says so (p126) | Visitors read: 'The repo doesn't name the maker. The editor of this table knows that …' Otherwise they would look for it in the repo in vain. The date and d's words go into `for_agents` |
| **It comes from the first version of the table,** which was written by hand (p1134) | Visitors read: 'From the first version of this table. The repo doesn't name the maker.' The number of the old row goes into `for_agents` |
| **A folder has several versions of a board** (p1078) | Visitors read which version the entry describes, and what shows that it is the newest. The names of the files that our program leaves out go into `for_agents` |
| **Nobody has checked something** (p610, p142: is it a eurorack module?) | It is a task for us, so it goes into `for_agents`. If it matters to somebody who wants to build the module, `notes` says what is known, and what the maker doesn't say |
| **The files belong to another version** than the text of the maker (p1130) | The files show the original board, and only the README describes the change. Somebody could build the wrong board, so this goes into `notes` |

## What the website shows

- **'Open follow-up' disappears.**
- **'Evidence' gets two new lines,** Schematic and Layout. All other lines stay.
- **'Notes', at the top of the page, shows the column `notes`,** now with the remarks for builders. The search finds them too.
- **`for_readers()` goes.** Its two callers show the text as it is, because it has no words of d any more.
- **For an answer by hand, 'Evidence' shows only the reason and the documents that it rests on.** These are the columns `reason` and `documents` of `components-by-hand.tsv`. Everything from the program goes from this place: its own answer, its documents and its numbers. They belong to another answer. For the Vorg, the page names `Vorg/vorg.html` today, although the answer rests on the build guide. 62 of the 69 answers by hand have such numbers. `answers.tsv` keeps everything, and each page links it. The code is `answer_text()` in `site/build.py`.
- **The page 'About'** explains the two new lines.

`enrichment-audit.md` isn't a page for visitors. It is our list for checking, and nothing on the website links to it. It gets the new evidence and a column 'For agents' in place of 'Follow-up'. What the program adds there by itself, for example documents that it can't read, stays.

## How does a session see that a text was already corrected?

**The text itself shows why the fact matters.** On 2026-12-27, a session cut the regulator out of the note about the AMYboard (p912). The sentence didn't say what the fact was good for, so it was easy to take for a detail. The new text says: 'Don't build version 1.5 from the picture amyboard-1.4-sch.png. It shows version 1.4, which has another regulator for the negative rail.' That is much harder to cut by mistake, and it also works if a script changes only this one column.

- **Nothing has to be cut any more to make room.** What only we need has its own column.
- **If the text can't show the reason,** a sentence about it goes into `for_agents` in the same line. This is for rare cases.
- **There is no list of corrections and no extra check.** The history is in git.
- **The list of values corrected by hand in `STATE.md` stays as it is.** It is about values, and this is about the wording of texts.

## The check

A new script, `data/public_text.py`, has the rules in one place. It is used by `generate.py` (also with `--table-only`), `by_hand.py`, `commit_chunk.py` and, for `license-map.tsv`, by `site/build.py`. If a text is refused, nothing is written, and the message names the module, the column, the words, and where the sentence belongs.

| What it refuses | Example |
|---|---|
| d as a person, 'Claude', and 'user' if it means d | 'd ruled IN', 'user: …', 'per user' |
| 'we', 'our', 'us' | 'so we keep no copy' |
| names of our own scripts and tables. It takes them from the folder `data/`, so the list stays complete by itself | 'data/photo-includes.tsv', 'STATE.md' |
| a full date since 1 September 2026, the month in which this project began | '2026-12-27' |
| words from our work, together with the words around them | 'the other rows of this repo', 'handwritten row 11', 'the detector', 'ruling', 'not counted', 'pooled' |
| our program as somebody who acts | 'The program says', 'The program leaves out', 'A script counted'. 'The program DesignSpark PCB' is allowed |
| our module numbers | 'p597' |

**Ordinary words of builders are allowed:** 'user manual', 'two rows of pins', 'envelope detector'. `notes` will get such sentences.

**Text between quotation marks is left out,** because makers may write all of this. A maker's README says 'designed for a single row', for example. An opening mark only counts at the start of a word, and a closing mark only at its end. Otherwise, the apostrophes in 'the maker's drawing was chosen; d ruled it in, and it's fine' would hide the middle.

**Tried out with a draft:**

- **The narrower word list finds the same modules** as the first draft with single words, with one exception in each direction in `creator_basis` (p1125 and p354). Both have internal wording, so step 2 adds the missing case.
- **No false alarms so far.** I looked at the refused texts in `type_basis`, `creator_basis`, `notes` and `reason`. All of them have internal wording.
- **It would have stopped three of the four notes of 27 December:** p355, p566 and p912. It doesn't stop p625 ('layout stripboard, not perfboard: …'). That text argues with somebody, but it has no internal word. No list of words can find this. The rule 'Evidence says what a document shows' has to prevent it.

**A second, small check:** if `layout` has a value or `schematic?` says `x`, the evidence may not be empty. It runs after the component program, because the evidence comes from there. `generate.py` already has the same rule for panels and prototypes.

## How the existing texts are sorted

I sorted all 155 texts of `followup` once, as a trial. The list is `followup-sorted-draft.tsv` in the shared notes folder of these sessions. It says where each text goes, but doesn't have the new wording yet. A text can go to several places:

| Where | Different texts | Modules |
|---|---|---|
| `layout_basis` | 82 | 192 |
| `for_agents` | 61 | 72 |
| `schematic_basis` | 38 | 51 |
| `notes` | 42 | 43 |
| another evidence column | 3 | 3 |
| nowhere, at least in part | 46 | 98 |

Of the last group, 24 texts go completely. They are on 49 modules. The report of step 2 lists each one with the reason.

**What a script can do:**

- **All of `panel_basis`, `photos_basis` and most of `license_basis`.** The additions always look the same. `panel_photos.py` is changed too, or it would write them again.
- **Most of `creator_basis`,** because a few sentences are used for many modules. One sentence covers 49 modules, for example.
- **The evidence for layout and schematic.** It comes from `module-documents.tsv`, a result of the component program. This table already says which boards, gerbers and schematics belong to a module, which ones count, and why others don't, for example 'old version' or 'backup'. A second search by file names could contradict it on the same page.

| Value | Modules | What the script does |
|---|---|---|
| `layout` has a value | 915 | The table lists a board or gerbers for 878 of them. Most of the other 37 are drawings and photos of builds without a circuit board. For those, `layouts.py` finds candidates by their names, and somebody looks at them |
| `schematic?` says `x` | 487 | The table lists a schematic for 467 of them. 12 of the other 20 are modules by Erica Synths (p14 to p25), whose files are in archives. Their notes of today say so |
| `layout` is blank | 249 | It only writes that there is no board file if that is certain: the component program lists no board, no gerbers, no archive and no document of an unknown kind, and the folder has no type of file that the script doesn't know. In a trial, this was the case for 161 modules. The others are named, and somebody looks at them |

**If the value and the table don't fit together,** the script names the module and writes nothing. For example, 49 modules have 'gerbers' in `layout`, but the component program lists none for them. p324 shows why blank cells need care: its board files end in `.pcb`, and the component program doesn't list them at all.

**What has to be written by hand:** 131 texts of `followup`, the 20 of `notes`, the 15 reasons, and what remains of `creator_basis` and `type_basis`. That is about 250 texts. The modules that the script names come on top.

**New modules:** the component program runs after the module is in the table. So the same script fills in the evidence after that run, and `generate.py` asks for it. `cards.py` creates the new columns, and `commit_chunk.py` accepts texts for them.

## Ten modules before and after

They have [a page of their own](evidence-and-notes-examples.md), so that the texts stand in only one place. 'Only for us' there means `for_agents`. In the file, each entry begins with the name of its column, for example 'creator: from d, 2026-09-28'.

- **p774** shows what the page says after the small fixes. The branch `claude/answers-by-hand` adds a sentence about our program to its `reason`, and step 2 moves it into `for_agents`.
- **p126:** this maker has 49 modules in the table. The sentence about the maker fits all of them, and the one about the layout fits 43.
- **p355:** the reminder to look at it again stays in `spec/crawler/spec.md`.
- **p689 and 25 other modules from the same repo** (`pichenettes/eurorack`) aren't among the ten, but the review asked about them. Their remark 'count taken from the fork's XML copy' goes nowhere, because it is no longer true. The component program now takes the counts of all 26 from the maker's BOMs.

## What `CLAUDE.md` will say

Nothing changes there until d has seen it. These places change in the same commit as the columns, because otherwise `CLAUDE.md` would tell sessions to write what the check refuses. The line numbers are those of `d6ad83af1`.

**New, in 'Generated, not hand-maintained',** which only sessions read that change the table or its sources:

> **Who reads which text.** In `data/modules.tsv` and `data/components-by-hand.tsv`, the column `for_agents` is for us: d's decisions and words, what nobody has checked yet, and how our programs handled the module. Every other text is for visitors, and the website shows it. The columns ending in `_basis` and `reason` say what a value rests on, or why it is blank. `notes` says what somebody has to know before they buy or build. A warning goes into `notes`, also if it is evidence, and it names its consequence. If a fact matters to visitors and to us, write it twice, each time for that reader. A question that only d can answer goes into `data/needs-ruling.tsv`.

**Changed:**

| Line | Today | New |
|---|---|---|
| 104 | 'prints it in the audit's Follow-up column' | 'prints it in the audit's column 'For agents'' |
| 157 | 'record it with a `creator_basis` starting `user:`' | 'say in `creator_basis` that the editor of this table knows it, and put d's words into `for_agents`' |
| 189 | 'the complication is noted in the row's follow-up with every schematic file named. `generate.py` adds that note automatically (…); split rows sharing a folder get it by hand.' | '`schematic_basis` names every schematic file. `generate.py` lists modules with several schematic files in the audit, so that somebody can check them.' |
| 203, only if d says yes | '`notes` carries cross-references only: …' | '`notes` says what somebody has to know before they buy or build, and no other column says: warnings with their consequence, parts from elsewhere, other versions, expanders, and designs it is based on if there is more than one.' The sentences after it stay |
| 256 | 'An answer that d gives goes there too, with d's words.' The branch `claude/answers-by-hand` changes this sentence as well | '… `reason` says what the maker's documents show, in words for visitors. d's words, and why the program is wrong, go into `for_agents`.' |

`spec/components/switch.md`, 'Answers that were worked out by hand', gets the same change for `reason`, and a line for the new column.

## What 'optional' means

`spec/components/spec-beta.md`, 'What if the SMD components are optional?', gets this paragraph:

> **When is SMD soldering optional?** If there is a way to build the module without it. This is also the case if THT parts have to take the place of the SMD parts. d, 2026-12-27, about the Vorg (p774): 'It is optional, because you have the option to leave it out. If you leave it out, you must use THT transistors instead. That makes the SMD soldering optional.'

The program's rule and its results don't change.

## Does it fit the later programs?

- **`details`** will save each value together with its evidence. The `_basis` columns are exactly that, and now every value has one. The evidence for boards and schematics comes from `components`, as `spec/details/spec.md` says. The program can overwrite its own columns at any time, because no notes by people are in them. They stand in `for_agents`, which no program writes.
- **`table`** will bring together what others have saved. It takes `notes` and needs nothing from `for_agents`.
- **If something isn't clear,** the `_basis` column says what was found and why it doesn't settle the value. A blank value then has a reason.

## Where this meets other sessions

Another session changes how the program grades factory assembly. Nothing in the code of `data/components/` has to change for this plan: `fill_input.py` only takes the columns that it knows. The two jobs meet in three places:

1. **`smt()` in `site/build.py`.** One line there calls `for_readers()`. I change only this line.
2. **`spec-beta.md`.** I add a paragraph under 'What if the SMD components are optional?'. The other session works on 'Assembly grade'.
3. **`data/components/current/answers.tsv`.** It contains the reasons by hand, so 15 of them change, and also those to which the job about answers by hand adds a sentence. Whoever is merged second runs `generate.py` again. That job also changes `by_hand.py`, its test and the section of `switch.md`.

## What it costs

- **Once:** I expect about two hours, about 30 minutes of it for the full check. How many modules the script names isn't known exactly, and each of them takes a look. The work changes `generate.py`, `by_hand.py`, `cards.py`, `commit_chunk.py`, `panel_photos.py`, `site/build.py`, their tests, `spec/components/switch.md` and `CLAUDE.md`.
- **For good:** two more columns in `modules.tsv` (three new ones, one gone), one more in `components-by-hand.tsv`, and one small script. For a new module, a script fills in the evidence for schematic and layout. `for_agents` stays empty for most modules.
- **Table and website have to be merged together.** Today's website stops with an error if `followup` is missing.
- **No download is needed.** The lists of files are in the repo.

**How I will check it:**

- A script compares every value before and after. Only `notes` may differ.
- Every old text is either in a new place or in the list of texts that went.
- A test tries the check with the four notes of 27 December, with quotes by makers, with apostrophes, and with ordinary words of builders.
- I build the website and look at the pages of the ten modules.
- The full check runs once, at the end.

## Values that may be wrong

I found these on the way. This job doesn't change them.

- **Four modules may lack a prototype mark:** p455 (README: awaiting PCBs, not fully tested), p457 and p458 (README: In Design), and p772 (README: coming soon). `prototype` is empty for all four.
- **p324 has two board files, but `layout` is blank.** The README names the program, DesignSpark PCB.
- **p566 is 12HP wide according to its build guide, but `Panel` is blank.** Our rules only take the width from panel files, the README or the name of the module.
