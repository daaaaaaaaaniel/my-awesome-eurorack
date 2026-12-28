# Plan: evidence for visitors, notes for agents

**Status:** step 1, the plan. Nothing is built yet. A reviewer reads this plan, then d looks at the ten examples and answers the one question below. Only then does the work begin.
**Checked against:** table `d6ad83af1` (branch `claude/check-small-fixes`), website `8effab6ef` (branch `claude/check-small-fixes-website`), on 2026-12-28.
This page goes when the work is done. What stays true moves to `CLAUDE.md` and to the top of the scripts.

## In short

- **The column `followup` goes.** Its texts move to the columns where they belong.
- **Three columns are new in `data/modules.tsv`:** `schematic_basis` and `layout_basis` for visitors, and `for_agents` for us.
- **`data/components-by-hand.tsv` gets a column `for_agents` too.** Its column `reason` is for visitors from then on.
- **One rule for both tables:** `for_agents` is for us, and every other text is for visitors. The website never shows `for_agents`.
- **The main table gets no new column.** But the text in its column `notes` would change for about 69 modules, and that needs d's yes.
- **A check** refuses a text for visitors that contains internal wording. It runs whenever the table is built.

`for_agents` isn't secret. The repo is public, so anybody can open the file and read it. It only isn't shown as information about the module.

## The question for d

**May the texts in the column `notes` of the main table change in two ways?**

1. **Remarks for builders go in.** Example MotorPot (p566): the cell is empty today. It would say: 'The footprint of the 2N3904 is wrong. Put the transistor in with pins 2 and 3 swapped (build guide).' This concerns about 40 modules.
2. **Internal wording comes out.** Example Castor & Pollux (p11): '(d, 2026-09-26)' at the end of the note goes. This concerns 29 modules.

**Recommendation: yes.** Somebody who works with the main table and not with the website needs a warning about a wrong footprint just as much. No other cell of the main table changes.

If the answer is no, the remarks go into a further column, `for_builders`, which only `data/modules.tsv` and the website have. The internal wording then stays in the main table.

**Why the main table needs no evidence columns.** d asked on 2026-12-27: 'perhaps it should change? otherwise where would the extra columns go?' There are two tables. The main table, `eurorack-open-source.csv`, has no evidence for any value, also not for the type or the licence. All evidence is in `data/modules.tsv`, from which the main table is made. That is where the columns for schematic and layout are missing, so that is where they go. The website shows them from there.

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
| `schematic_basis` (new) | visitors | why the cell says `x` or is blank, or why this file is linked and not another one. If the link explains itself, it stays empty | p912: 'The schematic of version 1.5 is only in the Eagle file amyboard-v1.5.sch.' |
| `layout_basis` (new) | visitors | which files the layout rests on, or why the cell is blank | p185: 'The photo photos/prototype-board.jpg shows the module built on perfboard.' |
| the other columns ending in `_basis` | visitors | the same as today, without internal wording | p126: see the examples |
| `notes` | visitors | what a builder has to know and no other column says: other versions, designs it is based on, parts from elsewhere, known faults | p566: 'The footprint of the 2N3904 is wrong. …' |
| `for_agents` (new) | us | d's decisions with d's words, open questions about the module, how our programs handled it, and why a text reads as it does | p1262: 'module: taken in although it has no eurorack panel. d, 2026-12-20: 'yes'' |
| `reason` in `components-by-hand.tsv` | visitors | what the maker's documents show | p359: 'The board has only two pots and three jacks. …' |
| `for_agents` in `components-by-hand.tsv` (new) | us | who decided it and in which words, what our program says and why it is wrong, and when the entry can go | p359: 'd decided that it stays THT (2026-12-19)' |

**How `for_agents` is written in `modules.tsv`.** Each entry begins with the name of the column that it is about, or with `module`. Several entries are separated by ` | `. `generate.py` refuses an entry without such a beginning.

