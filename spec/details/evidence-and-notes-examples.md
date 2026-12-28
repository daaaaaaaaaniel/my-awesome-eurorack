# What visitors see, and what developer mode adds: eleven examples

**This page is for d.** You said that three kinds of things are mixed together: 'info about the genealogy of a module + tips for builders + notes for developers'. Together with the evidence, that makes four places. This page shows them for ten modules, and for p1062, which you asked about. Nothing is built yet. The technical side is in [the plan](evidence-and-notes-plan.md).

## The four places

| Place | What stands there | Who sees it |
|---|---|---|
| **Notes** | the relatives of a module: what it is based on, other versions, its system, its expanders | everybody: at the top of the module's page, and in the main table |
| **Build notes** (new) | warnings: known faults, traps, parts that you have to get elsewhere. Only 32 of the 1,164 modules have one | everybody: at the top of the module's page, and in the main table |
| **Evidence** | which file or sentence a value comes from, or why a cell is blank | everybody: in a closed box near the bottom of the module's page |
| **For developers** (new) | your decisions in your words, what nobody has checked, what our program says | you and the agents: on the website, but only in developer mode |

The box 'Open follow-up', where most of this stands today, is deleted. Each of its texts moves into one of these four places. If a text is out of date or already stands somewhere else, it is deleted.

## Developer mode

There is one website. If you add `?developer` to the end of an address, it switches to developer mode, and your browser remembers that. A bar at the top shows that it is on, and has the switch to turn it off. Your filters stay as they are.

In developer mode, each page has a box 'For developers'. The bar also leads to a list of all modules with something to look at, sorted by kind, for example 'waits for your decision', 'nobody has checked it' or 'the program can't read a document'.

Visitors don't load these texts and find no link to them. But they aren't secret, because our files on GitHub are public.

## What you can decide

1. **Does the main table get the new column `build notes`,** after `build guide`? I recommend yes. Examples 1 to 5 show what would stand in it.
2. **Do evidence and the notes for developers also belong in the main table?** You weren't sure about this. I recommend no, and for the evidence there is a practical reason. GitHub only shows a table up to a size of 512 KB. The main table has 442 KB today, and the evidence has another 413 KB. The plan leaves both out until you answer.

## 1. MotorPot (p566): a warning that is hidden today

**Today, in 'Open follow-up':** 'from the build guide: the module is 12HP, and the 2N3904 has to go in with pins 2 and 3 swapped, because its footprint is wrong'

**Visitors see**
- **Build notes:** The footprint of the 2N3904 is wrong. Put the transistor in with pins 2 and 3 swapped (build guide).
- **Evidence, Panel:** The maker has published no panel files. The build guide says that the module is 12HP wide.

**Developer mode adds**
- Open: the cell `Panel` is blank. Should it say 12HP?
- The build guide has 68 MB, so there is no copy in our files.

## 2. AMYboard (p912): all four places

**Today, in 'Notes':** 'amyboard-v1.5.brd is the newest of v1.0-v1.5; the rest of the repo is the Tulip computer (not eurorack)'
**Today, in 'Open follow-up':** 'the schematic of version 1.5 is only in the Eagle file amyboard-v1.5.sch. The picture amyboard-1.4-sch.png shows version 1.4, which has another regulator for the negative rail'

**Visitors see**
- **Build notes:** Don't build version 1.5 from the picture amyboard-1.4-sch.png. It shows version 1.4, which has another regulator for the negative rail.
- **Notes:** The same repo also has the Tulip computer, which isn't a eurorack module.
- **Evidence, Schematic:** The schematic of version 1.5 is only in the Eagle file amyboard-v1.5.sch.
- **Evidence, Layout:** The board is the Eagle file amyboard-v1.5.brd, the newest of the versions 1.0 to 1.5.

**Developer mode adds**
- Until 2026-12-27, schematic and layout belonged to the Tulip computer by mistake.

## 3. IRONMix (p355): which version to build

