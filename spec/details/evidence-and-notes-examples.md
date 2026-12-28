# Evidence for visitors, notes for us: one question and ten examples

**This page is for d.** It shows what would change on the website, and it asks one question. Nothing is built yet. The technical side is in [the plan](evidence-and-notes-plan.md).

**The idea:** today, the module pages show everything in 'Open follow-up', also remarks that only we understand. In future, each text is either for visitors or for us, and the website only shows the texts for visitors.

## The question

> **May the column `notes` of the main table also hold warnings and tips for builders, and may our internal remarks go out of it?**

Our rule for `notes` today: it only points to other versions and related designs, and to parts that somebody has to buy elsewhere.

- **About 40 modules get a sentence.** Example MotorPot, where the cell is empty today: 'The footprint of the 2N3904 is wrong. Put the transistor in with pins 2 and 3 swapped (build guide).'
- **29 modules lose words that only we understand.** Example Castor & Pollux: '(d, 2026-09-26)' at the end of the note.

No column is added to the main table, and no other cell changes.

**I recommend yes,** because somebody who only opens the table needs the warning too. If you say no, the warnings appear only on the website, and our internal remarks stay visible in the table and on the website.

**You asked where the extra columns go, if not into the main table.** There are two tables. The main table has no evidence for any value, also not for the type or the licence. All evidence is in a second table, `data/modules.tsv`, from which the main table is made. The columns for schematic and layout are missing there, so that is where they go. The website shows them from there.

## The places in the examples

| Place | Where it is |
|---|---|
| **Notes** | a box at the top of the module's page, and the column `notes` of the main table |
| **Evidence** | a closed box near the bottom of the page. A visitor has to open it |
| **Open follow-up** | in the same closed box, today only |
| **Only for us** | in our own file. The website doesn't show it, but the file is public like the whole repo |

A place that isn't named stays as it is.

## 1. MotorPot (p566): a warning that is hidden today

**Today**
- Notes: empty
- Open follow-up: 'from the build guide: the module is 12HP, and the 2N3904 has to go in with pins 2 and 3 swapped, because its footprint is wrong'

**After**
- **Notes:** The footprint of the 2N3904 is wrong. Put the transistor in with pins 2 and 3 swapped (build guide). The module is 12HP wide.
- **Only for us:** The build guide has 68 MB, so there is no copy in our files.

## 2. AMYboard (p912): a warning that says what it is good for

**Today**
- Notes: 'amyboard-v1.5.brd is the newest of v1.0-v1.5; the rest of the repo is the Tulip computer (not eurorack)'
- Open follow-up: 'the schematic of version 1.5 is only in the Eagle file amyboard-v1.5.sch. The picture amyboard-1.4-sch.png shows version 1.4, which has another regulator for the negative rail'

**After**
- **Notes:** the sentence of today, and then: Don't build version 1.5 from the picture amyboard-1.4-sch.png. It shows version 1.4, which has another regulator for the negative rail.
- **Evidence, Schematic:** The schematic of version 1.5 is only in the Eagle file amyboard-v1.5.sch.
- **Evidence, Layout:** The board is the Eagle file amyboard-v1.5.brd.
- **Only for us:** Until 2026-12-27, schematic and layout belonged to the Tulip computer by mistake.

## 3. IRONMix (p355): which version to build

**Today**
- Notes: empty
- Open follow-up: 'Readme.md calls version 3.0 the current project. The maker marks version 1.0 with BUGGY-DO-NOT-USE.txt'

**After**
- **Notes:** This is version 3.0, which the maker calls the current one. Don't build version 1.0: the maker marks it with a file called BUGGY-DO-NOT-USE.txt.
- **Only for us:** Our table had version 1.0 until 2026-12-27.

The warning that nobody has built version 3.0 yet stays beside the prototype mark.

## 4. Vorg (p774): your words go out of the evidence

**Today**
- Evidence, Components: 'THT, looked up by hand: The only SMD component is the transistor pair Q1 (BCM857DS). If you leave it out, you must fit two matched BC556 transistors (Q2 and Q3) instead. They are THT. The build guide says: 'you can use a pair of matched BC556 (Q2 and Q3)'. d's rule of 2026-12-24: 'in cases where there is an option to skip all SMD soldering, then THT is the correct answer'. d confirmed THT for this module on 2026-12-27: 'good choice yes', in answer to 'I'd keep THT and correct the sentence''
- Below it: 'the program's own answer: both, from the iBOM: Vorg/vorg.html', and three numbers of parts