**Answers by hand.** The reason for visitors stands in `reason`, and everything for us stands in `for_agents` of the same line. If an entry is deleted later, because the program finds the answer itself, its notes go with it. This plan doesn't touch `rejected`.

**Why our program is wrong goes into `for_agents`,** never into `reason`. The job about answers by hand deletes the column `rejected`, and keeps its content as a sentence in `reason`, for example 'The program says `both`, because …' (p774). That is right for now, because `for_agents` doesn't exist yet. The two jobs don't wait for each other:

- **If that job is merged first,** step 2 of this plan moves those sentences into `for_agents`, unchanged.
- **If this job is merged first,** that job writes them into `for_agents` at once. If it still writes one into `reason`, the check refuses it.

Often the same fact matters to both readers. In p774, visitors read that Q1 can be left out, and we read that the program can't tell this.

## Where does a sentence go?

Go through the questions in this order, for each sentence and not for each text.

1. **Is it about us?** That means: what d decided, what somebody still has to look at, how our programs work, or what we changed. Then it goes into `for_agents`.
2. **Does it say what a value rests on, or why a cell is blank?** Then it goes into the `_basis` column of this value. For THT/SMD answers by hand, it goes into `reason`.
3. **Does a builder have to know it, and no other column says it?** Then it goes into `notes`.
4. **Does the page already say it, or is it no longer true?** Then it goes nowhere, and the report lists it.

**If a fact matters to both,** it stands in both places, each time in words for that reader.

**Evidence says what a document shows.** It doesn't argue against another answer, doesn't reply to a question from the chat, and doesn't tell how we found it.

Cases that are hard to sort:

| Case | What happens |
|---|---|
| **d read it in a document** (p1267) | The document is the evidence, so visitors read what it shows. d's sentence goes into `for_agents` |
| **Only d knows it,** and no document says so (p126) | Visitors read: 'The repo doesn't say so. The editor of this table knows it.' Otherwise they would look for it in the repo in vain. The date and d's words go into `for_agents` |
| **It comes from the first version of the table,** which was written by hand (p1134) | Visitors read: 'From the first version of this table. The repo doesn't name the maker.' The number of the old row goes into `for_agents` |
| **A folder has several versions of a board** (p1078) | Visitors read which version the entry describes, and what shows that it is the newest. The names of the files that our program leaves out go into `for_agents` |
| **Nobody has checked something** (p610: is it in eurorack format?) | It is a task for us, so it goes into `for_agents`. If a builder could lose money because of it, a sentence goes into `notes` too |

## What the website shows

- **'Open follow-up' disappears.**
- **'Evidence' gets two new lines,** Schematic and Layout. All other lines stay.
- **'Notes', at the top of the page, shows the column `notes`,** now with the remarks for builders. The search finds them too.
- **`for_readers()` goes.** Its two callers show the text as it is, because it has no words of d any more.
- **The line 'the program's own answer: …' goes** from the evidence of answers by hand (`answer_text()` in `site/build.py`). A visitor would read 'THT' and then 'both', without the explanation, which is in `for_agents`. The documents that the program has read stay on the page. Its own answer stays in `answers.tsv` and in `enrichment-audit.md`.
- **The page 'About'** explains the two new lines.

`enrichment-audit.md` isn't a page for visitors. It is our list for checking, and nothing on the website links to it. It gets the new evidence and a column 'For agents' in place of 'Follow-up'. What the program adds there by itself, for example documents that it can't read, stays.

## How does a session see that a text was already corrected?

**The reason stands in `for_agents`, in the same line of the same file as the text.** Example AMYboard (p912): 'schematic_basis: keep the words about the regulator. Somebody who builds from the picture would use the wrong one.' So whoever opens the line to change the text has the reason in front of them.