**Today, in 'Open follow-up':** 'Readme.md calls version 3.0 the current project. The maker marks version 1.0 with BUGGY-DO-NOT-USE.txt'

**Visitors see**
- **Build notes:** Don't build version 1.0. The maker marks it with a file called BUGGY-DO-NOT-USE.txt. The files linked here are version 3.0, which the maker calls the current one.

**Developer mode adds**
- Our table had version 1.0 until 2026-12-27.

The warning that nobody has built version 3.0 yet stays beside the prototype mark.

## 4. PT2399 Simple Modular Delay (p1267): your words are the only evidence today

**Today, in 'Notes':** 'based on the PT2399 datasheet design'
**Today, in 'Evidence':** 'THT, looked up by hand: d on the drawing: 'this is a stripboard diagram. it shows that the components are all THT.''
**Today, in 'Open follow-up':** 'own row by d's ruling 2026-12-25 ('ok add it'); shares its folder with p597 (2399 Triple Splashback), whose BOM and photos don't belong to it. The schematic (file 'single version.sch') has a TL074 and a 100nF capacitor at the 7805 (C41), the stripboard drawing a TL072 and no such capacitor; all other parts are the same. pt2399+simple+module.png is a smaller copy of the schematic'

**Visitors see**
- **Build notes:** The schematic and the stripboard drawing differ. The schematic has a TL074 and a 100nF capacitor at the 7805 (C41). The drawing has a TL072 and no such capacitor. The BOM and the photos in the folder belong to another module, the 2399 Triple Splashback.
- **Notes:** based on the PT2399 datasheet design
- **Evidence, Components:** THT, looked up by hand: The stripboard drawing shows only THT parts: resistors and capacitors with leads, two DIP chips and a regulator with three legs. Document: PT2399+DIY+DELAY.jpg
- **Evidence, Schematic:** The schematic is 2399+SIMPLE.png. The file pt2399+simple+module.png is a smaller copy of it.
- **Evidence, Layout:** PT2399+DIY+DELAY.jpg is a drawing for stripboard.

**Developer mode adds**
- d, 2026-12-25, on the drawing: 'this is a stripboard diagram. it shows that the components are all THT.'
- d, 2026-12-25, on giving it an entry of its own: 'ok add it'. It shares its folder with p597.
- Our program has no answer, because it can't read any document of this module that names components.

Your sentence describes the drawing, and anybody can look at it. I did, and it shows what you say. So visitors can check it without knowing who you are.

## 5. midi2cv (p610): something that nobody has checked

**Today, in 'Open follow-up':** 'installed in a home-built synth - check it is eurorack format. layout from images/IMG_0776.JPG, a build on perfboard'

**Visitors see**
- **Build notes:** The maker built it into a home-built synth, with 4 mm banana jacks. The README doesn't say whether it has the eurorack format.
- **Evidence, Layout:** The photo images/IMG_0776.JPG shows the module built on perfboard.

**Developer mode adds**
- Waits for your decision: is this a eurorack module?

## 6. Vorg (p774): an answer by hand that our program contradicts

**Today, in 'Evidence':** 'THT, looked up by hand: The only SMD component is the transistor pair Q1 (BCM857DS). If you leave it out, you must fit two matched BC556 transistors (Q2 and Q3) instead. They are THT. The build guide says: 'you can use a pair of matched BC556 (Q2 and Q3)'. d's rule of 2026-12-24: 'in cases where there is an option to skip all SMD soldering, then THT is the correct answer'. d confirmed THT for this module on 2026-12-27: 'good choice yes', in answer to 'I'd keep THT and correct the sentence''. Below it: 'the program's own answer: both, from the iBOM: Vorg/vorg.html'

**Visitors see**
- **Evidence, Components:** THT, looked up by hand: The only SMD component is the transistor pair Q1 (BCM857DS). You can leave it out and fit two matched BC556 transistors (Q2 and Q3) instead. They are THT. The build guide says: 'you can use a pair of matched BC556 (Q2 and Q3)'. Document: Vorg Build Guide.pdf