**After**
- **Evidence, Components:** THT, looked up by hand: The only SMD component is the transistor pair Q1 (BCM857DS). You can leave it out and fit two matched BC556 transistors (Q2 and Q3) instead. They are THT. The build guide says: 'you can use a pair of matched BC556 (Q2 and Q3)'. Document: Vorg Build Guide.pdf
- **Only for us:** your rule and your confirmation, word for word, and what our program says.

Today, a visitor reads 'THT' and then 'both'. That line about our program goes from all answers that were worked out by hand.

## 5. PT2399 Simple Modular Delay (p1267): only your words are the evidence today

**Today**
- Notes: 'based on the PT2399 datasheet design'
- Evidence, Components: 'THT, looked up by hand: d on the drawing: 'this is a stripboard diagram. it shows that the components are all THT.''
- Open follow-up: 'own row by d's ruling 2026-12-25 ('ok add it'); shares its folder with p597 (2399 Triple Splashback), whose BOM and photos don't belong to it. The schematic (file 'single version.sch') has a TL074 and a 100nF capacitor at the 7805 (C41), the stripboard drawing a TL072 and no such capacitor; all other parts are the same. pt2399+simple+module.png is a smaller copy of the schematic'

**After**
- **Notes:** the sentence of today, and then: The schematic and the stripboard drawing differ. The schematic has a TL074 and a 100nF capacitor at the 7805 (C41). The drawing has a TL072 and no such capacitor. The BOM and the photos in the folder belong to another module, the 2399 Triple Splashback.
- **Evidence, Components:** THT, looked up by hand: The stripboard drawing shows only THT parts: resistors and capacitors with leads, two DIP chips and a regulator with three legs. Document: PT2399+DIY+DELAY.jpg
- **Evidence, Schematic:** The schematic is 2399+SIMPLE.png. The file pt2399+simple+module.png is a smaller copy of it.
- **Evidence, Layout:** PT2399+DIY+DELAY.jpg is a drawing for stripboard.
- **Only for us:** both sentences by you, word for word.

Your sentence describes the drawing, and anybody can look at it. I did, and it shows what you say. So visitors can check it without knowing who you are.

## 6. Dub Delay (p126): only you know it

**Today**
- Evidence, Creator: 'user: d 2026-09-28 00:08: the GitHub account odeliy is the maker Noise Reap (the repo itself names no brand)'
- Open follow-up: 'schematic PDF only (KiCad export) - no EDA source, BOM or gerbers in the repo'

**After**
- **Evidence, Creator:** The repo doesn't name the maker. The editor of this table knows that the GitHub account odeliy belongs to Noise Reap.
- **Evidence, Layout:** The repo only has the schematic as a PDF. It has no board file and no gerbers.
- **Only for us:** The name of the maker is from you, 2026-09-28.

No document shows this. If the page didn't say so, visitors would look for it in the repo in vain.

## 7. midi2cv (p610): something that nobody has checked

**Today**
- Notes: empty
- Open follow-up: 'installed in a home-built synth - check it is eurorack format. layout from images/IMG_0776.JPG, a build on perfboard'

**After**
- **Notes:** The maker built it into a home-built synth, with 4 mm banana jacks. The README doesn't say whether it has the eurorack format.
- **Evidence, Layout:** The photo images/IMG_0776.JPG shows the module built on perfboard.
- **Only for us:** Nobody has checked the format.

## 8. EuroPi, through-hole (p324): a blank cell with a reason

**Today**
- Open follow-up: 'board files are .pcb (not read by the detector); THT from README'

**After**
- **Evidence, Layout:** There are two board files for the program DesignSpark PCB (.pcb). This table has no entry for that program yet, so the cell is blank.

## 9. PT2399 Delay (p185): what the layout rests on

**Today**
- Open follow-up: 'kicad_pcb is an empty board - schematic only so far. layout from photos/prototype-board.jpg, a build on perfboard'

**After**
- **Evidence, Layout:** The photo photos/prototype-board.jpg shows the module built on perfboard. The KiCad board file is empty.

## 10. Euro Mate (p1262): a decision by you

**Today**
- Notes: empty
- Open follow-up: 'bench tool, no eurorack panel; d ruled IN 2026-12-20 ('yes'). Gerbers: pcb_finals/run_2/helper_euro-mate_v1.zip. BOM: helpers/euro-mate/ibom.html'

**After**
- **Notes:** A tool for the workbench, without a eurorack panel.
- **Evidence, Layout:** The board is a KiCad file in helpers/euro-mate/kiCad. The gerbers are in pcb_finals/run_2/helper_euro-mate_v1.zip.
- **Only for us:** Taken in although it has no eurorack panel. d, 2026-12-20: 'yes'

The BOM isn't named any more, because the page already links it.