- **An entry is only written if somebody could undo the correction by mistake.** The full history is in git.
- **`CLAUDE.md` tells sessions to read `for_agents` before they change a text.** There is no list of corrections and no extra check.
- **The cause becomes weaker too.** The note of p912 lost a fact because it was too long for visitors and somebody shortened it. Now there is a second place, so nothing has to be cut.
- **The list of values corrected by hand in `STATE.md` stays as it is.** It is about values, and this is about the wording of texts.

This doesn't force anybody to read the entry. If the same mistake happens again, `generate.py` could print the entry when its text changes. I leave that out until it is needed.

## The check

A new script, `data/public_text.py`, has the rules in one place. It is used by `generate.py` (also with `--table-only`), `by_hand.py`, `commit_chunk.py` and, for `license-map.tsv`, by `site/build.py`. If a text is refused, nothing is written, and the message names the module, the column, the words, and where the sentence belongs.

| What it refuses | Example |
|---|---|
| d, 'user', 'Claude' | 'd ruled IN', 'user: …' |
| 'we', 'our', 'us' | 'so we keep no copy' |
| names of our own scripts and tables. It takes them from the folder `data/`, so the list stays complete by itself | 'data/photo-includes.tsv', 'STATE.md' |
| a full date since 1 September 2026, the month in which this project began | '2026-12-27' |
| words from our work | 'row', 'ruling', 'detector', 'not counted', 'pooled', 'handwritten' |
| our program as somebody who acts | 'The program says', 'The program leaves out', 'A script counted'. 'The program DesignSpark PCB' is allowed |
| our module numbers | 'p597' |

**Text between quotation marks is left out,** because makers may write all of this. A maker's README says 'designed for a single row', for example.

**Tried out with a draft:**

- **It found hardly any false alarms.** I looked at the refused texts in `type_basis`, `creator_basis`, `notes` and `reason`. All of them have internal wording.
- **It would have stopped three of the four notes of 27 December:** p355, p566 and p912. It doesn't stop p625 ('layout stripboard, not perfboard: …'). That text argues with somebody, but it has no internal word. No list of words can find this. The rule 'Evidence says what a document shows' has to prevent it.

**A second, small check:** if `layout` has a value or `schematic?` says `x`, the evidence may not be empty. `generate.py` already has the same rule for panels and prototypes.

## How the existing texts are sorted

I sorted all 155 texts of `followup` once, as a trial. The list is `followup-sorted-draft.tsv` in the shared notes folder of these sessions. It says where each text goes, but doesn't have the new wording yet. A text can go to several places:

| Where | Different texts | Modules |
|---|---|---|
| `layout_basis` | 82 | 192 |
| `for_agents` | 60 | 71 |
| `schematic_basis` | 38 | 51 |
| `notes` | 40 | 41 |
| another evidence column | 3 | 3 |
| nowhere, at least in part | 45 | 72 |

Of the last group, 24 texts go completely. They are on 49 modules. The report of step 2 lists each one with the reason.

**What a script can do:**

- **All of `panel_basis`, `photos_basis` and most of `license_basis`.** The additions always look the same. `panel_photos.py` is changed too, or it would write them again.
- **Most of `creator_basis`,** because a few sentences are used for many modules. One sentence covers 49 modules, for example.
- **The layout evidence of modules without a note.** 915 modules have a layout. For 853 of them, a trial with the lists of files found the matching files by their names. Most of the other 62 have their files in an archive or in another repo, and there the existing note often says so.
- **The evidence for `x` in `schematic?`.** For 462 of 487 modules, the trial found a file that can contain the schematic.
- **Blank layouts.** 249 modules have none. If the script finds no design file either, it writes that. If it finds one, it writes nothing and names the module.

Where several modules share a folder (179 modules), the script takes the files of each module from `module-files.tsv`. If that isn't clear, it names the module and doesn't guess.

**What has to be written by hand:** 131 texts of `followup`, the 20 of `notes`, the 15 reasons, and what remains of `creator_basis` and `type_basis`. That is about 250 texts.