**Developer mode adds**
- d, 2026-12-24: 'in cases where there is an option to skip all SMD soldering, then THT is the correct answer'. d, 2026-12-27, on this module: 'good choice yes', in answer to 'I'd keep THT and correct the sentence'
- Our program says 'both', from Vorg/vorg.html, because it counts Q1 as an SMD part and can't tell that it can be left out. It counted 1 SMD part, 53 THT parts and 5 panel parts.

Today, a visitor reads 'THT' and then 'both'. Vorg would also be in the list, under 'the program says something else than the answer by hand'.

## 7. Dub Delay (p126): only you know it

**Today, in 'Evidence':** 'user: d 2026-09-28 00:08: the GitHub account odeliy is the maker Noise Reap (the repo itself names no brand)'
**Today, in 'Open follow-up':** 'schematic PDF only (KiCad export) - no EDA source, BOM or gerbers in the repo'

**Visitors see**
- **Evidence, Creator:** The repo doesn't name the maker. The editor of this table knows that the GitHub account odeliy belongs to Noise Reap.
- **Evidence, Layout:** The repo only has the schematic as a PDF. It has no board file and no gerbers.

**Developer mode adds**
- The name of the maker is from d, 2026-09-28.

No document shows this. If the page didn't say so, visitors would look for it in the repo in vain.

## 8. EuroPi, through-hole (p324): a blank cell with a reason

**Today, in 'Notes':** 'See alt. version: EuroPi (surface-mount)'
**Today, in 'Open follow-up':** 'board files are .pcb (not read by the detector); THT from README'

**Visitors see**
- **Notes:** the same as today
- **Evidence, Layout:** There are two board files for the program DesignSpark PCB (.pcb). This table has no entry for that program yet, so the cell is blank.

**Developer mode adds**
- Open: which word should `layout` have for DesignSpark PCB?
- The THT answer was also looked up by hand, from the README: 'the entirely through-hole build'. Our program now finds the same answer in the BOM.

## 9. PT2399 Delay (p185): only evidence

**Today, in 'Open follow-up':** 'kicad_pcb is an empty board - schematic only so far. layout from photos/prototype-board.jpg, a build on perfboard'

**Visitors see**
- **Evidence, Layout:** The photo photos/prototype-board.jpg shows the module built on perfboard. The KiCad board file is empty.

**Developer mode adds** nothing. Most modules look like this one: no build notes, and nothing for developers.

## 10. Euro Mate (p1262): a decision by you

**Today, in 'Open follow-up':** 'bench tool, no eurorack panel; d ruled IN 2026-12-20 ('yes'). Gerbers: pcb_finals/run_2/helper_euro-mate_v1.zip. BOM: helpers/euro-mate/ibom.html'

**Visitors see**
- **Evidence, Panel:** It is a tool for the workbench and has no eurorack panel.
- **Evidence, Layout:** The board is a KiCad file in helpers/euro-mate/kiCad. The gerbers are in pcb_finals/run_2/helper_euro-mate_v1.zip.

**Developer mode adds**
- Taken in although it has no eurorack panel. d, 2026-12-20: 'yes'
- Nobody has checked yet whether the board helpers/euro-mate/kiCad/euro-mate.kicad_pcb belongs to this module.
- The THT answer was also looked up by hand, from the schematic. Our program now finds the same answer.

The BOM isn't named any more, because the page already links it.

## 11. Polivoks VCF (p1062): a note that is deleted

**Today, in 'Notes':** 'panel: PolivoksVCF-1.0-8HP-PCB-panel.brd'

You asked: 'is this redundant? do we already have an evidence column'. Yes to both. The evidence for the panel already says that the panel was measured in this file. So the note is deleted, and nothing is lost.

We have evidence columns for type, creator, licence, prototype mark, panel, photos and build guide. Schematic and layout have none, as you remembered. They get theirs now.