**New modules:** `cards.py` already looks for the files when it works out the layout. It will also write their names into `layout_basis` and `schematic_basis`. `commit_chunk.py` accepts `for_agents`.

## Ten modules before and after

'Today' is what the website shows in full. A column that isn't named stays as it is.

### p126, Dub Delay (Noise Reap)

**Today,** Evidence, Creator: 'user: d 2026-09-28 00:08: the GitHub account odeliy is the maker Noise Reap (the repo itself names no brand)'. Open follow-up: 'schematic PDF only (KiCad export) - no EDA source, BOM or gerbers in the repo'.

| Column | After |
|---|---|
| `creator_basis` | The GitHub account odeliy belongs to the maker Noise Reap. The repo doesn't say so. The editor of this table knows it. |
| `layout_basis` | The repo only has the schematic as a PDF. It has no board file and no gerbers. |
| `for_agents` | creator: from d, 2026-09-28 |

This maker has 49 modules in the table, and both texts fit 43 of them.

### p185, Eurorack PT2399 Delay (DIYSynthMNL)

**Today,** Open follow-up: 'kicad_pcb is an empty board - schematic only so far. layout from photos/prototype-board.jpg, a build on perfboard'

| Column | After |
|---|---|
| `layout_basis` | The photo photos/prototype-board.jpg shows the module built on perfboard. The KiCad board file is empty. |

### p324, EuroPi, through-hole (Allen Synthesis)

**Today,** Open follow-up: 'board files are .pcb (not read by the detector); THT from README'

| Column | After |
|---|---|
| `layout_basis` | The two board files end in .pcb. The README says that they open in the program DesignSpark PCB. |
| `for_agents` | layout: blank, although there are two board files. The table has no word for DesignSpark yet |

'THT from README' goes, because the reason for THT already says it.

### p355, IRONMix (Voltage Foundry Modular)

**Today,** Open follow-up: 'Readme.md calls version 3.0 the current project. The maker marks version 1.0 with BUGGY-DO-NOT-USE.txt'

| Column | After |
|---|---|
| `notes` | This is version 3.0, which Readme.md calls the current one. Don't build version 1.0: the maker marks it with BUGGY-DO-NOT-USE.txt. |
| `for_agents` | module: was version 1.0 until 2026-12-27. The reminder to look again is in spec/crawler/spec.md |

The warning that version 3.0 hasn't been built yet stays beside the prototype mark.

### p566, Eurorack MotorPot (Deftaudio)

**Today,** Open follow-up: 'from the build guide: the module is 12HP, and the 2N3904 has to go in with pins 2 and 3 swapped, because its footprint is wrong'

| Column | After |
|---|---|
| `notes` | The footprint of the 2N3904 is wrong. Put the transistor in with pins 2 and 3 swapped (build guide). The module is 12HP wide. |
| `for_agents` | notes: from Eurorack_MotorPot_Assembly_Intructions.pdf. It has 68 MB, so there is no copy in our files |

### p610, midi2cv (Elkayem)

**Today,** Open follow-up: 'installed in a home-built synth - check it is eurorack format. layout from images/IMG_0776.JPG, a build on perfboard'

| Column | After |
|---|---|
| `layout_basis` | The photo images/IMG_0776.JPG shows the module built on perfboard. |
| `for_agents` | module: the photos show it in a home-built synth. Nobody has checked whether it is in eurorack format |

### p774, Vorg (Korg + Vult)

**Before,** Evidence, Components, as it will be after the job about answers by hand: 'The only SMD component is the transistor pair Q1 (BCM857DS). If you leave it out, you must fit two matched BC556 transistors (Q2 and Q3) instead. They are THT. The build guide says: 'you can use a pair of matched BC556 (Q2 and Q3)'. The program says `both`, because it counts Q1 as an SMD part and can't tell that it can be left out. d's rule of 2026-12-24: 'in cases where …'. d confirmed THT for this module on 2026-12-27: 'good choice yes', in answer to …'. The sentence about the program isn't on the website yet. Its place in the text is my assumption.

| Column in `components-by-hand.tsv` | After |
|---|---|
| `reason` | The only SMD component is the transistor pair Q1 (BCM857DS). You can leave it out and fit two matched BC556 transistors (Q2 and Q3) instead. They are THT. The build guide says: 'you can use a pair of matched BC556 (Q2 and Q3)' |
| `for_agents` | The program says `both`, because it counts Q1 as an SMD part and can't tell that it can be left out. d's rule of 2026-12-24: 'in cases where there is an option to skip all SMD soldering, then THT is the correct answer'. d confirmed THT for this module on 2026-12-27: 'good choice yes', in answer to 'I'd keep THT and correct the sentence' |

### p912, AMYboard (shorepine)

**Today,** Open follow-up: 'the schematic of version 1.5 is only in the Eagle file amyboard-v1.5.sch. The picture amyboard-1.4-sch.png shows version 1.4, which has another regulator for the negative rail'

| Column | After |
|---|---|
| `schematic_basis` | The schematic of version 1.5 is only in the Eagle file amyboard-v1.5.sch. The picture amyboard-1.4-sch.png shows version 1.4, which has another regulator for the negative rail. |
| `layout_basis` | The board is the Eagle file amyboard-v1.5.brd. |
| `for_agents` | schematic_basis: keep the words about the regulator. Somebody who builds from the picture would use the wrong one. They were cut out by mistake on 2026-12-27 and put back \| layout: until 2026-12-27, schematic and layout belonged to the Tulip Creative Computer, another device in the same repo |

### p1262, Euro Mate (Lenimal)

**Today,** Open follow-up: 'bench tool, no eurorack panel; d ruled IN 2026-12-20 ('yes'). Gerbers: pcb_finals/run_2/helper_euro-mate_v1.zip. BOM: helpers/euro-mate/ibom.html'

| Column | After |
|---|---|
| `layout_basis` | The board is a KiCad file in helpers/euro-mate/kiCad. The gerbers are in pcb_finals/run_2/helper_euro-mate_v1.zip. |
| `notes` | A tool for the workbench, without a eurorack panel. |
| `for_agents` | module: taken in although it has no eurorack panel. d, 2026-12-20: 'yes' |

The BOM goes, because the page already links it.

### p1267, PT2399 Simple Modular Delay (Look Mum No Computer)

**Today,** Evidence, Components: 'THT, looked up by hand: d on the drawing: 'this is a stripboard diagram. it shows that the components are all THT.''. Open follow-up: 'own row by d's ruling 2026-12-25 ('ok add it'); shares its folder with p597 (2399 Triple Splashback), whose BOM and photos don't belong to it. The schematic (file 'single version.sch') has a TL074 and a 100nF capacitor at the 7805 (C41), the stripboard drawing a TL072 and no such capacitor; all other parts are the same. pt2399+simple+module.png is a smaller copy of the schematic'

| Column | After |
|---|---|
| `reason` in `components-by-hand.tsv` | The stripboard drawing shows only THT parts: resistors and capacitors with leads, two DIP chips and a regulator with three legs |
| `for_agents` in `components-by-hand.tsv` | d on the drawing: 'this is a stripboard diagram. it shows that the components are all THT.' |
| `schematic_basis` | The schematic is 2399+SIMPLE.png. The file pt2399+simple+module.png is a smaller copy of it. |
| `layout_basis` | PT2399+DIY+DELAY.jpg is a drawing for stripboard. |
| `notes` | based on the PT2399 datasheet design. The schematic and the stripboard drawing differ: the schematic has a TL074 and a 100nF capacitor at the 7805 (C41), the drawing has a TL072 and no such capacitor. The BOM and the photos in the folder belong to another module, the 2399 Triple Splashback. |
| `for_agents` | module: a module of its own by d's decision, 2026-12-25: 'ok add it'. It shares its folder with p597 |

**Why the reason may leave d out here:** d's sentence describes the drawing, and the drawing is public. I looked at it, and it shows what d says. So a visitor can check the statement without knowing who d is. The column `by` still says `d`.

## What `CLAUDE.md` will say

These lines go into 'Generated, not hand-maintained', which only sessions read that change the table or its sources:

> **Who reads which text.** In `data/modules.tsv` and `data/components-by-hand.tsv`, the column `for_agents` is for us: d's decisions and words, open questions about the module, and how our programs handled it. Every other text is for visitors, and the website shows it. The columns ending in `_basis` and `reason` say what a value rests on, or why it is blank. `notes` says what a builder has to know and no other column says. If a fact matters to both, write it twice, each time for that reader. Before you change a text, read `for_agents` in the same line.

In 'Table conventions', the rule that `notes` carries 'cross-references only' changes with it, if d agrees.

## What 'optional' means

`spec/components/spec-beta.md`, 'What if the SMD components are optional?', gets this paragraph:

> **When is SMD soldering optional?** If there is a way to build the module without it. This is also the case if THT parts have to take the place of the SMD parts. d, 2026-12-27, about the Vorg (p774): 'It is optional, because you have the option to leave it out. If you leave it out, you must use THT transistors instead. That makes the SMD soldering optional.'

The program's rule and its results don't change.

## Does it fit the later programs?

- **`details`** will save each value together with its evidence. The `_basis` columns are exactly that, and now every value has one. The program can overwrite its own columns at any time, because no notes by people are in them. They stand in `for_agents`, which no program writes.
- **`table`** will bring together what others have saved. It takes `notes` and needs nothing from `for_agents`.
- **If something isn't clear,** the `_basis` column says what was found and why it doesn't settle the value. A blank value then has a reason.

## Where this meets the other session

Another session changes how the program grades factory assembly. Nothing in the code of `data/components/` has to change for this plan: `fill_input.py` only takes the columns that it knows. The two jobs meet in three places:

1. **`smt()` in `site/build.py`.** One line there calls `for_readers()`. I change only this line.
2. **`spec-beta.md`.** I add a paragraph under 'What if the SMD components are optional?'. The other session works on 'Assembly grade'.
3. **`data/components/current/answers.tsv`.** It contains the reasons by hand, so 15 of them change, and also those that the job about `rejected` adds a sentence to. Whoever is merged second runs `generate.py` again.

## What it costs

- **Once:** I expect one to two hours, about 30 minutes of it for the full check. The work changes `generate.py`, `by_hand.py`, `cards.py`, `commit_chunk.py`, `panel_photos.py`, `site/build.py`, their tests, `spec/components/switch.md` and `CLAUDE.md`.
- **For good:** two more columns in `modules.tsv` (three new ones, one gone), one more in `components-by-hand.tsv`, and one small script. For a new module, a script fills in the evidence for schematic and layout. `for_agents` stays empty for most modules.
- **Table and website have to be merged together.** Today's website stops with an error if `followup` is missing.
- **No download is needed.** The lists of files are in the repo.

**How I will check it:**

- A script compares every value before and after. Only `notes` may differ.
- Every old text is either in a new place or in the list of texts that went.
- A test tries the check with the four notes of 27 December and with quotes by makers.
- I build the website and look at the pages of the ten modules.
- The full check runs once, at the end.

## Values that may be wrong

I found these on the way. This job doesn't change them.

- **Four modules may lack a prototype mark:** p455 (README: awaiting PCBs, not fully tested), p457 and p458 (README: In Design), and p772 (README: coming soon). `prototype` is empty for all four.
- **p324 has two board files, but `layout` is blank.** The README names the program, DesignSpark PCB.
- **p566 is 12HP wide according to its build guide, but `Panel` is blank.** Our rules only take the width from panel files, the README or the name of the module.
