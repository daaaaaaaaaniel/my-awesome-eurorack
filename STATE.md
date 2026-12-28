# STATE — where the work stands

This is mostly an old log. `CLAUDE.md`, 'Where things are recorded', says what still belongs here and what doesn't. Don't add progress or reports.

_Last updated: 2026-09-26 12:55 Helsinki — 993 rows (p1–p1096; p951–p1046 reserved for the review branch); `data/needs-ruling.tsv` holds 131 questions for d; exclusions are recorded per CLAUDE.md hard rule 5._

## Status

| phase | state | output |
|---|---|---|
| 0 — conventions | done | `CLAUDE.md` |
| 1 — harvest | done | `data/inventory.tsv` — 331 star-list repos (+ user-added ones, `page = user-added`), all resolve via `git ls-remote`, SHAs pinned. **Top-up 2026-10-08:** the list now holds 351; 16 new repos added as page 12, 2 kept off by d (`data/skips.tsv`), 3 poetaster repos already user-added. **Top-up 2026-10-22:** 360 starred; 7 more added (page 12), 1 rename logged. **Top-up 2026-12-19:** 400 starred; 57 more added (page 14), 4 account renames logged |
| 2 — triage | **done** — all rulings in (2026-10-08 top-up: d ruled the 4 REVIEW rows IN; 2026-10-22: 7 more, d's rulings in); 2026-12-19: 57 more, d's rulings on the last 3 in 2026-12-20 | `data/triage.tsv` → `triage.md` (`python3 data/triage_md.py`) — 400 IN / 46 OUT / 3 DEFERRED of 449 repos (2026-12-20); 1,468 module dirs detected (upper bound) |
| pilot | done, corrected once | 13 rows from a 31-repo seeded sample (`data/pilot-sample.tsv`) |
| 3 — bulk enrich | **done** except d's rulings — 993 rows (2026-09-26 12:55); 131 questions wait in `data/needs-ruling.tsv` | `data/modules.tsv` |
| prefetch (evidence for 3) | **done** 2026-09-26 — all 1,305 todo dirs of `data/runlist.tsv` (v18 at pinned SHAs); 1 unreachable repo (triglav-modular/Voltage_Processor, 404) | `data/components-out.tsv` (SMD 382 / THT 214 / both 146 / blank 563), `data/readme-extracts/` |
| 3b — THT/SMD Pass B | not started | |
| 4 — dedupe + merge | not started | |
| private backup of makers' files | **complete** as of 2026-12-22. For every module in the table it holds the files the table's answers were read from, and its boards, schematics, gerbers, parts lists, build guides and licences (two repos were already gone from GitHub: only what was saved before). Left out on purpose: firmware, datasheets, old versions, and for now the panel files the table doesn't name (issue #17). Known weak spot: issue #24 | `data/backup_files.py` decides which files belong in it, lists what is missing and adds it (tests: `backup_files_test.py`); `generate.py` prints a reminder when files are missing; `CLAUDE.md` tells sessions to use it |

## Who runs what

- **The bulk run is run by the Opus session only** (user, 2026-09-26), starting on the user's
  command. Other sessions review and leave notes in `folder-bus-2/messages/`; they do not run
  the detectors or push to `claude/work-handoff-chat-i8tz65`.
- **Overnight run, 2026-09-26 (user, 05:16-05:33 Helsinki): GO.** Scope: ALL "todo" rows of
  `data/runlist.tsv`, every tier, in tier order (~1,305 dirs; the runlist is the count). Deadline
  **15:00 Helsinki = 12:00 UTC** (weekly reset): get as close to done as possible. Order: v19 +
  its re-prefetch first (done or in progress), then the enrichment chunks.
- **Check-ins never stop the run.** A scheduled "bulk-run check-in" (every 40 min) resumes work if
  it stopped silently. It ends the run ONLY when no "todo" rows remain or a note from d in
  `messages/` says stop - never because a chunk failed, a repo was hard, or it is unclear what
  "finished" means. If a check-in arrives mid-work: keep going, reschedule the next one.
- Rows that need d's ruling are skipped and logged (`data/needs-ruling.tsv`), never waited on.
  Never spend 15+ minutes on one module: log it as a follow-up and move on.

## Blocking decisions (the user's call)

1. ~~Scope~~ — **decided (user, 2026-09-26): take everything ruled IN**; no global
   re-count. The count itself is not needed; progress on extraction is.
2. ~~Curated `crimps` row~~ — **decided (user, 2026-09-26): `SMD`.** Applied as the first
   `CURATED_OVERRIDES` entry in `generate.py`. Footprints: 58 SMD + 4 THT
   (2 radial electrolytics, 2 DO-41 diodes). Jinx followed (user). The rule now allows
   **up to 5 THT passives**, and **any THT IC beside SMD parts means `both`** (user) —
   THT transistors count toward the 5 (user); `detector_version` 9 reports
   `tht_passive` / `tht_transistor` / `tht_ic`, telling transistors from TO-92 regulators by
   reference designator (`Q…`). Borderline calls are queued per module as a
   **"review components"** follow-up in `enrichment-audit.md` (currently: Precision Adder). Crimps and
   Jinx are `SMD` by the rule itself, no longer exceptions. (Brief v5 power-entry and v6
   10%-proportion experiments were reverted.)

## Zipped repos

Zips are unpacked **in the cloud container** (user, 2026-09-26), never committed. Only the
evidence comes back: `data/zip-contents/<owner>_<repo>.txt` lists every file as
`<outer.zip>!<path>` (nested zips as `…!<inner.zip>!<path>`), plus per-repo tallies.
`module_dir` is the zip name and `link` is the zip's `/blob/` URL (`generate.py` accepts
`/blob/` as a deep link).

- **`erica-synths/diy-eurorack` — done.** 12 zips → 12 rows. Every zip has an Eeschema-PDF
  schematic, PCB + panel gerbers and `.xls` BOMs with a Package column, but no KiCad source
  (`layout = gerbers`). Components from the BOM packages (`data/zip-contents/erica-bom-tally.txt`).
  Open points for the user:
  - ~~Delay~~ — **decided (user, 2026-09-26): IN.** Its DSP MCU board is proprietary (not in
    the repo); `License` records the split and `notes` link the board's product page.
  - ~~Output~~ — **decided (user, 2026-09-26): stays `both`** (1 SMD LM4808 + 74 THT).
  - **Swamp**'s BOM has no Package column → components blank, queued for Pass B.
- **`pixiemars/GMSNPure` — done** (p119–p125): 7 zips, one module each, **Eagle** `.sch`/`.brd`
  (not KiCad). Packages from the `.brd` XML, part-name packages resolved by the BOM PDFs in the
  repo root. Power Strip blank (OS-CON package unstated). Listing in `data/zip-contents/`.
- **`Mental-Noise/*` — done** (p116–p118) via the new EasyEDA source in `components.sh`
  (`data/easyeda_parts.py`); it also filled Testbild headphone (p10: `THT`).
- **`odeliy/schema-cave` — done** (p126–p170): 45 schematic-only modules; `schematic?` and
  `link` point to each PDF. Components only for Loafers (footprints printed) and Kick VCD+
  V1_THT / V2_SMD (file names). Juno-106 voice chip flagged: may not be a eurorack module.

## Set aside for a later pass

Bucket `DEFERRED` in `data/triage.tsv` — excluded from the bulk run, not forgotten.

- **`suessspeise/sdiy`** (user, 2026-09-25) — ~40 strip/protoboard layouts of *other
  people's* designs. Each row needs the original designer's lineage
  (`<designer> + suessspeise`, `(modified)`), `layout = protoboard`/`stripboard`, and a
  dedupe against existing rows: the curated Skull & Circuits VCF-1 row already cites this
  repo, and several layouts may be alt. versions of designs already in the table.
- **`Syntonie/documentation`** (user, 2026-09-25) — primarily video modules, so mostly out
  under the video rule. Set aside rather than dropped: a later pass would pick out any
  non-video audio modules among its ~35 product folders.
- **`golkit1/Stripboard-Layouts`** (user, 2026-09-25) — an entire repo of stripboard layouts
  drawn from other people's schematics. Same work as sdiy: lineage per layout, dedupe.

## Decided

- **monome Ansible: `runes.brd` is part of Ansible** (user, 2026-09-26), not a separate module.
  One row (p13), both boards counted together; `notes` names the runes board.

- **`schematic?` holds a link to the schematic file** when one exists as a standalone
  PDF/image (user, 2026-09-26); `x` only when it is implicit (inside EDA sources or a zip).
  Applied to the 13 pilot rows: 10 now link, Jinx / MiniDrumkit / Ansible stay `x`.
  Rule in `CLAUDE.md`, enforced by `generate.py`.

- **Brand names not found in the repo → use the GitHub owner** (2026-09-25), spelled
  exactly as on GitHub, and flagged in the audit follow-up so it can be upgraded later.
  Rule and guard are in `CLAUDE.md` / `generate.py`. Applied to the pilot: 6 rows flagged;
  `508 loop detected` and `Testbild synth` (prettified handles) corrected. Su Su keeps
  `Voxmachina` because the curated CSV rows for the same repo supply it.
- **Jinx and Crimps are separate entries** — Jinx keeps its own row alongside the curated
  Crimps row; do not merge them at dedupe.
- **Castor & Pollux is `SMD`** — verified by the user.
- **`bpcmusic/TXb` is IN** (user): an i2c expander module for Teletype, not a power bus
  board — so it is not part of the bus-board question.
- **`BastianSPCTRL/COEUR` is IN; 1U tiles are in scope** (user), marked `1U` in `notes`.
  Its one PDF is a KiCad-exported schematic, so a schematic alone is enough for a row.
- **`kevinkewang/tiny_rack` is IN for its power module** (user: a power module, not just a
  bus board). All its design files are the power PCBs (v1 main + expansion; v2 core + 170/250
  expansions); the 3D-printed case is out.
- **Cases are listed in `cases.md`** (user) — URLs only; 15 found across the star list.
  Left out as not-cases: standalone-device enclosures (Syntonie, Kastle 2, quadtec101, a MIDI
  box and a MIDI keyboard), tinrs' CaseBuilder tool, and two case accessories (AfterLaterAudio
  heatsink covers, Mystic Circuits "Case Upgrade Kit").
- **`shannon-greenlight/Melper` is IN** (user): a PSU.
- **Case/panel fabrication software is listed in `cases.md`** (user): EuroPanelMaker,
  EuroRailMaker, tinrs' CaseBuilder / FrameBuilder / Panelizer, and eurorack-blocks'
  generators (borderline — it is a whole code-to-hardware framework).
- **Bus boards are IN** (user) — `butchwarns/Eurorack_Bus_Board` is a passive bus board.
- **`newdigate/teensy-eurorack` is IN** (user): a proper eurorack module, typed
  `audio platform (Teensy 4.1)` (user).
- **Forge series: one row per firmware app** (user), notes citing `ForgeSeries-Hardware`.
  The per-module firmware repos the hardware README links (DQ, SCP, GEN) no longer exist; all
  apps now live in `VoltageFoundryMod/ForgeSeries` — ClockForge, NoteForge, GravityForge,
  ForgeView, ChaosForge, WeaveForge — plus Forge Expander 1 (hardware). `ForgeSeries` and
  `ForgeSeries-Hardware` were added to the inventory as `user-added` (not in the star list).
  ClockForge links to the current `ForgeSeries` `apps/clk` (user); the starred, archived
  `ForgeSeries-CLK` is OUT as covered.
- **`spherical-sound-society/vortex-generator` is IN** (user): schematic
  `Schematics_VortexGen_Rev2.02.pdf`. `License` must say the hardware is closed source per
  the README; proposed `open source, no licence named (firmware) / closed source (hardware,
  per README)`. Layout `commercially available` (Tindie kits). Rev 3.0 SMD has no schematic.
- **`westlicht/performer` is OUT; `performer-hardware`'s notes link it** (user):
  `https://github.com/westlicht/performer`.
- **`ohmtech-rdi/eurorack-blocks` is OUT** (user): a framework, not modules.
- **Tall Dog Electronics modules are IN** (user): uBraids SE, uClouds SE, uRings SE, uPlaits SE
  (after Mutable Instruments) and uo_C SE (after Ornament & Crime by Patrick Dowling,
  mxmxmx and Tim Churches — three designers, so they go in `notes` and `creator` stays
  `Tall Dog Electronics`). They live in five `loglow/*_SE` repos linked from
  `loglow/Tall-Dog-Public` (now OUT as an index repo); all five added as `user-added`.
- **`retoid/Module-Panel-Templates` is listed in `cases.md`** (user); no module rows.
- **cob333 `Pico-Eurorack` and `PicoPro-Eurorack` get no rows** (user); the
  `rheslip/2HPico-Eurorack-Module-Hardware` row's notes link both. Both READMEs confirm they
  are firmware for Rich Heslip's 2HPico hardware.
- **Fihdi's modules are IN** (user): BIPO, DICE, SCULPT, SVF12, UNO, VCAR — six repos linked
  from `Fihdi/Eurorack` (now OUT as an index repo), added as `user-added`; MiniDrumkit was
  already in the list. VCAR is based on the Serge DUSG. SCULPT has design files only.
- **`samjkent/modular-mixer` is IN as one entry** (user): one mixer made of modular
  sub-modules. Its KiCad files are in two submodule repos, added as `user-added` for evidence
  only (no rows of their own). User-supplied info page (web.archive.org, not fetchable here).
- **`WiggisModular/mmc` is IN for its PSU** (user); the case stays in `cases.md`. Two PSU
  builds (`psu/eurorack1A`, `psu/eurorack1A_SMD`) → two rows.
- **Dev boards are IN** (user): `rob-scape/daisy-seed-breakout-boards` → two rows typed
  `dev board (Daisy Seed)`; gerbers + BOM only, no schematic.
- **`OmsInSerial/Eurorack` is OUT** (user): FM/FX Einheit are not truly open source — the
  repo holds firmware `.bin` files and one CSV, no design files.
- **The last six REVIEW repos are IN** (user, 2026-09-25): `Mental-Noise/Axon`, `Synapse`,
  `Thal` (EasyEDA JSON sources); `pixiemars/GMSNPure` (7 zipped KiCad snapshots + BOM PDFs,
  GMSN + pixiemars lineage, self-described incomplete); `erica-synths/diy-eurorack`
  (11 module zips, unopened — row count unknown until expanded); `odeliy/schema-cave`
  (45 schematic PDFs of retired/unreleased modules). Triage is complete.
- **Video-synth modules are OUT** (user). `MartijnVerhallen/Video-Documentation` → OUT;
  `diyelectromusic/sdemp_pcbs` loses its `PicoVGABreakout` board when expanded.
- **Build-doc repos: a module is included only if its schematic is in the repo** (user).
  `MartijnVerhallen/Audio-Documentation`: of 10 projects only Busboy 9000 and Datura Nebula
  have schematics (every PDF's text and page-sized images checked). Datura Nebula is OUT
  (user: standalone synth, not eurorack) and Busboy 9000 is OUT (user: a video synth
  module), so the whole repo is OUT.
- **`bummbummgarage.github.io` stays IN** for the bulk run (user: not too complicated).
  When enriching: mostly `layout = stripboard` (+ gerbers for the 6 modules that have them);
  lineage for derived designs — each is stated explicitly in the module's `index.md`
  (not a README; `extract.sh` now reads it). Expected credits, per the user — check the
  enrichment output against this list:
  Ken Stone (gate-to-trigger converter), Music Thing Modular (Chord Organ), Robin Mitchell
  (exponential converter), Bastl Instruments (filter — PROPUST), René Schmitz (envelope
  generator — Fastest Envelope in the West; VCF — Korg late MS20 filter), Jens Moller
  (mixer), richardc64 and SyntherJack (noise generator), shiftr (`vca-0.1` — "1 transistor
  passive VCA-ish thingy"), Kristian Blåsol (`vca-0.2` — "Vactrol VCA") and Look Mum No
  Computer (`envelope-generator-II-0.1` — "Simple DIY Envelope Generator"), Haraldswerk
  (VC mixer/VCA), Doepfer (PSU3). Blåsol and Look Mum No Computer are the same person: both rows
  read `Look Mum No Computer` (user, 2026-09-25), with the page's wording kept in the basis.
  Collapse case-only duplicate folders (`envelope-generator-II-0.1` = `…-ii-0.1`), but
  **not version numbers blindly**: `vca-0.1` and `vca-0.2` are different circuits with
  different credits. Only merge versions whose credits and circuit match. Drop the 3 cases
  and the folders with no design files.
- **Triage ruling: `SonicPotions/Penrose` → IN.** Schematic is off-GitHub (user-supplied:
  sonic-potions.com/public/PenroseQuantizerSchematic.pdf), not fetchable from here.
  Recorded in `data/triage.tsv`.
- **Workshop Computer creator is `Music Thing Modular`** (user: Tom Whitwell's company;
  the README only says "Music Thing").

- **TO-92 / TO-220 parts never decide the SMD/THT call** (user, 2026-09-26 03:37): any
  number of them beside SMD parts is still `SMD`; DIP/SIP ICs and the 5-passive limit are
  the only things that make `both`. Supersedes the same day's "transistors count toward
  the 5" ruling and the Precision Adder precedent. Rationale recorded in `CLAUDE.md`
  ("What the labels are for"): the labels describe the soldering a builder faces.
  Applied in detector v15 (basis shows `tht_to=N`). Effect on existing rows:
  Mental-Noise/Axon `both` → `SMD`; Ansible blank → `SMD` (Strong); Synapse stays `SMD`
  (an unclassified package that cannot cross the 5 limit no longer blanks the call);
  Precision Adder stays `both` (8 passives); **tiny_rack v2 is `both` on 6 passives only
  if its three `biti:C286227` (KK1/3/4) parts and the Mean Well DC-DC brick count as THT
  soldering — needs a part lookup / ruling.**

## Parts table - `data/part-observations.tsv` (design agreed with the user 2026-10-24; script `data/part_observations.py`)

Purpose: a record of every part each source states, so a BOM line that names no package can later be settled from
other boards that used the same part number (23 BOM rows are blank today for want of a package), and a first step
towards purchase links. Recorded per source, never merged at write time: sources for one board disagree (schematic vs
board, iBOM from an older revision, BOM spreadsheet vs footprint) and the disagreement is evidence.
- **One line per group of identical parts per source file**: parts are grouped only when every other field is identical,
  and `refs` lists every reference in full (`R1,R2,R3`, never ranges) - lossless, about 4.6x fewer lines than one per
  reference (measured on the 26-module sample scaled to 766 rows: 14k lines / 2.5 MB vs 65k / 10 MB; every query under
  1 s either way). A BOM line with a quantity but no references stays one line with that qty and blank `refs`.
- **Fields** (21): `row_id, repo, sha, source_type, source_file, board, refs, qty, value, footprint, mount, pads,
  manufacturer, mpn, lcsc, mouser, digikey, tayda, other_supplier, not_fitted, superseded`.
  `source_type` is recorded by the reader (kicad / eagle / easyeda-pcb / easyeda-sch / ibom / bom) - never inferred from
  the path (.html is iBOM or a table BOM, .json PCB or schematic). `mount` (smd / tht) and `pads` come only from
  pad-bearing sources; BOM lines leave them blank. A part number goes in a supplier column only when its field name
  names that supplier; an ambiguous field ('Part Number', 'PN', 'Order code') goes in `other_supplier` as `field:number`.
  `not_fitted` = dnp / not in BOM / board only. `superseded` marks older revisions (still evidence about a part number,
  not counted for the row). No URLs (built from repo + sha + path), no prices / stock / datasheets.
- **Derived, never typed**: `data/part-mounts.tsv` (part number -> smd / tht) from pad-bearing lines only; supplier
  numbers (LCSC, Mouser, Digi-Key, Tayda) may settle a mounting, bare MPNs are recorded but do not (TL072 is DIP and
  SOIC) until d rules; a number seen with both mountings is flagged, not resolved; one board counts once however many
  sources describe it. `data/known_parts.tsv` (hand rulings) overrides it. If the lookup ever feeds verdicts it is a
  detector input: version it and re-run BOM rows when it changes.
- Built 2026-10-24 (`data/part_observations.py`, `data/part_mounts.py`; documented in CLAUDE.md). Found while building:
  **the detector's `easyeda_parts.py` reads no designators from EasyEDA schematic JSON** (the label is `T~P~...` with the
  text in field 12; its patterns expect field 11 and at most 4 letters - 49 parts, 0 references on the USB-C PSU
  schematic), so its "multi-unit parts counted once" cannot work there and schematic-only EasyEDA rows may be
  over-counted. PCB JSON is read correctly. Detector change, not made: needs a version bump and a re-run (v27 candidate).
  Also found: **KiCad autosave copies are counted as boards** - p247 HEAR and p300 Exits pool `_autosave-nearness.kicad_pcb`
  into their tally (v27 candidate: treat `_autosave-*` like a backup copy).
- First full run 2026-10-24 (Docker, all 1,042 rows with a tree): 41,946 lines / 7.7 MB from 732 rows (127,225 parts:
  kicad 11,156 lines, kicad-sch 9,579, bom 8,712, eagle 6,922, ibom 4,411, easyeda-pcb 641, easyeda-sch 525); the rest
  have no part source in scope. 74 rows that share a folder and whose comp_basis names no files get no lines (bastlSchematics
  20, odeliy/schema-cave 42 ...): pooling gave each of them its neighbours' parts. p640 skipped: its EasyEDA zip is
  password-protected. part-mounts.tsv: 1,300 numbers with a mounting (LCSC 611, Digi-Key 154, Mouser 78, Tayda 4, MPN 453);
  12 conflicts, all real designer mismatches (NJM4556AV-TE1, an SMD op-amp, on a DIP socket footprint on p247; LCSC
  C25803 0603 resistor on one through-hole footprint). Numbers on lines with no pad source to join (mostly BOMs of
  multi-board rows) are kept in the observations but give no mounting.

- 2026-12-22 **BOMs generated from Eagle and EasyEDA files** (`data/derive_board_bom.py`, GitHub issue #14): 118 rows, 113 Eagle and 5 EasyEDA. p509
  and p922 have two lists; p509's warning has a remark written by hand (`SETTLED` in the script: its schematic is an older version, by upload date and
  firmware pins, which the script can't see). 12 lists end with wire pads: parts that are wired in; the detector ignores those too. bastlSchematics p937 p941 p942 p943 have only a schematic PDF, so no list. 30 of the 33
  rows whose designer's own list was linked that day still say `bom` = `-`: the value `linked` waits until the website can show it.

## Open questions from the rulings

Everything waiting on d, in two places (d, 2026-10-23). None of it blocks other work; only the rows that depend on
an answer wait. Real blockers go in "Blocking decisions" above.

**Module questions** live in `data/needs-ruling.tsv` (132 lines on 2026-12-21), one line per repo + folder - or, off
GitHub, host + path split from the line's own URL. Keys are copied from a source, never composed. Groups: Rebel / TiNRS /
allcolours (98 lines: prototype rule answers "row it"; X-vs-? marks await d's OK, review branch
`claude/review-rebel-erd-tinrs` holds the drafted rows), elektrophon content/old (27 legacy designs incl. 6 Fuzz pedal
clones), RebelTechnology VactrolMixer SMD board, and the five handwritten rows still open (3, 17, 18, 19, 25; archived in data/handwritten-origin.csv - 5 IN as p1146, 7 OUT, 2026-10-23).

**Policy questions** are listed here, one dated entry each: the question, where the evidence is, and which
needs-ruling.tsv lines wait on it. Remove an entry once d rules, recording the ruling where it applies.
- 2026-12-23 **Should panel files be saved on this Mac at all?** Not decided (d: 'i might want them purged. but i haven't decided yet'). It covers the private backup (temporary
  rule in issue #17) and the local file store. Until d decides: add no panel files to the backup and delete none. Measure from files already on disk; download a panel only
  when its size can't be found otherwise (d the same day: 'if the download is necessary, then download them'). `panel_photos.py` downloads what it doesn't find: use
  `--no-download` for comparisons and tests. On 2026-12-23 a comparison run without it fetched about 75 drawings nobody had asked for (about 38 MB, panels and others) into
  the file store; deleted the same day (d: 'lets delete them').
- 2026-12-28 **Panel width that only a text states**: should `Panel` say how wide a module is if there are no panel files, but the README or the
  build guide says it? Today, only panel files, their names and the module's name or folder count for such a module. Evidence: p05 MiniDrumkit
  (README: 30HP), p566 Eurorack MotorPot (build guide: 12HP), p1096 (3HP). The three modules have an entry with `open panel` in `for_developers`.
- 2026-12-28 **A word for boards made with DesignSpark PCB**: which word should `layout` have for them? p324 (EuroPi, through-hole) has two such
  board files, and `layout` is blank. Its README names the program. The module has an entry with `open layout` in `for_developers`.
- 2026-10-23 **Licence category** for terms that allow DIY builds but restrict selling or use (CC-NC, 'contact before
  retail', 'private use only', Skull & Circuits' 'public use needs permission'), and whether derivatives follow their
  original. Evidence: session licence-category; STATE.md 2026-10-23 entry on the table split; `nc-licensed-rows.xlsx`
  (uncommitted). Waiting on it: needs-ruling rows 18 and 19 (the modified VCF-1s; row 7 YuSynth noise was ruled OUT 2026-10-23); the Skull &
  Circuits VCF-1 exclusion is not recorded in the exclusion files until this is settled (needs-ruling line for
  handwritten row 17 since it left the CSV, 2026-10-24).
- 2026-10-23 **Layout vocabulary**: answered 2026-12-22 (perfboard = `protoboard`; a breadboard plan counts, drawn or a photo). Rule: CLAUDE.md, `layout`.
  The work it leaves (EuroPi's stripboard row, 22 layout cells) is in GitHub issue #2.
- 2026-10-24 **KiCad footprints that match no package pattern** - answered by detector v27 (CLAUDE.md, applied 2026-12-19); kept as the evidence. The KiCad path drops
  them silently. Measured over all 348 kicad rows (preview, nothing applied): a plain pad-type fallback (the v26 EasyEDA
  rule) moves 46 rows, mostly wrongly (custom pots, jacks, LEDs, trimmers, dev boards). Restricting it to circuit
  references with an iBOM-style panel-name filter moves 9: genuine p31, p107, p180, p181, p278; false p243 (hybrid
  smd+th footprints), p847 and p1111 (displays read as U parts); p918 is held by its hand note. Questions: (1) that
  strict fallback, or blank/Weak '[unclassified]'? (2) do DC-DC modules and a wire-lead tube (p31, p107, p278) count
  as a THT IC? (3) hybrid footprints? (4) components.sh drops a KiCad board whose matched parts are all panel (line
  173), so the v22 'panel hardware only -> THT' rule has fired for 0 KiCad rows and p95, p251, p69 say 'no .kicad_pcb'
  although one was fetched - fix? Evidence: side-session note kicad-unclassified-report.md; v26 re-run of all 893
  detector rows gave 0 changes. No needs-ruling lines wait on it.
  **Follow-up the same day**: the same check on the 265 rows decided by pads (EasyEDA, Eagle, iBOM) found EasyEDA and
  iBOM clean but about 19 Eagle verdicts wrong - panel parts whose names Eagle's panel list misses (faders, PJ_301 jacks,
  3386 trimmers, POWER_16 headers, buttons, switches, Teensy/Arduino boards, wire and touch pads), counted as THT parts.
  Worst: p315 RIP and p947 TrinketTrigger read SMD although their only 'SMD parts' are solder pads. Row list in the same
  note. Question: extend the Eagle panel list (and add a reference check, as iBOM has) as part of v27?
  **Corrections and additions (2026-10-24, later)**: (a) the existing ruling 'only DIP/SIP are THT ICs' (2026-09-26
  03:37-03:51, v17 entry below; CLAUDE.md 'What the labels are for') already answers question 2: a DC-DC module or a tube
  is not a THT IC, so p31, p107 and p278 stay SMD and the genuine KiCad moves are p180 and p181 only - unless d rules that
  a soldered-in converter adds meaningful THT soldering, the question left open since tiny_rack v2's Mean Well brick
  (2026-09-26 entry below); p903 asks the same. The Teensy in p197 / p401 is not DIP/SIP either (Eagle reads 'DIL' in its
  library name). (b) Proposed shape for v27 (parent session, from d's concern that simple rules became lists with
  carve-outs): ONE shared panel-part check - names plus reference designators (J, SW, S, RV, VR, LED, H, MH, TP, FID, JP,
  BAR, DS) - used by every path, instead of the separate KiCad PANEL, PANEL_BOM, E_PANEL, E2_PANEL and I_PANEL lists that
  drifted apart (the Eagle errors come from that drift; Eagle has no designator check). (c) Line-173 history: fc6e6e5
  (2026-09-25) drops a KiCad board with no counted parts so EasyEDA can decide (deliberate, Testbild headphone); b4f1d93
  (v13) also cleared the file list, so the basis reads 'no .kicad_pcb'; v22 runs after it. (d) The same name gap skews
  the panel=N count shown on the website: caseyjholmes ADSR (p236) counts 4 'panel parts' = 1 LED + 3 faceplate screw
  holes ('Screw'), missing its custom-library pots, jacks and power header (8 real), and counts its faceplate PCB
  ADSR-Panel.kicad_pcb as a second board. (e) Website bug, not a detector question: site/build.py board_parts_short()
  shows SMD as smd + smd_ic, but smd_ic is a sub-count of smd on every path, so SMD ICs are counted twice on the 390
  rows with smd_ic > 0 (p236: page says 37 SMD, board has 35). (f) Later: rerun_rows.py DET and generate.py
  CHANGED_PATHS list detector paths by hand (DET missed v22's gerber path until 2026-10-23); a generate.py check that
  refuses a detector-made row DET does not match would guard it.
  **Shared-classifier test (2026-10-24, later; prototype in the untracked .measure/x, report classifier-test-report.md)**:
  one classifier for every footprint source (KiCad reads pads like Eagle / iBOM / EasyEDA; one panel / not-a-part list
  with reference designators; only a package that says DIP/SIP is a THT IC). On 26 modules sampled across all six sources:
  no verdict got worse; p652, p94 (line 173) and p197 (Teensy) corrected; all 12 modules with two or more deciding
  sources now agree (3 did not). Known problem rows: 11 of 16 now right. The user, on p1111 (a 7-segment display with a U
  reference and a custom footprint): such a part would never decide SMD vs both in real life - so a through-hole part
  whose package does not say DIP/SIP counts as one THT part (toward the 5), never as a THT IC and never blocking; p1111
  and p31 then read SMD. Borderline left for d: p278 cheap-power-board has 3 DO-41 diodes, a fuse and an electrolytic
  (5) plus the TDK DC-DC brick = 6 -> both (SMD without the brick). Still open: p243 hybrid footprints (board both, its
  own iBOM THT).
  **v27 built and previewed (2026-10-24; applied 2026-12-19, entry below)**: classifier in `data/part_class.py`, wired into components.sh
  (CLAUDE.md 'Detector v27'). Full preview of all 901 detector rows in Docker (795 unpinned; --pin-all for the 90 sharing a
  folder, 16 whose recorded files lie outside their folder, and 10 recorded from a subset of their folder's boards - run
  unpinned, those pool variant boards, e.g. p866's three extra HAGIWO VCOs; zipped-EasyEDA rows p01, p630, p1131-p1136
  unpinned as at v26): **36 verdict changes**, list in the side-session note v27-preview-changes.txt. Groups: KiCad panel-only
  boards now decide (line 173) p95 SMD, p761 p69 p55 p251 p534 THT; Eagle drift fixed both->SMD p917 p272 p919 p197 p401
  p928 p302 p361 p426 p271 p362 p768 (+ KiCad p305); SMD->THT p315 p947 (only 'SMD' parts were wire/touch pads); both->THT
  p222 p862 (wire / test pads), p298 (RPi Pico castellated pads = dev board); pads reveal THT parts SMD->both p180 p181
  (Europi), p853 (6N138 in DIP-8), p183 waft and p278 (6 THT, one over the limit - see below); both->SMD p850 (SMDIP-8 read
  by its pads); p392 BOM->KiCad (SMD, Stated->Strong). Held by hand notes: p918, p930 (detector now says both).
  Fixed during the preview (each found by checking a change by hand): vias placed as footprints (p314: 130), 1-pad parts,
  SIL-n pin headers read as SIP chips (p381), displays in DIL packages (p306), 3-pin SIP regulators (p363), board-outline
  footprints, knobs / torx screws / BluePill on a front panel (p845), values naming jacks / pots on custom footprints (p1080
  'martin'), PTL20 faders (p1089), '3MMLED' (TINRS p914-916), Eagle FE08 / MA08 headers and PAK100 power headers (p853),
  'eurorack' matched in library names (p917's tantalums read as panel). The v27 code is committed but generate.py refuses
  every detector row until the preview is applied (DETECTOR_VERSION 27).
  **Correction and second round (2026-12-19)**: the line above and commit 26a4c14e6 imply every change was checked part by
  part; several had only been compared by totals. Opening those, then running the classifier over every board in
  part-observations.tsv, found more misreads: p173, p303, p304 stayed both because of pots / switches / headers with unusual
  names (SPDT-SUB, EVUF, 9MMPOT, bourns:91 / 308, Wuerth 613...); SIP resistor networks counted as chips (51 parts, no verdict
  moved); 'Through-Hole' / 'thermal_hole' in a name dropped the part as a hole (p179, p305); headers called JP1 / H1 dropped as
  non-parts (~570, panel count only); values like 'R-LED' or 'USBLC6' read as panel on a named package. All fixed;
  `data/part_class_test.py` holds 41 cases, one per misread - run it after any change to part_class.py and add to it.
  **New preview: 39 verdict changes** (the 36 + p173 p303 p304, all both->SMD), deciding parts opened for each; list in the
  side-session note v27-preview-changes.txt. p186 and p235 cannot be re-run: both repos are gone from
  GitHub (404, 2026-12-19; needs-ruling.tsv). Their saved parts (part-observations.tsv) give the same verdicts under v27, but
  generate.py will refuse their v26 stamps once v27 is applied. The work branch's new row p1146 is web-sourced, not v27's.
  p930 is NOT held by a ruling: rerun_rows.py reads its trailing '[Mod Matrix Mixer 2x4x2\.brd$]' file filter as a hand note.
  Under v27 it reads both (6 DIL08 chips + 2 SMD trimmers, pot:3223W) and moves with p580 / p648 - a 40th change.
  p918 Wobbler2 is blank on an agent's note (a4d5d041a) that its main board reads 0 parts; v27 reads that board: 123 SMD, and
  36 THT that are 30 diodes valued 'yellow' and 6 'R' valued '10kB' - LEDs and pots by value. Proposal: SMD, by hand note.
  Pinning for the re-run: --pin-all for rows sharing a folder, rows with files outside their folder and p851 p931 p1076
  p1086 p866 p898 p1055 p554 p912 p930; everything else unpinned, the zipped-EasyEDA rows p01 p630 p1131-p1136 included.
  **v27 APPLIED on branch claude/kicad-unclassified-56ca17 (user, 2026-12-19; not merged)**: all 901 detector rows re-run and
  stamped 27; 38 verdict changes in modules.tsv (37 in the CSV: p392 only moved Stated -> Strong); only components, comp_conf,
  comp_basis and detector_version changed. For whoever re-runs or merges:
  - *Pinned* (`rerun_rows.py --pin-all`, 108 rows): rows sharing repo + module_dir with another row; rows whose recorded files
    lie outside their folder (p329 p371 p431 p510 p511 p850 p1129 and the like); and p851 p931 p1076 p1086 p866 p898 p1055
    p554 p912 p930, recorded from some of their folder's boards - unpinned, those pool variant boards. *Unpinned* (793 rows):
    the rest, zipped-EasyEDA rows p01 p630 p1131-p1136 included (--pin-all cannot find `zip!member` names). Id lists:
    side-session notes v27-pinned-ids.txt / v27-unpinned-ids.txt.
  - `--apply` rewrites all of modules.tsv, so parallel runs overwrite each other. Each group ran on its own copy, mounted over
    data/modules.tsv in Docker, and the groups' rows were merged by id.
  - *Hand notes*, verdict kept against the detector: p243, p1085, p359 (THT) and p918 (SMD). Format ` - reason (v27 reads X; user
    DATE)` at the end of comp_basis: rerun_rows.py then reports HELD, and generate.py accepts the row only if X is what the
    recorded tally gives. p930's file filter moved from comp_basis to comp_pins.tsv; it now reads both.
  - *p186, p235* (repos gone from GitHub): run once with curl pointed at copies holding the same commit (Metamorphart/
    USB-C-Eurorack-PSU ec739e5, brianmacf/Eurorack_Bus_Board 8403155). Their rows and links are unchanged; where they should
    point is in needs-ruling.tsv, set aside by the user. A plain re-run reports FAILED for both and keeps them.
  - rerun_rows.py no longer takes the detector's own remarks ('; backup copy not counted ...') for hand notes; they doubled up.
- 2026-10-24 **v27 judgement calls (settled by the user 2026-12-19: SMD panel parts count, p278 and p183 read both - p183 since ruled SMD, 2026-12-22, issue #4 - p243 p1085
  p359 stay THT)**: (1) **SMD panel parts count as 'SMD
  present'** (v27 as built; v22 already refused THT for panel-only boards with SMD panel parts): moves p1085 THT->SMD (16
  hole-less SMD-pad jacks), p580 THT->both (SMD 2x5 power header), p648 THT->both (1 mm SMD JST), p359 THT->blank (pots with
  SMD back pads, gerbers show no paste); p282 (8 SMD LEDs beside a THT circuit) stays both because of it. (2) **p278**
  cheap-power-board: 3 DO-41 diodes + fuse + electrolytic + TDK DC-DC brick = 6 THT -> both (SMD without the brick); **p183**
  waft: 6 THT incl. a VL6180x sensor carrier -> both. (3) **p243 hybrid footprints** (smd+th pads read as SMD): THT -> both.
  Looked at again 2026-12-19, proposal: keep THT on three of these. p243 ILSE REV2's 42 resistors and 11 capacitors are
  'hybrid' footprints taking either an SMD or a through-hole part, so it can be built with no SMD tools; p1085 and p359 use
  ordinary jacks / pots on flat pads (NOHOLES, back_pad_mount), not SMD components. p580 and p648 have true SMD connectors.
- 2026-09-28 **CPL readiness grade as a table column** (CLAUDE.md, CPL section: 'whether the grade becomes a column is
  d's call'). Evidence: `data/cpl-rows.tsv`.
- 2026-10-23 **Reorganise STATE.md** so distinct things (status, rulings, the dated log, environment notes, open
  questions) are not mixed in one long file that is rarely read in full.

## Next steps (pilot phase — historical, done)

- **Finish the pilot sample before the bulk run.** 18 of the 31 sampled repos have no row.
  Most are legitimate, but no collection has been expanded yet, so the step most likely to
  go wrong at scale is still untested:

  | status | repos |
  |---|---|
  | **collections expanded 2026-09-26** (p37–p76, ≤10 modules each) | `BruteClaw/Analog-Synth` (5 SMD + 5 THT builds of ADSR/LFO/Noise/Notch/VCF), `spielhuus/elektrophon` (first 10 of `src/`), `Thorinair/Avalon-Harmonics` (first 10; CVMod8_V2 split into SMD + THT rows), `ltrooney/diy-synth` (3), `kevinkewang/tiny_rack` (PSU v1, v2), `AfterLaterAudio/Eurorack` (3), `jakplugg/Orgone-accumulator` (DIY 3.0) |
  | **written 2026-09-26** (p26–p36) | `bpcmusic/TXb`, `newdigate/teensy-eurorack`, `spherical-sound-society/vortex-generator`, `samjkent/modular-mixer` (one row), `WiggisModular/mmc` (2 PSU rows), `pingdynasty/Mix` (**4 modules**: Mix 01–04, one `hardware/` folder), `joranvg/test-3` |
  | correctly no row | OUT: `glitched0xff/Midi2euroPiW`, `mortonkopf/Teensy-eurorack-rotating-step-divider`, `DatanoiseTV/PicoADK-Eurorack-Module`, `VoltageFoundryMod/ForgeSeries-CLK` (covered by `ForgeSeries` apps/clk) |

  The user asked for collections to be capped at ~10 modules in the pilot. **Batch 1 (2026-09-26)
  finished all three:** Avalon's other 10 (11 rows, VU split SMD + THT), BruteClaw's other 17
  rows (Patch Bay one row for both folders), elektrophon's other 11 `src/` modules. Still
  **awaiting a user ruling**: BruteClaw's 29 `Unfinished Designs/`, elektrophon's ~34
  `content/old/` legacy folders, and whether elektrophon's `draft: True` modules (cp3, echo,
  funktion, kaos, threeler) stay in.

- **Lessons from the collections:** module text can live in `index.rmd` YAML front matter
  (elektrophon: title / subtitle / references / `draft`) — `extract.sh` now prints it as a
  `=== FRONT MATTER ===` section; beware copy-pasted front matter (resonanz, tiefpass, echo); one folder can hold two
  builds (Avalon CVMod8_V2: SMD + THT files side by side) — split by board file, never pool;
  DipTrace (`.dch` schematic, `.dip` PCB) is a design source too; a README can promise files
  the tree does not have (AfterLaterAudio Baker/Rainier: BOM only); a `.kicad_pcb` can be a
  51-byte LFS stub (ltrooney midi-to-cv v2).

- Expanding a collection now means one `owner/repo<TAB>module_dir` line per module into
  `data/components.sh` and `data/extract.sh`; both scope to that module only
  (`data/modulefiles.sh`). Verified on BruteClaw, Avalon-Harmonics and crimps.

- Then Phase 3 in batches: append to `data/modules.tsv`, run `data/generate.py`, commit per
  batch with its `data/` artifacts.

## Bulk run log (Opus, 2026-09-26)

- 05:40-06:18 Helsinki: main queue done with `data/cards.py` (review cards + drafts) and
  `data/commit_chunk.py` (decisions -> rows / skips / needs-ruling / deferred), ~66 chunks, each
  committed and pushed. Rows p171-p764 (594 new); 407 skips with reasons (`data/skips.tsv`);
  248 deferred (`data/deferred.tsv`, not a ruling - work left for Opus); 67 logged for d
  (`data/needs-ruling.tsv`, mostly the already-pending BruteClaw Unfinished / elektrophon old).
- Conventions used, all in the row data: lineage creators "<original> + <this version>"
  (HAGIWO, Mutable Instruments, Rene Schmitz, Music From Outer Space, Look Mum No Computer...);
  width/THT/SMD variants one row each with "See alt. version"; revisions -> newest folder row,
  older ones skipped as superseded; sub-boards in sibling folders pooled (`"pool"` decision);
  firmware-per-hardware rows (HAGIWO 009/030, 029/033; 4ms RCD/SCM).
- Forks: poetaster/sluisbrinkie (fork of niektb) and FuturePresentLabs/mia-eurorack (fork of
  pichenettes/eurorack) skipped as duplicates; caseyjholmes/ADSR = kraakenstuff/ADSR flagged.
  Mutable Instruments rows take their part counts from the mia fork's Eagle XML copies (the
  original .brd files are old binary Eagle) - stated in basis and follow-up.
- Deferred blocks for dedicated passes: ThisIsNotRocketScience/Eurorack-Modules (dev dump),
  RebelTechnology/RebelTechnology (prototypes, many not eurorack), microresearch/allcolours
  (no READMEs), GroundGrown/eurorack-modules (69 boards flat), DrJ3RK, Bastl legacy archive;
  plus ~70 single modules whose function is not stated in the text read so far.

- 06:18-07:10 Helsinki: deferred pass done - `data/deferred.tsv` is empty. Rows p765-p950.
  Every runlist `todo` row (194) now sits in `data/needs-ruling.tsv`, waiting on d. Most of them
  collapse to four questions, and one answer settles each whole group:
  TiNRS Development dump (52 folders), microresearch/allcolours (36), Rebel Technology
  prototypes (33 + VactrolMixer SMD board), plus the older BruteClaw Unfinished (31) and
  elektrophon old (34). Smaller rulings: Deftaudio CV/Gate Attenuator (3), vauxflores CascaMesa +
  XimeTron/Eyecillator format (existing rows p545-549, p864-865 carry a follow-up: the maker site
  says XimeTron is its own acrylic instrument and Eyecillator a standalone 9V synth), promesoft
  YuSynth trio, yorkmodular HP pair, L71 passive_dist, DrJ3RK schematic-only circuits.
- Bastl legacy archive: 27 rows from the per-module PDFs + Knit Rider Eagle files; Dude, Klik,
  60KNOBS, Kastle, softPop, bitRanger, OMSynth are standalone instruments (no rows).
- Forge: one row per firmware app under `VoltageFoundryMod/ForgeSeries/apps/*` (6 + Expander 1),
  part counts from ForgeSeries-Hardware MainPCB/ControlPCB SMD V3.1.
- Types where the repo says nothing come from maker/retailer page titles (cited with URL in
  `type_basis`) or, marked "inferred:", from schematic labels/ICs.
- Lesson: WebFetch works unattended for URLs that appeared in a WebSearch result (provenance);
  a guessed URL needs d's approval and times out. Search first, then fetch the surfaced URL.
- `commit_chunk.py`: a re-defer replaces the old reason; a `module_dir` override now also sets
  the row's folder link. Keys whose row lives at another module_dir get a skip line pointing to it.

- 2026-09-26 11:45 rulings from d (applied on main):
  - Castor & Pollux expander -> "mentioned as a note associated with the main module": note on p11,
    hardware/expander skipped.
  - elektrophon content/old -> checked for newer versions: old funktion, hall and phasenregelschleife
    (PLL VCO) have newer src/ versions (p55, p56, p47) and are skipped as superseded. src/animation,
    filter, klang, synthese, verzerrung, midi are write-up pages (index.rmd), not newer hardware, so their
    content/old folders stay open with the rest of content/old (d's IN/OUT still pending).
  - Deftaudio -> "include the ones explicitly labeled as eurorack modules. Exclude the ones that have
    custom enclosures. Otherwise, leave the remaining ones to be reviewed." Eurorack_* folders already
    rows; enclosure skips: MIDITeensy3.2, MIDITeensy4.1, MidiThru4, MidiKnob, TRS_DIN5_Adapter,
    Teensy_1U_MIDI_8x14; 9 bare-board ones moved from skips to needs-ruling (9V_Converter, Korg DDD card,
    MIDITeensy4.0, MIDI_RS232, MidiAnySync, MidiMerge2in5out, MidiThru10, MidiThru2in10out,
    MidiThruWithMerge2in10out) plus the 3 CV/Gate Attenuators stay there.
  - yorkmodular resonant-filters: only 2 of the 3 described filters are in the repo - BPF (p890,
    resonant-bp + 2hp-bpf-panel) and HPF (new row p1047, mfrhp + rhpf panel). No LP board.
  - Row id p1047 skips p951-p1046, which are used on branch claude/review-rebel-erd-tinrs.

- 2026-09-26 11:51 rulings from d (applied on main):
  - promesoft KicadJE_MoogVCF -> three separate modules: rows p1065-p1067 (Moog VCF, JH wavefolder,
    555 ADSR) at KicadJE_MoogVCF_1_revB, one row each; part counts blank (one shared board).
  - L71 Eurorack_passive_dist.brd -> row p1068.
  - L71's other repos checked (GitHub API, all 26): eurorack ones added as user-added inventory + triage
    rows: 0x01_max261, 0x02_env, 0x03_2ch_quantizer, 1LFO, 2xVCA, 3xCV, ADSR2, BleepDrum-Eurorack,
    Logic (3 modules), MS20VCF, PolivoksVCF, ToneControl, XOR, lofisampler -> rows p1048-p1064.
    Rule "if its labled as a prototype, then don't include it": no repo is labelled a prototype;
    0x02_env and 3xCV say "work in progress" (rows kept, noted); ADSR2 uses adsr_v3 (adsr2 has
    "known design bugs", adsr2_v2 "will likely not be prototyped"); ADSR1 triaged OUT ("Deprecated ...
    replaced by the ADSR2 module"). Not eurorack / not modules (not added): AI-toolkit,
    ComputerHacks, EagleLibraries, containers, dnsmasq-viewer, l71.github.io, slacker (fork),
    stm32test ("Simple test synth engine"), tiny_avr_synth ("AVR test synth/MIDI beeper code").
  - Row ids continue at p1047+ so they do not collide with p951-p1046 on claude/review-rebel-erd-tinrs.

- 2026-09-26 11:56 rulings from d (applied on main):
  - DrJ3RK schematic-only circuits -> "include the schematics as long as their Eurorack-format circuits":
    rows p1069-p1075 (555 AD Envelope, Gene Splicer, PicoSubMix, Lockhart folder on +/-12 V; G&T,
    PicoVCO, one-pole LPG with +12/-12 rails plus a +15 label, noted). Excluded as +/-15 V only:
    MicroState, Mike Sims style VCA. New-Without-PCB-Schematic/WorkingDesigns is an empty 1-byte file.
  - vauxflores: CascaMesa and XT-09 Gold Standard excluded (skips); GS kept (row p934). The XimeTron /
    Eyecillator question for p545-p549 and p864-p865 stays in needs-ruling.

- 2026-09-26 12:00 d: "Eyecillator is a standalone synth, as is XimeTron, so they get excluded" -> rows p545-p549 and p864-p865 removed (ids retired, not reused); Eyecillator and all XimeTron folders in skips.tsv.

- 2026-09-26 12:15–12:33 rulings from d (applied on main unless noted):
  - Fable's `claude/modulargrid-rulings` merged (fast-forward a61d3b9): ModularGrid rows p1076–p1088,
    `prototype` column (10th CSV column).
  - Closed hardware: OUT unless a schematic is provided; with a schematic -> the non-open-source table
    (`claude/diy-commercial` c631–c641: Mini PEG, Pip, Penrose, Coven LFO, 7 Bastl). 17 triage OUT
    reasons rewritten with what was checked.
  - +/-15V circuits: OUT unless explicitly marked eurorack-compatible (DrJ3RK MicroState, Mike Sims VCA).
  - Prototypes: IN, marked in the prototype column. BruteClaw Unfinished Designs: Comb Filter p1089 (X);
    the other 30 folders are empty KiCad templates -> skipped. GMSN Pure Quantiser p1090 (X).
  - Deftaudio: remaining 12 boards OUT (non-eurorack). Tindie store check: Eurorack Ammeter p1093,
    MIDI BLE 2x2 p1094 (repo re-pinned 4e6e8dc -> a5cfa31); Luma-mu excluded (no schematic).
  - Added (d "yes add"): apfaudio/eurorack-pmod R3.5 p1096 (user-added), kxmx_bluemchen p1095.
  - Stale records fixed: rob-scape Daisy breakouts were skipped despite "Dev boards are IN" -> rows
    p1091–p1092; four more dev-board skips moved to needs-ruling; YuSynth's 13 unchecked pages checked
    (no eurorack option); prose-only exclusions (L71 non-module repos, elektrophon src write-ups,
    yorkmodular's missing low-pass) now have skips.tsv lines; conditions marked RECHECK ALLOWED.
  - CLAUDE.md hard rule 5: check the exclusion records before researching; don't re-open without d.

- 2026-09-26 12:39–12:50 (d): COEUR_MAIN.pdf is a schematic the name filter missed -> swept every row
  whose schematic was blank/x: 250 PDFs in 129 rows checked (pdfinfo Creator, text, rendered pages);
  69 rows now link their schematic (37 Eeschema, 7 KiCad macOS prints, 17 EAGLE/DipTrace/scan by text,
  8 by rendered page incl. gridbugs' KiCad 8 cairo exports). cards.py now lists unrecognised PDFs as
  "OPEN THESE PDFs"; CLAUDE.md working habit added. Dev/test boards made for one module excluded
  (d 12:42): Addatone ARM_Dev_Board, Sol breakouts x2, tkilla64 bb_helpers + rp2040_proto.
- 2026-09-26 13:24-13:57 (d): compared d's EurorackDIY Google Sheet (468 modules,
  docs.google.com/spreadsheets/d/1_euLePT_JGcswPoR7y1R5pLqPjAuCXZ5gZfOj9JKtqM) with every table:
  `data/eurorackdiy-sheet-compare.tsv` (one status per sheet row; 222 already covered). The sheet's
  schematic_url column misses schematics printed inside BOM/build PDFs (d 13:34, 13:35), so NLC and
  Isaac Beers were checked at the source: `data/nlc-schematics.tsv` - 156 NLC build PDFs rendered
  (pdf.js in the browser pane), schematic page found in 150; none in 1U MulCho, DP Filter, WAMOD Mixer;
  PARTS / Mults / De-Escalate / Covfefe have no PDF. `data/beers-schematics.tsv` - all 26 Isaac Beers
  products link a schematic PDF (10 of them are not in the sheet). Added to diy-commercial.tsv at 14:36 (below).
  14:00-14:30: other absent vendors checked at the source -> `data/vendor-schematic-checks.tsv`.
  Schematics published: Neutral Labs Meg/Nermal/Nijel/Scrat, Synthrotek APC/DIRT/ECHO/Sequence 8 (+308,
  Quadrangle, Combine-OR, Either-OR, VCA not in the sheet), CCTV Filther, David Haillant all 4. None:
  WGD (85 pages), Zlob (53 photo build PDFs), Ginko (9 PDFs), Neutral Labs Luna/Scrooge/Elmyra 2, Synthrotek
  DS-M/MST x4/VCO, 4ms PEG + QCD Expander, CCTV Immutable x7/O&C/Nerve Center/Out/Simple Gates.
  Frequency Central not checked (Cloudflare bot check).
  14:30-14:50: Erica EDU manuals carry the full schematic after the assembly appendix (11 of the 12 sheet
  EDU modules + Hi-Hat/FM Drum/Snare/Drum Mixer; Noise/S&H manual is 1 page). Hack Modular's Drive folders
  hold schematic PDFs. HexInverter Jupiter Storm manual: none. Found open GitHub hardware while checking:
  terrabite3/Affine, dhaillant/simple-lfo (CC-BY-SA 4.0), Simple-VCO, simple-vca -> NEW REPO rows in the compare.
- 2026-09-26 14:36-14:55 (d): "add the commercial modules that have a schematic" -> `claude/diy-commercial` c642-c704
  (63 rows: Beers 26, Erica EDU 15, Synthrotek 9, Neutral Labs 4, Hack 2, 4ms 2, BMC024, Lunch Bus, Moffenzeef,
  Filther, DM77). d 14:39: Mechlab Industries Eurorack Schematics -> c705-c755 (51 rows, lineage in notes; d 14:42
  one subagent per page, evidence in data/mechlab/ on that branch). The 8 modules missed by module detection are
  p1097-p1104 here. Left over: the repos outside the star list are in GitHub issue #18, the commercial modules in #27. (Corrected
  2026-12-22: this said the compare file marks all added modules HAVE, but many still say MISSING; see #27.)
- 2026-09-26 15:03-15:25 (d): Dual VCA read `both` on smd=798 -> detector v20. Two faults: (1) SparkFun pin
  headers (`1X03`...) were counted as THT passives in Eagle; E2_PANEL now matches `:[0-9]+x[0-9]+`; (2) the
  DualVCA folder's 5 boards were pooled - `data/comp_pins.tsv` pins p596 to the Top+Bottom pair (git history:
  final design). Re-ran the 207 Eagle rows with `rerun_rows.py --basis=eagle --pin-all` (each row on the files it
  recorded; the unpinned re-run pooled flat folders - GroundGrown 71 files - and was rolled back). rerun_rows.py
  also fixed for records spanning lines and tabs inside quotes (p292's bom had been overwritten; repaired).
  Verdicts: both -> SMD for Dual VCA, Porter, Wizard, Genius (RebelTechnology), jhbruhn out, tiny_rack PSU v1;
  jhbruhn bus THT -> blank (headers only). d 14:57 via Fable 1458: p73 Baker / p75 Rainier creator
  `Mutable Instruments + Jim Mattheson + After Later Audio`.
- 2026-09-26 15:44 (d): iBOM HTML files were not counted as BOMs. Checked every HTML file in the repos of the
  476 `bom = -` rows by content (151 fetched: 132 iBOM, 7 other HTML BOM tables). 25 rows -> `bom = y`, files in
  `data/html-boms.tsv`: 16 inside the module folder (mzuelch x9, backtail mHz, chairaudio ILSE, MiniSNH, Vulcan DCO,
  tkilla64 bmult/vc-lfo, TINRS Set 9), 9 just outside it (BleepSound MS-20, backtail 6hp-psu/strg-m, and 6
  PierreIsCoding rows whose module_dir is the `pdfs/` subfolder - a moduledirs mis-split, so those rows' other
  fields were scoped too narrowly as well). cards.py now takes HTML in `bom/`/`ibom/` folders.
  -> done in v21 (next entry).
- 2026-09-26 15:48-16:30 (d): detector v21 - iBOM pads as a components source, HTML table BOMs via html2tsv.py,
  "switching diode" fix. Re-ran the 296 rows on BOM/no-source paths (recorded files + HTML). 37 blank rows now
  decided (THT 16, SMD 12, both 9: PierreIsCoding x9, tkilla64 x16, BurningForceKin x5, Vult x3, SourceryOne x2,
  yorkmodular yavcf), 10 BOM-decided rows moved to their iBOM with the same verdict, no verdict flipped; blanks
  346 -> 309. Of the 25 html-BOM rows only p675 (Single Attenuator: fader + jacks only) and the bus boards
  (Clacktronics Power Bus, jhbruhn bus) stay blank - nothing but panel hardware to count. Vorg is `both` on one
  SMD part (Q1 BCM857DS, SOT-457). Distortion and Wesp pinned to their V2 iBOMs (comp_pins.tsv).
- 2026-09-26 16:09-16:45 (d) Pass B start. Trial of 10 (data/passb-trial.tsv). d 16:15: count holes; d 16:23:
  verified no-SMD boards (incl. panel-only) are THT -> detector v22: panel-only footprint rows THT, gerber
  paste+drill source. Re-ran the blank rows: 17 decided, all THT (7 gerber, 7 Eagle, 3 iBOM panel-only), no
  flips; blanks 309 -> 292. Gerber notes left on 30 blank rows (26 no paste layer, 4 real SMD pads).
  Not done yet: .kicad_sch footprints (28 rows, 1 trial hit: p357 SMD), part-number lookup for the 23
  BOM-no-package rows, DrJ3RK's shared BOMs.txt (23 rows parse to 0 parts).
  16:41-16:46: .kicad_sch trial on 19 blank rows (data/passb-trial-sch.tsv): most designs were never laid out
  (empty .kicad_pcb, 40-85% of symbols without footprints). d approved the two full-coverage calls, set by hand:
  p357 Matrix Mixer SMD, p328 Electric Druid VCDO both. Not a detector source (too few hits).
- 2026-09-26 16:52-17:15 (d): two new CSV columns, Panel and photo (12 columns now). d chose: append after
  the existing columns, fill the curated rows too, one Panel column 'NHP · sources', HP stated or measured,
  photos = photos and renders. data/panel_photos.py over all 1001 rows + 18 GitHub-linked curated rows:
  panel files for 420 (HP measured 261, stated 41, 'HP ?' 118 incl. 2 conflicts: backtail 6hp-psu SVG canvas
  12HP vs name 6hp, tpcarlson pentanoise panel 4HP vs README 3hp), photos for 396 rows (~1,900 links).
  Known gap: panels/photos outside a module's folder are missed unless the folder is a generic subfolder
  (pcb, hardware, kicad...), where the parent is searched too.
- 2026-09-26 17:11 (d): build guides in their own column (13 columns). 81 rows: build-guide documents plus one
  folder link per series of build-step photos (Winterbloom kit photos, tpcarlson step photos, TELEX build maps,
  dSPLIT assembly shots); those photos left the photo column (1,899 -> 1,476 links). Filtered out on review:
  'assembled' folders (finished-module photos stay in photo), schematics in build folders, CMakeCache/how-to-order.
- 2026-09-26 19:55-21:00 (d): photos that were schematics / wrong (Bastl, Noodle Box Controls, LMNC, Betula,
  Polykit, Skis art, FatFs docs...). data/photo_check.py content check + name rules (repo named *schematic*,
  Controls, concept, calc, art cards, art/ and drivers/ folders; NOT_PHOTO now also matches top-level folders -
  releases/ images had slipped through). photo links 1,476 -> 1,001 (298 rows). 13 files on d's flagged rows
  excluded by hand (data/photo-excludes.tsv). Also restored the build-guide code in panel_photos.py: the 17:11
  commit carried the build-guide DATA but the script transfer had silently failed - the committed script was
  the pre-build-guide version. Pushed from the cloud worktree (the Mac was offline): repo/ needs a git pull.
- 2026-09-28 00:00 (d): "if the *.kicad_pcb file is <100 bytes, it's safe to assume that the PCB file does not
  actually exist." data/kicad_stubs.sh measured all 1,177 .kicad_pcb in the trees (HTTP HEAD at the pinned SHA):
  75 are 50/51/78-byte empty KiCad boards in 16 repos (BruteClaw 31, gridbugs/briefcase-synth 13, elektrophon 9,
  Schreibmaschine-Berlin 7, ...). Listed in data/kicad-stubs.tsv and removed from data/trees, so every script
  sees them as absent; clone_all.sh runs the check on new trees. Detector v23 names them in the basis
  ("N .kicad_pcb under 100 bytes treated as absent"). 29 rows had one in scope: 24 re-run, 0 verdicts changed;
  no module folder or panel value changed; no row lost its last hardware file (all keep a schematic). One CSV
  value changed: p68 ltrooney MIDI to CV Converter layout `kicad` -> blank (its only board was a stub).
- 2026-09-28 00:40-01:02 (d): rows whose only .kicad_pcb in scope is a panel are fine as recorded - leave
  them: p52 elektrophon Digital (layout `kicad`, only panel/panel.kicad_pcb). Small .kicad_pcb files are often
  panels, not empty boards.
- 2026-09-28 01:03 (d): `layout` describes the circuit board; a panel's format belongs in the Panel column.
  p10 Krach HP layout `kicad + easyEDA` -> `easyEDA + gerbers` (board: design files/circuit_pcb_easyeda.json,
  gerbers/circuit_pcb.zip; panel.kicad_pcb stays in Panel: `3HP · kicad + gerbers + svg`).
- 2026-09-28 01:21 (d): panel part count (website note 0045) PREPARED, NOT RUN - waiting on d's go.
  components.sh: PANEL_COUNT=1 appends " panel=N" to the tally on KiCad / EasyEDA / Eagle / iBOM rows (none on
  BOM or gerber rows). Recorded only - its own counter, never a verdict input (v22 panel-only rule still uses
  $pan). Heatsinks/known mechanical parts, slots, mounting holes, fiducials, logos, test points, net ties are
  not counted; headers, sockets and dev-board modules are. Default off: v23 output is byte-identical.
  Trial on 12 rows (all sources, pooled, panel-only): flag off = stored rows; flag on = only panel=N added,
  0 verdicts moved. The trial found two rerun_rows.py --pin-all bugs, fixed now (they would have hit v24):
  (1) pins matched name suffixes - "minion.kicad_pcb$" pulled midi_minion into p181 (SMD -> both); p895 same
  risk. Pins are now anchored "(^|/)name$". (2) rows pooling boards from sibling folders (p329 p371 p431 p510
  p511 p850) lost them on re-run (p511: 2 boards -> 1). Their out-of-folder files now go to components.sh as a
  4th input column; a file not found exactly once in the tree keeps the row and is reported (KEPT).
  rerun_rows.py TALLY now includes panel=N, so it is never kept as a hand note; commit_chunk.py pools panel=.
  ON d's GO: set PANEL_COUNT default to 1 (or run with it), DETECTOR_VERSION 24 in components.sh and
  generate.py, `python3 data/rerun_rows.py --pin-all` (preview: 0 verdict changes expected), then --apply,
  generate, check only comp_basis moved, push, tell the website session.
- 2026-09-28 01:28 (d): kstammits is Karltron. p267 Shady creator `Mutable Instruments + kstammits` ->
  `Mutable Instruments + Karltron` (creator_basis user:), matching the curated Crimps row and p02 Jinx.
  karltron.com/synthesizers lists 21 modules; only Crimps and Shady are open source (both already rowed); the
  other 19 (AD/AR, Clock, spVCF, TM2, uVCO, ...) link no design files -> nothing to add. [Corrected 01:31-01:37
  below: they do link build guides and iBOMs.]
- 2026-09-28 01:31-01:37 (d): karltron.com module pages checked in the browser pane (site approved by d). 17 modules
  link build-guide PDFs (24 files, all 1 page, BOM tables only - no images, no schematic) and most an iBOM
  (layout + footprints, no schematic); embedded images are photos/renders, except uvco_expo.png = a PARTIAL
  schematic (uVCO tuning/expo section only). Build-doc rule applies (PCBs are bought): no schematic -> no row.
  d 01:37: "do not include it since theres no full schematic" - a partial schematic does not qualify.
  No Karltron rows added; the web-source path (approved by d 01:35) was not needed. kstammits/ArduinoEurorack
  (linked from TM2) is firmware only. Mult: no files; DCCV/DCCF: standalone USB controllers (OUT); BBH:
  breadboard helper. Lineage seen, if ever needed: Mixer -> CGS04, Saws -> 4069 VCO, TM2 -> Turing Machine,
  spVCF -> Steiner-Parker.
- 2026-09-28 02:20 (d): Coriolis 1U LPG / Mult / Mute (p459-p461) had no photo; their OSH Park board previews
  (1Utilities/1U_*/1u_*_oshpark_preview.png, one folder above the rows' hardware/ scope) added via
  data/photo-includes.tsv and the three rows' photo fields re-run through panel_photos.py.
- 2026-09-28 04:33-04:52 (d): CPL / SMT-assembly readiness audit, READ-ONLY (nothing in modules.tsv or the CSV).
  data/cpl_check.py grades one .kicad_pcb from its footprints (attr smd / board_only / exclude_from_pos_files,
  pad kinds, schematic link, reference, part-number properties); data/cpl_audit.py runs it over the boards each
  KiCad-footprint row counted -> data/cpl-audit.tsv. Grades: parts-lcsc (every SMD part has an LCSC number:
  JLCPCB as-is), parts-mpn (every SMD part has some part number - MPN or distributor SKU; Mouser does no
  assembly, d 04:51), cpl-ready, needs-cleanup (SMD pads but through-hole attr - dropped by an SMD-only
  position export; no schematic link; REF**/duplicate refs), no-smd. Panels skipped (d 04:37: never
  populated) by file name (panel, faceplate, frontplate, plate) or a parent folder ending in "panel".
  Result, 336 rows / 568 boards (99 panels): rows cpl-ready 164, no-smd 120, needs-cleanup 31, parts-lcsc 18,
  parts-mpn 2. Cleanup boards 39: 34 attr mismatches, 4 unlinked, 4 bad refs. 136 boards have back-side SMD
  (74 all on the back). Part numbers read from board files only - schematic / BOM lookup for the cpl-ready
  rows is the open next step, and where (if anywhere) the grade goes in the table is d's call.
- 2026-09-28 05:17 (d: "add it and re-run"): the audit now reads SHIPPED placement files (data/cpl_shipped.py):
  JLCPCB plugin CPL-*.csv, KiCad *-pos.csv / .pos (incl. KiCad 4), pick-and-place / centroid exports, EasyEDA
  UTF-16 CSVs, xlsx and old .xls; paired with a BOM in the same folder for LCSC / other part numbers. Shipped files
  decide where present (dchwebb Punck: board 85/96, shipped BOM 95/95), but only ADD evidence: a board part number
  still counts, coverage is judged over SMD parts only (all-parts exports list THT jacks/pots), each file is paired
  with its board (name/folder, else the board holding >= 90% of its references) and files for boards the row does
  not count (moduleur experimental/, ui/) are left out. Backup folders, panels and solder-stencil copies skipped.
  Staleness = placed references missing from the paired board: 3 rows, 1-5 refs each (Oscar, bonkulator,
  eurorack-pmod). Outputs: data/cpl-shipped.tsv (per row, shipped files), data/cpl-rows.tsv (final per-row grade).
  Rows: cpl-ready 126, no-smd 120, shipped-cpl 53, shipped-lcsc 28, needs-cleanup 24, parts-lcsc 7, shipped-mpn 3,
  parts-mpn 1 -> 35 rows LCSC-complete (JLCPCB as-is), 4 MPN-complete. Still read-only.
- 2026-09-28 05:48 (d): part-number source does not rank - LCSC, MPN and Mouser/Digi-Key SKUs are equal, since
  distributor parts can be consigned to JLCPCB or any assembler. parts-lcsc / parts-mpn merged into
  parts-identified; the source goes in cpl-rows.tsv `part_numbers` (LCSC / MPN/SKU / mixed). Re-run: rows
  cpl-ready 179, no-smd 120, parts-identified 39 (LCSC 35, MPN/SKU 3, mixed 1), needs-cleanup 24.
- 2026-09-28 06:26 (d: "check the updated BOM"): Dintree p489-p498 had no THT/SMD verdict - their BOMs are the
  *-parts.pdf Parts Lists (bom-links.tsv, 06:23) and the detector does not read PDFs. Hand count from each list's
  package column (pdftotext; panel parts excluded as usual; basis starts "PDF parts list, hand count" so rerun_rows
  never overwrites it): THT - D100, D102, D104, D105, D106, D107, D112; both - D101 (one 8-MSOP DAC on an adapter),
  D103 (Spin FV-1 28-SOIC on an adapter), DSupply (2x 8-SOIC + 2x DPAK beside 36 THT passives). Stated.
  Open: the detector could read PDF parts lists with a package column (Dintree-style) itself.
- 2026-09-28 06:39-06:41 (other session's reports): CPL audit fixes. Moduleur PSU (p535) was graded from an all-parts
  positions.csv as 33 SMD parts: its two boards share the name psu.kicad_pcb and were never read. Now same-named boards
  are all read, a reference no board describes is judged by the file's package column (a file without one is a
  pick list: its parts are SMD), and only real placements count as SMD (not fiducials / logos). TiNRS Switch (p1085)
  was credited with Ducktape's and Ardabil's files in the shared "Eurorack Set 2021" folder: in a shared folder a
  placement file counts only when its path names the module or its board file. PSU -> no-smd; Switch -> not checked
  (Eagle, no shipped file of its own). Moduleur VCO now judged on both boards (90/91 LCSC -> cpl-ready).
- 2026-09-28 06:38-07:00 (d: go; "don't count the stencil"; backups only when the current board is present):
  DETECTOR v24 applied to all 1,001 rows (828 re-run, 6 parallel slices on throwaway copies, compared before
  applying): 0 verdict changes, 594 rows gain panel=N, no other field touched. The first pass caught a v22 bug
  (iBOM/Eagle filter matched "HandSolder": ~20 iBOM rows would have lost most SMD parts; the one verdict change,
  Long busboard SMD->THT, came from it) - fixed before the final run. Count changes that remain, all intended:
  Addatone 157->78 SMD (stencil), Moduleur VCO 190->95 (KiCAD9-BACKUP copy), spink0 100->82 (main board counted
  twice), Fjol 243 kept (dated backup skipped), Stoicheia / 0x02 / MS20 VCF lose 1-3 pin headers (v20 rule, never
  applied to them). p918 held (hand note). Open: Moduleur Utils & Output (p540) pools 7 boards incl. an
  experimental/ variant and UI layout alternatives - panel=141 is inflated; needs d's call on which boards count.
- 2026-09-28 07:00 (d): Two Tone (p360) photo = twotone.jpg (photo-includes.tsv); d: the schematic "should link to
  rev2, which also includes a panel". Checked: rev2 is a PANEL revision only - rev2_panel_PCB's KiCad board holds jack
  holes, pads and graphics, its .sch has 0 components, its PDF/AI are panel art; rev2_panel_FPE has two Front Panel
  Express files. The circuit exists only in rev1_PCB (twotone.sch, 32 components), so `schematic?` stays `x` (rev1
  KiCad source) - told d. The rev2 panel files go in the Panel column: 3HP (measured 15.00 x 128.50 mm) · kicad +
  gerbers + ai + pdf + fpd. panel-includes.tsv gains an optional 4th column `id`: an entry with a row id reaches
  that row even outside its folder (without one: in-scope only, as before).
- 2026-09-28 07:04 (d): Super Synthesis photos from supersynthesis.com - 10 product renders for 9 rows (2OPFM, CHORUS x2,
  EG, SVFs, TVCA, VCAs, PHRSR, ROOM, SCANNER) via photo-includes.tsv (full cdn.shopify.com URLs, read from each
  product's Shopify .json and checked to load; browser pane, site approved once by d). The 3 Unreleased rows
  (OTAVCAs, S&H, PNGBL) are not on the shop - still no photo.
- 2026-09-28 07:16 (d): JLCPCB folders were overlooked by the CPL audit - Super Synthesis names its files
  <module>_REV5_JLCXY.csv / _JLCBOM.csv, neither matched the name rules (37 of 92 JLC-named data files across the
  trees). Added JLCXY/JLCCPL/JLCPOS, bare XY, POS-, JLCBOM, bom-jlc/ folders; archive/old/backup copies only when no
  current file; pick-list parts classed by the BOM's footprint column, else panel designators are not SMD.
  Result: all 12 Super Synthesis rows now checked - 2OPFM parts-identified (LCSC), the other 11 cpl-ready (their
  BOMs' "LCSC Part # (optional)" column is empty); 14 other rows up (HEAR, CTAG TBD, Super Sixteen SMT, 6 HAGIWO,
  CATs Eurosynth ...), none down; Moduleur Multiples x Attenuator -> unclassified (1 part, package unknown).
  Rows: parts-identified 57, cpl-ready 172, needs-cleanup 22, no-smd 121, unclassified 1.
- 2026-09-28 07:20 (d): Mutable Instruments (pichenettes/eurorack, 26 rows) BOMs are <Module>.xlsx in hardware_design/
  (Plaits.xlsx, Frames.xlsx ...; Shelves also ShelvesExpander.xlsx) - all 27 checked: Index/Qty/Description/Specs/
  Value/Package/Mouser/References. bom - -> y on all 26; bom-links.tsv + html-boms.tsv entries; detector v25 reads
  them. The THT/SMD verdicts had come from the fork FuturePresentLabs/mia-eurorack: 25 of 26 confirmed by MI's own
  BOMs (all SMD) and their basis now cites the own BOM. Edges differs - table `both` pools the fork's expander board
  (6 THT passives), Edges.xlsx (main board) reads SMD - left as is, in needs-ruling.tsv. Also done: bom = y for
  Dintree p489-p498 (the open item from the 06:23 entry above).
- 2026-09-28 07:25 (d): Benjolin (p268) `schematic?` linked schematic/pcb_b.pdf, a PCB plot -> schematic/schematic.pdf
  (Eagle export "benjolin.sch", 4 pages). Photo = the README's JPG (cloud.githubusercontent.com asset); the README's two
  PNGs are PCB renderings (d) and are not used.
- 2026-09-28 07:26 (d): Edges (p695) both -> SMD - "most reasonable to label it SMD": its own BOM (Edges.xlsx) is all
  SMD; the 6 THT passives came only from the fork's expander board. Removed from needs-ruling.tsv.
- 2026-09-28 07:27 (d): Benjolin (p268) License blank -> "CC BY-SA 3.0 (hardware)" from README.md "# License /
  Hardware: cc-by-sa-3.0" (no LICENSE file). Also: the bus drive on d's Mac is full (196/200 MB; repo-website 51M,
  repo-website-js 36M, repo 37M) - git there cannot write; repo/ is 1 commit behind until space is freed.
- 2026-09-28 07:39 (d): repo-website-js removed from the bus drive (59 MB free); repo/ reset to GitHub after the
  disk-full pull left a half-applied checkout (checked: identical to commit d8248b95), stale 04:33 lock files cleared.
- 2026-09-28 07:41 (d): panel HP measured from .ai files. 31 MI .ai panels measured three ways; widths agree
  wherever the artboard is not a larger sheet. 24 rows HP ? -> measured: 22 Mutable Instruments (Frames 18, Plaits 12,
  Clouds 18, Rings 14, Elements 34, Peaks 8, Kinks 4, Links 4, Tides 14 ...), TH-VCO1 10, zSUM-4 10. Veils, Shelves
  (several .ai of different widths) and Braids (A4 sheet) stay HP ?.
- 2026-09-28 07:48-07:50 (d): hallmar/Eurorack-Modules licences + Mouser carts. The repo-root README.md says "Hardware:
  cc-by-sa-3.0 / Software: CC BY-SA 4.0" (no word "license" in it - a grep for "licen" missed it; checked with d's
  pointer). Module READMEs sit one folder above the rows' hardware/ scope and were missed by the licence read; where
  they state more, they win: Polyg v2 and Tvinna Software MIT, Fjol CC BY-SA 4.0 both. Now: MFOS Mixer, Stereo EQ,
  Jump = CC BY-SA 3.0 (hardware) / CC BY-SA 4.0 (software); Polyg v2, Tvinna = CC BY-SA 3.0 (hardware) / MIT (software);
  Fjol = CC BY-SA 4.0 both. Mouser carts (README links) for Jump (parts for a pair), Polyg v2, Tvinna, Stereo EQ ->
  bom-links.tsv kind "Mouser cart", bom = y. A scan of all other blank-licence rows for a parent-folder README found
  one more: kevinkewang/tiny_rack p71 (v1/README.md cc-by-sa-3.0) - not yet applied, see below.
- 2026-09-28 07:51 (d: "why was this missed?"): two causes. (1) extract.sh read one README - the shallowest in the
  module's scope, falling back to the repo root only when the module had none - so a README one folder ABOVE a
  hardware/ scope (hallmar Jump/readme.md) or at the root beside a module README was never read. (2) The licence grep
  keyed on "licen[cs]e"; bare "Hardware: cc-by-sa-3.0" lines and badges were not caught. Also found: ~20 rows had
  licence text read but blanked as "not recognised" (CERN-OHL, Unlicense, CC in prose, multi-part LICENSE.md split
  past the extract). Fix: extract.sh now also prints every README above the module up to the root, nearest first,
  and the licence grep knows CC/GPL/MIT/CERN-OHL/TAPR/Solderpad/Apache/BSD/public domain and "Hardware:/Software:" lines.
  Re-scan of all 398 blank-licence GitHub rows, every README and LICENSE level from the module to the root: 53 filled,
  each license_basis quoting its line (nearest file wins: tiny_rack v1 CC BY-SA 3.0 vs root's v2 CC BY-NC-SA 3.0;
  AJH_2V_VCA's own CC BY-SA 4.0 over the root's "unless otherwise stated"). Repos: elektrophon (3, badge 3.0 image /
  4.0 link -> bare "CC BY-SA"), tiny_rack, AfterLaterAudio Popple, quadtec101, LinearPowerBoard, IPS2, BB8 (custom),
  moraydular, wntrblm Helium/Neptune/Speak to Me (LICENSE.md splits), Cs4System, Analog-Voice, Dintree (custom,
  non-commercial), 0HP_Modular (CC BY-NC 3.0 US; old basis "unclear - see card" had no surviving card),
  Eurorack_Bus_Board ("default licensed as proprietary"), Testbild headphone, teensy-cv, mohoyt x3, terminal_tedium,
  208 Timbre Workshop + Oscar (Unlicense), QPLFO (BSD, source code only), ctag-tbd, OAM Uncertainty, ondesModulaire,
  PierreIsCoding MasterClock, Pl0p GateOmatix. Left blank on purpose: PT2399 Delay / 2164 VCA ("License - none yet"),
  RIP, i2c2midi (only its libraries' licences). To needs-ruling: MVM006 LFO p199 and Skis p266 - the CC line credits
  the ORIGINAL design (Pittsburgh Modular / Bastl); is it this version's licence?
- 2026-09-28 08:07 (d): yes - those lines ARE the licence ("that's a mistake ... the license info is right here").
  p199 MVM006 LFO = CC BY 4.0, p266 Skis = CC BY-SA; removed from needs-ruling.tsv; rule in CLAUDE.md.
- 2026-09-28 08:17 (d): a second pass over the 343 still-blank rows (every README/LICENSE level) with licence-list
  terms the first pass lacked found only "open source" statements. Filled 16 rows with `open source, no licence named`
  (d: that value stays as is in the data): coriolis EurorackModules x7, AudioMorphology Europi x3 (with OSHWA UK000002),
  Emute uSEQ x2, Orgone DIY3.0_SMD (OSHW logo only), Cuisine_Hardware, LittleBen, i2c2midi. Not counted: EXI[S]T (says
  the RIP it adapts is open source), Pl0p (links a list), BurningForceKin ("Copyright note" lines), Clacktronics.
- 2026-09-28 08:24 (d): modules with "0HP" in the name (not 10HP / 20HP) are HP 0. panel_photos.py: a module folder
  matching `0HP` gives panel "0HP" (overrides measured/stated; no panel files exist for these). Applied to p512-p517
  (Mystic Circuits 0HP_Modular) and p1100-p1102 (diysynth 0HP STUFF) - panel was blank on all nine.
- 2026-09-28 08:38 (d): back-side SMD is no problem - "the back of the module can be treated as the top/front during
  assembly". My 05:57 website note ("when all are on the back, say so - assemblers price bottom-side placement
  separately") was wrong; corrected by mailbox note 0840. Grades never used back_side; only display text changes.
  cpl-audit.tsv: 135 boards have back-side SMD - 74 all on the back, 61 on both sides.
  08:41 (d): SMD on both sides needs no special treatment either, for now - no flag, no site mention.
- 2026-09-28 09:06 (d): ADSR (4HP) p1098 "should be marked as 4HP - its in the name". panel_photos.py: with no panel
  files, ONE HP value in the module name (else the module folder path) gives a bare "NHP" (generate.py accepts
  `^\d{1,3}HP$`). Applied to all 14 blank-panel rows it covers: p150 4HP, p151 6HP, p198 2HP, p359 2HP, p392 2HP,
  p393 4HP, p429/p430 2HP (folder also says 14HP - the name's 2HP decides), p530 2HP (folder "Pico 2HP_Audio"),
  p844 12HP, p875 2HP, p890/p1047 2HP, p1098 4HP.
- 2026-09-28 09:08 (d): ADSR (4HP) p1098 notes = "based on the YuSynth / Jonathan Jacky ADSR" (README "Based on the
  ADSR from YUSYNTH/Jonathan Jacky"). creator stays Sebastian Jazura (d: "belongs in its note"). The other diysynth
  READMEs state no design lineage (only chips: CEM3320, CEM3340, Electric Druid STOMPLFO).
  09:10 (d: "do it the normal way"): creator `YuSynth + Sebastian Jazura`, name `ADSR (4HP) (modified)`; the note
  stays (it is the only place Jonathan Jacky is named - like p48's "based on Ken Stone CGS75 design").
- 2026-09-28 09:49 (d "yes", relayed by the website session's 0955 note; mailbox 0930/0950/0955 read): panel folders
  that skips.tsv sets aside as "part of / covered by / pooled into" a row now count for that row. New
  data/skip_panels.py resolves each such skips.tsv line to its row id(s) -> data/skip-panels.tsv (83 lines, 0 unresolved;
  superseded / backup / older / excluded lines never count; "both Super Sixteen rows" -> p510,p511; BYOM panels -> the
  row folder beside them). panel_photos.py adds their panel-named files (sub-board folders add nothing). Re-ran the 58
  rows concerned, applied only panel/panel_basis: 32 changed, every change from a skipped-folder file - e.g. Powerline
  USB-C 3HP, Miasma 20HP, Cheep4 8HP, S3GTA 14HP, g081_audio 6HP, DOTS 6HP, SUPRA 10HP, 2600ish 10HP, LEET 6HP, Neptune
  12HP, Speak to Me 6HP, uSEQ 8HP, O_C T4.1 14HP, coriolis 1U x3, Super Sixteen x2 20HP, BYOM x10; Gliss and CTAG TBD
  get their panel files but "HP ?" (no measurable outline). Sluisbrinkie front_pcb / frontpcb folders are populated
  boards, not panels - nothing added. Photo rule from the 0930 note NOT applied (d has not ruled).
- 2026-09-28 10:41 (d): website "Board parts" - show BOM-derived tallies (comp_conf Stated, 89 rows) labelled as from
  the BOM; Weak/Deferred rows with a tally (57) get an accurate reason instead of "no board file or machine-readable
  BOM in scope" (burst p175 prompted it). Site-side only; mailbox note 1045. No data change.
- 2026-09-28 18:47 (d; mailbox 1000/1050 read): photo rule part 1 applied (d's 09:49 "yes"). panel_photos.py: a build-step
  image whose name contains finished / finish / complete(d) / done / final / assembled also goes in `photo` (stays in
  the build folder). d 18:47 chose the literal reading: stage shots (Neptune tacking-done / soldering-done, Bass Buddy
  smt_done / th_comp_side_done) count too. Re-ran the 80 rows with a build guide; only photos changed, on 8 rows:
  p11, p407, p408, p729, p748, p751, p756, p760 (+19 photos). Neptune 19-hardware-done.webp was dropped by the content
  check. p406 Helium unchanged (its photo-includes order is kept: hand additions now stay first even when a rule also
  finds them). Part 2 (unnumbered images embedded by a build document) still unruled.
- 2026-09-28 19:01 (d: "yes this is good to do, run it"; 19:02 "test the kicad run on a small sample before doing the
  whole repo"): BOMs generated from the schematic - data/derive_bom.py -> data/derived-boms/<id>.tsv, bom-links kind
  "generated from schematic". Elektrophon done: the 15 bom=y rows without a BOM.md (p48-p51, p54, p56, p106-p109,
  p111-p115), each from the schematics its index.rmd names (main, + mount on 10). Validated on the 3 rows that ship
  BOM.md (4046, echo, resonanz: identical parts; only 4046's older value spellings differ) - those 3 keep their own
  BOM, no derived file. elektrophon.org no longer resolves, so these are the only BOMs builders can get. `bom` column
  unchanged. Open: AMYboard p912 and TiNRS Wobbler/Edgecutter/BigBus p915-p917 are bom=y with no BOM file (asked d);
  TiNRS Tuesday p914's BOM is "Production/TINRS - Tuesday (third batch).csv" (Eagle export, name misses the rule).
- 2026-09-28 19:13 (d: sample "look good to go"): the other 85 KiCad rows with no BOM file got generated BOMs (6 chunks,
  4fe6105d..5045145b). Candidates = bom != y, no bom-links line, comp_basis from KiCad footprints, and a schematic with the
  same stem beside each counted board (skip-panels folders searched too): 85; 6 KiCad rows have no schematic beside the
  board. Checked all 100 against their .kicad_pcb: 88 match; 12 disagree (p11, p48, p219, p341, p393, p408, p463, p486,
  p772, p895, p1078, p1080 - p1078/p1080 reference sub-sheets never committed; p48/p486 only renamed refs). d (asked
  ~19:20): "include links to view both versions. add a warning too" -> <id>-board.tsv + kind "generated from board", both
  lines prefixed WARNING. Designer fields on symbols kept as they are (incl. stale price/stock). Sample preview branch
  derived-bom-samples (e835e047) is not for merging.
- 2026-09-28 21:45 (d: "write it in"; asked 21:33 whether design files state licences): scanned the 3,333 KiCad / Eagle /
  EasyEDA files of the 220 blank-licence rows that have any (107 blank rows have none). 36 rows state a licence in
  designer-placed text -> license filled, basis quotes the file: elektrophon x18 CC BY 4.0; MMImodular x7 + L71 x7 + p08
  Links CC BY-SA; p349 EuroScope, p623 Envelope Follower Rev4 CC BY-SA 4.0; p179 Kompari CERN-OHL-S (no version);
  p524 analog logic GPL v3. 184 rows with design files state none. data/design_licence_scan.py, data/design-licences.tsv.
- 2026-09-28 21:58 (d): shop / community / video links in READMEs -> NEW side table data/readme-links.tsv (not in the CSV;
  d may merge parts later). data/readme_links.py over 847 READMEs (every README / index.md in a row's scope plus those in
  the folders above it up to the repo root; README list built by the script itself (--list-readmes), `ids` = rows each README covers).
  First run 595 links. d 22:20: dropped Amazon, Intellijel, Raspberry Pi, Adafruit, obdev, TI, ST, Xiaomi, PJRC (not forum), SparkFun, Hosa; 11 maker shops -> shop; possible-shop renamed shop-?; YouTube hosts -> "YouTube". Now 507 links: shop 136, shop-? 20, parts 63
  (Mouser, Thonk jacks/pots ...), video 231, community 49 (ModularGrid, ModWiggler), fab 8 (OSH Park / PCBWay shares).
  Each line keeps the paragraph around the link (context) and the line above it when the paragraph is only the link.
- 2026-09-28 22:20-23:03 (d): readme-links refinement rounds, applied to the code AND to the table in place (no re-run yet;
  d will regenerate once refining is done): hosts dropped, maker shops -> shop, possible-shop -> shop-?, host names merged
  (YouTube, modulargrid, modwiggler, mouser, ebay, aliexpress), bare shop home pages out, readme_links.py builds its own
  README list (jobs file removed). 23:03: Workshop Computer (p12) README links all replaced by d's 4 links in
  data/readme-links-add.tsv (video, musicthing.co.uk page, Google doc, Discord; new kinds "site" / "docs"). 459 links.
  p12 photo = https://www.musicthing.co.uk/images/WorkshopComputer-cards-600.png (photo-includes.tsv, d 23:03); it had none.
- 2026-09-28 23:06 (d): Tindie STORE links -> the row's own product where one could be found. Store pages could not be
  read (tindie.com unreachable from the bus; WebFetch got no product links, 502s, and a rate limit on tswts), so products
  were found by web search on Tindie titles -> data/tindie-products.tsv (id, store_url, product_url, tindie_title, match):
  20 rows (Mental Noise x3, Deftaudio x9, Sourcery Grenar, jc2046 Vortex Generator, sluisbrinkie Toepler+ / Edison /
  Kepler / Andes x3 - Andes ambiguous, one product for three rows; EuroRPi and USB Power "probable"). readme_links.py
  splits the store line per row (tindie_products()). No product found: tswts x6, poetaster Noodle, Deftaudio Merge /
  Compute / Ammeter / BLE, sluisbrinkie PSU / Herford / Kirchhoff / MMM / Braun / DIVN / Shannon / Muller. 474 links.
- 2026-09-28 23:18 (d: "add a line for https://github.com/poetaster/frame ... i think we missed it initially"): not in the
  inventory or any exclusion list. Added as user-added (inventory, triage IN, runlist, tree, components-out, extract) and
  written through cards.py / commit_chunk.py -> p1105 "Frame (modified)", creator "Paul Demarinis + poetaster" (README:
  "based on Gamelan Resonators as introduced by Paul Demarinis"; notes name NLC Tinkle), fritzing + gerbers, GPL v3,
  components blank (BOM names no packages - same as Portcullis p296). Its Tindie product is in readme-links-add.tsv.
- 2026-09-28 23:23 (d): same treatment for poetaster/marvelousMI -> p1106 Marvelous (the eurorack version; README: "The
  'marvelous' version is a eurorack version"; marvelous-desktop folders -> skips.tsv, desktop PCB photo -> photo-excludes;
  schematic x: the only schematic image is the desktop one) and poetaster/therack -> p1107 The Rack (4HP PLL octave fuzz /
  clock div-mult). Candelabra already p295. poetaster.org/eurorack/ (read in the in-app browser; WebFetch loops on its
  redirects) lists 6 modules = p1106, p06 Noodle, p296, p295, p1105, p1107: its photos (11, all checked 200 image/jpeg) are
  first in each row's photo list via photo-includes.tsv; its pages, audio/video demos, 3 more Tindie products and the
  Portcullis Etsy listing -> readme-links-add.tsv (new kind "audio"). Tindie gallery images not used: signed resize URLs;
  poetaster.org hosts the same photos. Tindie states HP (Frame 8HP, Marvelous 8HP, Candelabra 4HP) - NOT applied: not repo
  evidence and those rows have no panel files.
- 2026-09-28 23:30-23:47 (d): readme-links: one line per (ids, url) (20 duplicates out); parts links dropped except carts;
  carts MOVED to data/bom-links.tsv by readme_links.py (sync_carts; its own tagged lines only): 13 new lines - 7 Mouser
  (p27 x2, p232, p244, p248, p313, p885) + 6 Tayda (Free Modular p432 p433 p435 p436 p438 p770); the 4 hallmar Mouser carts
  were already there. bom = y set on p244, p248, p885 (the others already y). readme-links.tsv: 425 links.
- 2026-09-28 23:51-23:58 (d): readme_links.py run end to end = the hand-refined table exactly (+3 Marvelous README links).
  Smell-test preview: data/readme_links_preview.py (branch readme-links-preview). d 23:58: collection READMEs put every
  module's shop link on every module (Rebel Tech Mix 01-04, Erica Synths) -> narrow(): a shared-README link that names one
  of its rows (link text or last URL part, bracketed suffixes ignored) goes to that row only. 38 lines narrowed (Erica x12,
  Rebel Tech x4, Super Synthesis x7, Divergent Waves x8, Forge ModularGrid x6, HAGIWO 033 video); 13 then duplicated the
  module's own README link and were dropped. 414 links. Collection links naming no row still go to every row.
- 2026-09-29 00:01-00:04 (d): readme-links-drop.tsv (d's removals): p178 quant's ModularGrid links to Intellijel uScale /
  Sonic Potions Penrose; p252 HeadPho's Erica Synths EDU Output link (it is one of the designs under the README's
  "# Inspiration", not a shop for HeadPho). p252 notes = the README's inspiration list, by name (d: "should be noted
  somewhere in the notes section"). 411 links.
- 2026-09-29 00:06-00:13 (d): review of shop / community / video links that sit under Inspiration / References / Similar
  headings or point to another maker (80 candidates, 51 fine). d's rulings: O_C T4.1 "Commercial Products", AMYboard's
  tulip.computer and Salix's SynthCube link (with a note: it links the original version, p415) stay; dropped - Sequencer II's
  other sequencers, eurodev's Transient breadboard, AS3340's AI Synthesis (-> notes), Cornucopia's Micronova (-> notes),
  Octaviant's uFold II, 1 2 3's Ken Stone thread, Polykit VCO-1 (p299) References thread, Electric Druid chip pages (parts),
  Oneshot's Oak Reverb link; Oneshot's Tindie link corrected to /products/divergentwaves/oneshot/; the ladder-filter root
  README SynthCube line goes to p415 only. readme_links.py now ignores text inside HTML comments (Rowan's hidden Sycamore
  links; 7 bummbummgarage draft YouTube links). drop file gained a readme column and id "*"; fix file a note column.
  384 links. 00:17 (d): ondesModulaire's two ModularGrid rack views dropped too -> 382 links.
- 2026-09-26 15:25 (d): "Ornament & Crime" is the project, not a maker. p274 µo_C SE and p429-p431 O_C T4.1
  creator `Patrick Dowling + mxmxmx + Tim Churches + <porter>` (ornament-and-cri.me credit line); Mutable
  Instruments goes in notes only ("several apps reuse Mutable Instruments code"), not the creator (d: notes only).
- 2026-09-26 16:32 (d): BOM filename rule missed "bill of materials" spelled out. cards.py BOMF now also matches
  `bill[ _-]?of[ _-]?materials?` and singular `part list`; p323/p324 EuroPi bom `-` -> `y` (hardware/<variant>/bill_of_materials.md).
  Across data/trees only those 2 rows change. `Components*.pdf` (p03, p364, p367) left alone: likely placement drawings.

- 2026-09-28 00:08 (d): maker `odeliy` (GitHub owner fallback, 49 rows p126-p874) is **Noise Reap**; creator
  set to `Noise Reap`, creator_basis cites d.
- 2026-09-28 00:19 (d): maker `QuinnFreedman` (GitHub owner fallback, 11 rows p432-p438, p769-p772) is
  **Free Modular**; creator set to `Free Modular`, creator_basis cites d.
- 2026-09-28 00:49 (d): Free Modular Logic (p434) has a BOM - a table in `modules/Logic/docs/assembly_instructions.md`
  plus front/back iBOMs on files.freemodular.org linked from it; bom `-` -> `y`. New **`data/bom-links.tsv`** (id, url,
  kind, basis) records BOMs a filename rule cannot find (tables inside other documents, off-GitHub iBOMs linked from the
  repo); filled for the 10 Free Modular rows with assembly instructions (same evidence). The website reads it.
- 2026-09-28 00:57 (d): Free Modular Lights' faceplate drawing `modules/Lights/docs/images/lights.svg` is a panel file.
  New **`data/panel-includes.tsv`** (repo, file, basis) - d's hand additions of panel files the name rule cannot see;
  `panel_photos.py` adds them to a row's panel files (mirror of photo-excludes.tsv). p772 panel re-run with it:
  `2HP · kicad + svg` (HP still measured from the KiCad faceplate).
- 2026-09-28 00:59 (d): Biodata's `docs/images/biodata.svg` is its faceplate too. Same pattern checked across Free Modular:
  boost/drift/logic/quantizer.svg each measure as a 3U outline at the module's HP, so added with Biodata; p769, p770,
  p771, p434, p437 re-run through panel_photos.row() (HP unchanged, `+ svg`). The faceplate-named SVGs were already found.
- 2026-09-28 01:01 (d): "SVGs will often be panel designs" - `panel_photos.py`: an SVG in a module's scope that
  measures as a Eurorack panel outline (to_hp: 3U/1U height, whole-HP width) is a panel file whatever its name, unless
  its path says otherwise (VCV Rack `res/` panels, web assets, pcb, card, schematic, manual, diagram, annotation,
  logo, icon); the basis gains `| svg by panel outline: ...`. Targeted run over the 94 rows with unused SVGs in scope
  (`--no-content-check`; only panel/panel_basis applied, only where the rule added a file): 16 rows, 13 of them had no
  panel before (e.g. the Mechanics/<M> Front.svg collection, CV2Midi, Powerline USB-C 1U 11HP). Rejected on review
  and now excluded by path: Workshop Computer program cards + web asset, CTAG TBD and 6 Forge VCV panels, Noodle
  top_pcb plots. All 16 applied rows have their folder to themselves. CORRECTION (01:14): 14 other re-run rows
  would have changed, but NOT because their repos moved on - they share a folder with sibling rows (module_dir "."
  in Testbild-synth HAGIWO x2, microresearch/ERD, L71 small_projects / Logic / 2xVCA) and the targeted run passed
  no per-row hint, so each row pooled its siblings' panel files (e.g. L71 Logic's three panels -> "HP ?" on all).
  NOT applied. Shared-folder rows therefore have not had the SVG-outline rule applied; doing so needs the per-row
  board/module-name hint that panel_photos.row() takes as its 4th argument (commit_chunk.py passes none either). DONE 2026-12-23, see there.

- 2026-09-28 01:24 (d): maker `tkilla64` is **MeeBilt** (Tindie store tindie.com/stores/tkilla64); 22 rows p721-p742,
  lineage credits keep their original (`Roland + MeeBilt`, ...); creator_basis cites d.

- 2026-09-28 01:42 (d): Digital Sample and Hold (p576) front photo `Digital_Sample_And_Hold/IMAGES/front_image.jpg` -
  the row's scope (`Digital_Sample_And_Hold/PDFS`) misses the sibling IMAGES/ folder. New **`data/photo-includes.tsv`**
  (id, path, basis): d's hand additions of photos, keyed by row id so they may lie outside scope; `panel_photos.py`
  puts them first in the row's photos (mirror of photo-excludes.tsv). p576 photos re-run with it.
- 2026-09-28 01:45 (d): the other PierreIsCoding rows without photos. Their scope is a pdfs/ subfolder, so the
  sibling images/ folder was never looked at. CEM3340 VCO photo from d; the rest chosen by eye from a contact sheet
  of every candidate (front view first; wiring/PCB shots, scope traces left out) and added to photo-includes.tsv:
  p572 p573 p574 p577 p579 p580 p581 p582 p586 p588 p590. MS-20 VCF Clone (p584) and DrumPad (p592) have no images.
- 2026-09-28 01:47 (d): Powerline USB-C's `Powerline-USB-C.svg` is a schematic - the SVG-outline rule's first known
  false positive (it measured as 1U 11HP). New **`data/panel-excludes.tsv`** (repo, file, basis): d's hand exclusions
  of panel files, honoured by `panel_photos.py` (name rule and outline rule). p325 re-run: Panel blank again (as before
  the rule), photo = `3D-Powerline-USB-C.png` via photo-includes (the content check had dropped the render).
- 2026-09-28 01:49 (d): CV2Midi (p286) photo = the image its README embeds from Flickr. photo-includes.tsv entries may
  now be full URLs (panel_photos.py links them as given); photos otherwise stay /blob/ links in scope.
- 2026-10-08 (d): **star-list top-up** - the eurorack list grew 331 -> 351. 16 repos added (page 12; triage 12 IN,
  4 REVIEW: moffenzeef count/dialup/MITO have a schematic but no licence statement; fablabnk/CVADC is a CV-to-Pico ADC
  adapter for a lighting project) - d 04:16 ruled all 4 IN, CVADC as a utility board; Eurorack-Panel-Designer and Seed3-DevKit-Eurorack kept off by d (skips.tsv); 3
  poetaster repos already user-added. The 16 are in runlist.tsv as todo, not yet prefetched or rowed.
- 2026-10-08 04:13 (d): **triglav-modular/Voltage_Processor** is deleted from GitHub, but
  craftbeat/Buchla-257-Voltage_Processor mirrors it with the full history at the pinned HEAD 7013e64. d: links go to
  the mirror, the original's Wayback URL goes in notes. Mirror added as user-added -> p1108 Voltage Processor
  (Buchla + Triglav Modular: README title 'Triglav Modular Voltage Processor'); original's triage -> OUT (RECHECK
  ALLOWED if it returns), its needs-ruling line removed. Wayback holds the original's folder pages and main.zip
  (2023); web.archive.org is unreachable from the VM and the cloud container, and the browser pane asks per action.
- 2026-10-08 04:17 (d: 'run it'): the 16 top-up repos rowed -> p1109-p1124 (18 dirs: 16 rows, 2 skips - DaisyDelay's older
  two-board KiCad/ folder, ogham's board folder under the root row). Moffenzeef (8 rows, creator 'Moffenzeef Modular'):
  schematics are BMP/JPG images, all checked by eye; count/dialup/MITO licence 'CC BY-NC-SA' from the schematic title
  blocks (their READMEs say nothing); types for 1800 / 18214 / Deviant from moffenzeefmodular.com (read in the browser
  pane; WebFetch got 429); all 18 in-repo images were firmware-flashing tutorial shots -> photo-excludes.tsv, so no
  photos. Drumkid 2 rowed at pcb/dk2_07 (latest revision; the README of every dk2 folder still says 'DK Eurorack
  prototype' -> prototype ? at first; d 04:40: 'its not a prototype' -> blank). Ogham prototype X (README 'Status: prototype'); creator Keeos. CVADC's .kicad_pcb is a
  78-byte stub -> kicad-stubs.tsv, layout blank. 04:41 (d 'yes'): readme_links.py re-run (one new link: a GMO video); generated BOMs for the 4 KiCad rows with no BOM file -
  p1111 / p1121 / p1122 match their boards (no -board file), p1110 CVADC has no board to check; d's two triglavmodular.hu product
  pages (p1108, p313) in readme-links-add.tsv as kind site.
  Worked from a scratch clone in the VM home: the bus volume filled (3.8 MB free) after ~64 MB of schematic BMPs
  were downloaded into _to_delete/ and deleted - df did not give the space back. Never download images onto the bus.
- 2026-10-22 (d): **star-list top-up 2** - the eurorack list grew 351 -> 360 (pages 1-12, 30 each). Diffed against the
  inventory: 10 starred repos not in it. 2 are d's 2026-10-08 skips (Eurorack-Panel-Designer, Seed3-DevKit-Eurorack: unchanged).
  1 is a rename: belllabsynth/Slew-Limiter is now mbelllab/Slew-Limiter, same HEAD 8a54a53 - the inventory key stays
  belllabsynth/Slew-Limiter (renaming it would touch 12 files incl. the CSV's links; GitHub redirects the old URL).
  7 added (page 12, SHAs via ls-remote, trees in data/trees/): triage 6 IN, 1 OUT. Rulings (d 2026-10-22):
  finnglink/euro-solar IN with no design files (README parts list + .stl panel: 'so simple it doesn't need a schematic'
  - a one-repo ruling, not a rule; CLAUDE.md unchanged at d's word); finnglink/jaspers-qr OUT (QR mount + case, CAD on
  Onshape only; its case is Rackforge, already in cases.md); finnglink/expressor's main-pcb, jack-pcb and busboard (with
  the 10-to-3-pin adapter, its gerber zip named 'untested') are ONE module; finnglink/i2c2midi_w_backpack is derived from
  attowatt/i2c2midi (creator lineage + '(modified)' at rowing; MK1 vs MK2 still to settle). No case-accessories section
  in cases.md (d). Also starred now: Fihdi/BIPO, Fihdi/SVF12 and the 3 poetaster repos, already user-added - left as is.
  runlist.tsv regenerated: the 7 repos' 10 dirs are todo, not yet prefetched or rowed.
- 2026-10-22 (d: 'step 2'): top-up 2 rowed -> p1125-p1129 (10 dirs: 5 rows, 3 skips, 2 rulings). Evidence fetched by
  running components.sh / extract.sh directly: prefetch.sh's `split -n l/N` is GNU-only and fails on macOS.
  p1125 kilter (Rene Schmitz + catrax; 6HP measured), p1126 LIN (Panel blank: README title '4hp', description '6hp', no
  panel files), p1127 EURO-SOLAR (schematic and layout n/a; components blank - no footprint source; Panel 16HP · 3D via
  panel-includes.tsv, d's approval; 1U in notes), p1128 G.N.O.S.I.S. (creator Look Mum No Computer + Music Weasel: title
  block '© Fred Roessler / Music Weasel', README 'inspired by Look Mum No Computer's 2001 keyboard sequencer'; both src/
  PDFs are Eeschema schematics; 48HP measured; components blank - BOM names no package for 1 part), p1129 Expressor
  (creator Finn Glink from LICENSE; one row for main-pcb + jack-pcb + busboard per d, components from main-pcb's BOM;
  prototype ? on the adapter's 'untested' gerber name). Expressor's 3 hardware folders -> skips.tsv (part of p1129).
  i2c2midi_w_backpack MK1 / MK2 -> needs-ruling.tsv: both folders are byte-identical to attowatt/i2c2midi (blob hashes
  match); the fork changes only firmware. Build-step photos (README How To / Assembly) of euro-solar and expressor ->
  photo-excludes.tsv. readme_links.py re-run: 5 new links (2 PayPal tip links read shop-?, for d's review). No generated
  BOMs needed: every new KiCad row ships a BOM.
- 2026-10-22 (d): **i2c2midi_w_backpack IN** - 'include the i2c2midi because it changes the hardware in a small way: it adds
  a nRF52840'. -> p1130 'i2c2midi wireless teletype backpack (modified)' (attowatt + finnglink) at hardware/hardware-MK2;
  hardware-MK1 -> skips.tsv as superseded (as attowatt's own MK1). The repo's board files are attowatt's MK2 unchanged
  (Teensy), so components / layout / schematic describe that board; notes link attowatt's MK2 and name the nRF52840;
  prototype ? (roadmap 'get PCBs fabricated' unticked). Its two needs-ruling lines removed.
- 2026-10-22 (d): **retire the handwritten rows** - the 24 module rows the CSV started with are copied as frozen
  bytes by generate.py and are not in modules.tsv, so the website (built from modules.tsv) has never shown them.
  d: move them out of the loop, once each is covered exactly once by a generated row. Plan, NOT STARTED:
  (1) ingest the ~15 GitHub-backed ones normally (runlist status 'curated' today); (2) diff each against its
  handwritten row and bring d the differences (lineage, '(modified)' names, notes, the Crimps SMD ruling carry over
  with a 'user:' basis); (3) website-sourced rows for the off-GitHub ones (d: 'if they have linked websites outside of
  github, its ok to use that') - needs generate.py to accept a URL + date-checked instead of repo + SHA; (4) archive
  the handwritten rows (e.g. data/handwritten-origin.csv), switch generate.py over, reword CLAUDE.md rule 2.
  Rulings so far: NLC Squid Axon OUT ('I know it isn't open source'; already c145 in the commercial table);
  Skull & Circuits VCF-1 OUT -> commercial table c770 on claude/diy-commercial (terms forbid selling replicas, public
  use needs permission); Kinks needs no row of its own (p699, pichenettes/eurorack). Still to settle for the 5 other
  off-GitHub rows: none states a licence; Schmitz YASH and YuSynth noise may be +/-15 V designs.
- 2026-10-22 (d: 'start step 1'): **15 stand-ins for the GitHub-backed handwritten rows** -> p1131-p1145 in modules.tsv.
  New `data/handwritten-map.tsv` (hrow = the handwritten row's logical CSV row, id): generate.py keeps those ids OUT
  of the CSV (the handwritten originals stay, nothing appears twice) and lists them in a stand-ins section of
  enrichment-audit.md; the site (built from modules.tsv) will show them once merged. CSV unchanged, checked by diff.
  Judgement fields follow the handwritten rows (creator_basis 'user: handwritten CSV row N') except where the repo says
  more: Kra Pao -> 'Thomas White + Voxmachina' (README 'based on the original design from Thomas White, core design used
  with permission'), Leo Leo -> 'Serge + Voxmachina' (README 'based on the first original Serge Programmer'). 37 field
  differences in all, for d's review (mostly licences the repos state, schematic links where x was written, the six
  Voxmachina components THT -> blank, SampleHold SMD -> both). Repos added as user-added: m0xpd/sample-and-hold,
  thismatters/EurorackSampleHold, yorkmodular/opto3.5. Encore counted at its current boards only (PCBs/Faulty_v1 left
  out, filter); Flip pools main + control board (control folder -> skips.tsv). Not done: suessspeise's VCF-1 (modified)
  - a modified Skull & Circuits design in the DEFERRED suessspeise/sdiy repo - needs d's ruling.
  **macOS:** components.sh's xlsx/ods BOM path used `mktemp --suffix` (GNU-only); on macOS every spreadsheet BOM read
  as a failed fetch. Fixed with `mktemp -d` + a named file; output on Linux is unchanged, so detector_version stays 25.
- 2026-10-23 (d: Cha Cha's EasyEDA, gerbers, BOM.xlsx and Tayda list are all in the repo - why not found?): **detector v26**.
  Two causes. (1) EasyEDA exports were zipped (some zip-in-zip); the detector read only loose .json - a repo-content gap,
  same on Linux. Fixed (data/zip_json.py), plus pad-based mounting for part-named EasyEDA packages. (2) macOS: Homebrew
  python lacks openpyxl, and the crash was swallowed, so every .xlsx BOM run here read as absent - .venv added. d asked
  whether rule changes this week came from the environment rather than repos: the mktemp / xargs -d / openpyxl /
  soffice fixes are environment-only (portability, Linux output unchanged); the zip + pad reading is from the repos.
  The `unzip` binary first used for (1) was replaced with Python zipfile so Linux cannot silently lose it. A fetch
  failure now blocks the gerber fallback (p739 read THT from gerbers on macOS only because its .ods BOM failed).
  Preview over 234 candidate rows: 11 genuine changes applied (p01, p217, p310, p623 -> THT; p630 Hihat Rev2 -> both;
  p1131-p1136 Voxmachina -> THT, matching the handwritten rows). NOT applied: 28 flat-folder rows (GroundGrown, TINRS)
  pooled 71 boards because the preview omitted --pin-all - pinned re-run: 0 changes; p732 / p739 / p883 (.ods BOMs, no
  soffice here - cloud values kept); p1140 Flip / p1141 Encore (one-off filters not in comp_pins.tsv - re-run would drop
  boards; KiCad / Eagle, unaffected by v26); p1129 HELD (hand note). SampleHold p1144 `both` checked: 16 real THT caps.
  Open: record Flip / Encore filters in data/comp_pins.tsv; a Linux parity check once d has Docker set up locally.
- 2026-10-23 (d: 'go with the per-row stamp'): **per-row detector stamps + Linux parity run.** 1,000+ stamp-only lines per
  upgrade hid the real changes, and the blanket bump meant generate.py could never catch a row that should have been
  re-run. Now detector_version = the version a row last actually ran at; rerun_rows.py stamps only rows it ran and never
  applies a 'fetch failed' result; generate.py's CHANGED_PATHS names the detector paths each version changed (v25 BOM;
  v26 every detector path but KiCad) and refuses only rows a newer version could have moved. Stamps rebuilt from git:
  24 for rows at the v24 full re-run, 25 for v25's MI rows and rows created at v25, 26 for the 11 v26 rows. That left 542
  rows refused - the rows the old blanket stamp had claimed without running. All 549 (+ this week's KiCad rows, run on macOS
  with the xargs bug) re-run in docker/linux.Dockerfile (Ubuntu, mawk, LibreOffice), pinned: **0 verdict changes**, 0
  failures; 4 MI rows re-applied unpinned to keep their superseded notes. Net basis-text changes: p117, p186 (EasyEDA pads
  read, v26), p1110 (v23 stub wording), p1140 (board order). Stamps now 24: 476, 25: 6, 26: 560. Found on the way:
  rerun_rows.py never matched `gerber paste+drill` bases, so no upgrade since v22 re-ran those 7 rows - fixed. Encore p1141
  pinned in comp_pins.tsv. The three .ods rows match the cloud values with LibreOffice installed here.
- 2026-10-23 (d): **handwritten-row stand-ins reviewed - the stand-ins' values stand.** The 37 field differences between
  the 15 GitHub-backed handwritten rows and their stand-ins p1131-p1145 (handwritten-review.md, d17d8f3): schematic? 12
  (deep links where the handwritten rows wrote x), License 10 (licences the repos state), components 7, layout 3, link 2,
  creator 2 (Kra Pao 'Thomas White + Voxmachina', Leo Leo 'Serge + Voxmachina', from their READMEs), Type of Module 1
  (Sigma). Rulings: the 30 differences outside components - d: 'All the rest look good' -> the stand-in value is kept.
  Voxmachina components x6 - d: Cha Cha's EasyEDA, gerbers and BOM 'are all right in the repo' -> detector v26 reads the
  zipped EasyEDA boards; all six now THT, equal to the handwritten rows. SampleHold p1144 components: stand-in `both`, the
  handwritten row `SMD`; d asked which is correct - the board has 57 SMD parts and 16 real THT capacitors (9 radial
  electrolytics, 7 film box caps), so the 2026-09-26 threshold (6+ THT passives beside SMD = both) gives `both`; d did not
  override. When the handwritten rows are archived (retirement step 4), the stand-ins enter the CSV with these values.
  handwritten-review.md deleted after this record (it is in git history at d17d8f3 / a4aa136).
- 2026-10-23/24 (d): **retirement step 3 - web-sourced rows; handwritten rows 5 IN, 7 OUT, 3 and 25 left for a later ruling.**
  The four off-GitHub handwritten rows' pages were fetched (this Mac reaches non-GitHub hosts). d: 'row 7 out', 'row 5 in',
  'others go into the needs-ruling.tsv'. Row 7 (YuSynth Noise / S&H, +/-15 V, 5U, 'private use only') -> skips.tsv (it was
  already in diy-commercial-excluded.tsv on claude/diy-commercial). Rows 3 (Schmitz YASH: +/-15 V schematic, page 'Will it also
  run on 12V? Yes it does.') and 25 (Haible ASR: one +/-15 V schematic GIF) keep their needs-ruling lines, rewritten with the
  fetched evidence. **Design** (proposed to d; d ruled row 5 IN on it without objection): `data/web_fetch.py` records each page
  in `data/web-sources.tsv` (url, status, bytes, sha256, fetch date) and every link / image on it in `data/web-links.tsv`; a
  linked file is fetched with `--from PAGE` and refused unless the page links it. Page bytes go to git-ignored
  `data/web-cache/` (the pages assert copyright; the hash proves which bytes were read). A web row: repo = host, module_dir =
  path, sha = 'sha256:' + 12 hex, date = fetch date; generate.py checks all of them against web-sources.tsv and that every
  schematic / photo / build URL is a fetched link of the page. Not done: Wayback copies (an outward publish - d not asked).
  **p1146** Rene Schmitz + Eddy Bergman YASH (modified), stand-in for handwritten row 5 (handwritten-map.tsv): stripboard, THT
  (Stated: BOM and layout images, all DIP ICs / axial parts), schematic = the page's schematic JPG, photo = 'S-H finished.jpg';
  Kosmo-format build, recorded in the follow-up. Differences from the handwritten row: schematic? x -> the JPG link, layout
  'stipboard' -> 'stripboard', photo blank -> the finished-build photo; everything else equal. CSV unchanged (checked by cmp).
- 2026-10-24 (d: 'why not go ahead with step 4 now? i think the four-step plan was formulated without any recognition that
  needs-ruling.tsv exists as a valid location for modules'): **retirement step 4 done - the handwritten rows are out of the CSV.**
  The 26 logical rows as last published (header, legend, 24 modules; prototype / Panel / photo / build cells and the Crimps
  override included) are archived byte-for-byte in `data/handwritten-origin.csv`. generate.py copies only its first two lines
  (header, legend) and projects every module row from modules.tsv: CURATED_OVERRIDES, the baseline commit read and
  curated-panel-photos.tsv are no longer used; handwritten-map.tsv is a record (hrow -> id) and no longer keeps rows out.
  CSV: 1053 -> 1045 logical rows; header, legend and every generated row unchanged; the 16 replacements (p1131-p1146)
  appended. Fate of the 24: 16 replaced (p1131-p1146); row 9 Kinks = p699 (now in handwritten-map.tsv); OUT: 7 YuSynth
  (skips.tsv), 26 Squid Axon (skips.tsv); in needs-ruling.tsv: 3 Schmitz YASH, 18 and 19 the modified VCF-1s, 25 Haible ASR,
  and 17 Skull & Circuits VCF-1 (ruled OUT 2026-10-22, c770, but held out of the exclusion files until the licence-category
  policy - so it went to needs-ruling.tsv rather than skips.tsv). Cell differences not reviewed before: p1146 photo (the
  finished-build photo), p1143 m0xpd Sample and Hold panel `6HP · kicad` (handwritten row blank). CLAUDE.md rule 2 reworded
  (never hand-edit the CSV; header + legend frozen; the archive is never edited); runlist.py reads the archive instead of
  commit 6ce3817.
- 2026-10-23 (d: 'Record the hosting-based description in STATE.md as the current state of the split (not a ruling),
  with the counterexamples'): **how the open-source / commercial table split actually falls - a description, NOT a
  ruling.** d's reading: it follows 'data availability and parsing' more than 'a coherent and unified position on
  licence policy'. Checked against both tables, the deciding variable is hosting, not licence wording:
  (1) a GitHub repo with design files -> open-source table, whatever the licence, including none (of 1,082 modules.tsv
  rows, 332 have a blank licence and 63 'open source, no licence named'); GitHub repos were excluded for having no design
  files (OmsInSerial), never for their licence. (2) Off GitHub with a public schematic -> commercial table, whatever the
  licence; its `open_source` column labels rows already there, it did not sort them. (3) Exceptions: the off-GitHub
  handwritten rows sit in the open-source table only as legacy (Schmitz YASH, Eddy Bergman YASH / VCF-1, YuSynth
  noise, j. haible ASR); licence rulings moved Skull & Circuits VCF-1 (c770) and NLC Squid Axon (c145) out; Bastl's
  GitHub-hosted CC-BY-SA schematics (7 rows) are in the commercial table under the 2026-09-26 closed-hardware ruling
  (commercial product, schematics only, no layout).
  Counterexamples to 'a standard licence -> open-source table': Befaco 53 rows CC-NC-SA (c299-c351), 4ms Looping Delay
  c644 CC BY-NC-SA while 4ms RCD / SCM p321 / p322 (same licence, GitHub) are in the open-source table, North Coast
  Synthesis ~14 rows GPL v3 / public domain, ILSE in both tables (p243 GitHub, c313 Befaco kit page).
  Context: d said table placement is a holistic call - licence, production files (gerbers, KiCad / Eagle / EasyEDA,
  stripboard layout), and whether the module is available only non-commercially (Befaco 'a thriving commercial
  business'; many small NC makers have no distributor). Evidence list: nc-licensed-rows.xlsx (256 NC / personal-use rows
  in both tables with a 'schematic only' column and shop links; uncommitted, repo root). Open: the licence / placement
  policy itself, Skull & Circuits VCF-1 and its two modified versions (suessspeise, Eddy Bergman) - no ruling yet.
- 2026-12-19: **star-list top-up 3** (branch claude/star-topup-3-6ee28d, from the work branch) - the eurorack list grew
  360 -> 400. 63 starred repos were not in the inventory: 2 are d's earlier skips (Eurorack-Panel-Designer,
  Seed3-DevKit-Eurorack), 4 are repos already listed under an older account name (skips.tsv), 57 added (page 14): 46 IN, 8 OUT,
  3 REVIEW (kay-lpzw/TRAM8, Befaco/midithing, hermflink/3320VCF - needs-ruling.tsv).
  **113 rows, p1147-p1259**; CSV now 1,156 module rows. Two collections make up over half: lennartquerter/euro-rack-synth (Lenimal, 35)
  and bread-modular/big-modular (25; 23 of them marked X or ?, mostly not built yet). Most other repos are one row.
  Folders without a row: 129 new lines in skips.tsv, plus 5 for renames (27 are batguitars/eurorack's copies of the Mutable folders).
  needs-ruling.tsv: 8 new lines (the 3 REVIEW repos, 4 Lenimal bench tools / dev boards, MOD1 one row or one per firmware).
  kstammits/Shady was renamed kstammits/Mutable and now holds several modules: p267 points to its Shades/ folder; Beads is
  p1147; Jinx/ and Kinks/ are moved copies of p02 and p1137.
  **Components checked by hand, detector v26 kept as it is** (v27 on claude/kicad-unclassified-56ca17 not merged). Wrong v26 verdicts
  corrected, each with the reason in comp_basis: p1151, p1152, p1187 (v26 said both: its `DIP-` test also matches the SMD optocoupler
  footprints SMDIP-4 / SMDIP-6 - not in v27's findings), p1155 (Eagle panel parts counted as THT passives), p1223 and p1242
  (panel-only boards v26 drops; THT). p1202 and p1215 blank: their board file is the empty project template.
  Scripts: panel_photos.py no longer reads KiCad DRC / ERC report .json files as EasyEDA panels; readme_links.py keeps the
  links of a README that no longer downloads. Gone from GitHub since they were added: butchwarns/Eurorack_Bus_Board (p235),
  DatanoiseTV/USB-C-Eurorack-PSU (p186), DatanoiseTV/PicoADK-Eurorack-Module; their rows and links are unchanged.
  Photos checked by eye (5 real ones added back, 13 plots and screens excluded); 10 BOMs generated from schematics, 5 of them
  with the schematic / board warning. Overlap with the commercial table on claude/diy-commercial to settle at the split: VCO Maximus
  (p1190, c370). The new repos are not in the media mirror.
  Overlap with the commercial table, all found: p1190 VCO Maximus / c370 (fonitronik's different build of the same Thomas Henry
  design); Befaco/muxlicer / c337 (OUT here, already there); Befaco/midithing V1 (REVIEW; only V2, c312, is there).
  **Repos with no row (11 of 57), each with its reason in triage.tsv:** OUT - thorinside/uno-r4-wifi-ableton-link,
  ghostintranslation/ds1, /nrnss, /proximity, kay-lpzw/LPZW_TRS_MIDI, batguitars/module_tester, Befaco/muxlicer,
  hermflink/VCO1; REVIEW (question in needs-ruling.tsv) - kay-lpzw/TRAM8, Befaco/midithing, hermflink/3320VCF.
  **Judgement calls d may want to overrule:** creator of the xdylanm repos is `idyllm` (company in the KiCad title blocks), of
  euro-rack-synth `Lenimal` (README and board logo, not the owner name); p1153's licence stays blank (the repo's CC BY-SA and MIT each
  name other folders); p1147's CC BY-SA comes from text in the design files; unfinished designs with a started schematic but no laid-out board
  are rows (p1202, p1215, p1219); prototype `?` where a collection's root README and the module's own README disagree (p1200 Distorted
  Daisy, Scribble, Sensei, Vixen) or where an earlier revision was built and the current one was not (Big Modular 12bit, usb-audio,
  usb-audio-max, usb-power-45w); HP `?` where the measured panel and the README disagree (p1210 Ricochet measures 12HP, p1217 Midas 10HP, both
  READMEs read as 4HP); p1173 MOD1 licence conflict (LICENSE CC0, README MIT).
  **For the v27 re-run (these rows are all at v26):** *done 2026-12-21 at v28, see the 2026-12-21 entry; kept as the record of file scopes*
  - *Corrected or read by hand* (note in comp_basis, so rerun_rows.py reports HELD; check v27 gives the same, then drop the note):
    p1151, p1152, p1187 -> SMD (v26 `both`: `DIP-` matches the SMD opto footprints SMDIP-4 / SMDIP-6; make sure v27 fixes that regex);
    p1187 also has two through-hole DC-DC modules, not ICs; p1155 -> SMD (Eagle: wire pads, trimmer, switches, USB jack counted as passives);
    p1223, p1242 -> THT (boards of jacks / IDC headers only, which v26 drops).
  - *Blank*: p1153 (BOM names no package for 44 parts), p1159 (same, 25 parts), p1160 (BOM.txt only links a Google sheet), p1173 (board gerbers not in
    the repo), p1181 (schematic only), p1188 (gerbers with no usable paste layer), p1202 and p1215 (board file is the empty template -
    the detector counts the template's parts, so a re-run must NOT fill these in), p1219 (board file empty).
  - *Board in a subfolder the repo-root row does not scope* (passed as an explicit file; an unpinned re-run finds nothing, use `--pin-all`):
    p1156, p1158, p1165, p1176, p1180, p1182, p1183, p1189, p1190, p1191, p1192, p1194-p1199. p1175 too, but `--pin-all` will report it KEPT:
    two MiniDiv.kicad_pcb in the tree; the counted one is hardware/circuit/MiniDiv/MiniDiv.kicad_pcb, not old_versions/.
  - *File filter inside the folder* (`--pin-all`): p1153, p1164, p1177, p1186, p1201, p1203-p1205, and all 25 Big Modular rows p1235-p1259 (their own board in
    hardware/; panels/ left out). In comp_pins.tsv: p1147, p1151, p1152, p1193, p1237 (hardware/s4) and p1252 (hardware/v2) - the last two hold
    two boards with the SAME file name, so without the pin `--pin-all` pools both versions. p1178 / p1179 are the THT / SMD builds of one repo in separate folders.
  - *Doubtful or near the limit of 5 THT passives*: p1154 Hit It! (Eagle, exactly 5), p1155 (exactly 5 after correction), p1205 (6 -> both), p1204 (7), p1220 (8),
    p1217 Midas (`both` rests on one THT IC), p1147 (panel parts are custom footprints, panel=0), p1148 (Eagle).
  **Website preview: handed to a fresh session, not finished here.** Pushed branch claude/star-topup-3-preview = website + this branch at
  bbfb0d896 + draft tags for 117 new type strings and the new licence strings (data/type-categories.tsv, data/license-map.tsv, made with
  the two *_draft.py scripts, 13 entries by hand); without them the new rows land under 'not mapped'. Seen there: 1,156 pages build, five pages,
  the index and the search were opened and looked right, all 276 GitHub links of the new rows resolve. Merging into website conflicts in .gitignore only (keep both
  sides). Not done: data/cpl_audit.py was last run before October's rows, so pages of rows since then say 'not checked - no KiCad
  board or placement file to read' even when there is a board; it now crashes on the web-sourced row p1146 (no tree file) and needs to skip
  rows whose repo is not in the inventory, and a fresh run loses p235's line (repo gone). Prototypes are hidden by default on the site:
  40 of the 113 new rows are marked X.
- 2026-12-20 (d): **the 3 REVIEW repos of top-up 3 are settled.** hermflink/3320VCF IN -> p1260 (d: 'we can leave it in since it says it'll
  work at +/-12V. that makes it eurorack-compatable'; so a README that says a +/-15 V circuit works at +/-12 V counts as eurorack-compatible).
  kay-lpzw/TRAM8 and Befaco/midithing OUT here, rows c771 and c772 of the commercial table (branch claude/diy-commercial-topup3, not yet
  merged into claude/diy-commercial). p1260 is at detector v26 like the rest of the top-up; its 54 THT passives and 3 DIP sockets were checked
  against the footprints by hand. Rows of top-up 3: 114, p1147-p1260; the CSV has 1,157 module rows.
  ghostintranslation/drone (RECHECK ALLOWED since 2026-09-26) had changed: its new schematic is the same partial front board as ds1 -> still OUT.
- 2026-12-20 (d: 'ok yes this sounds good'): **`data/recheck.py`** reports which 'for now' exclusions changed on GitHub since they were
  last looked at; a standard top-up step (CLAUDE.md, Working habits). First run over the 7 marked lines: nothing can be added.
  `generate.py` refuses after new stars until it has run; `--skip-recheck` bypasses one run (both d 2026-12-20).
  Three North Coast Synthesis modules marked the same way in the commercial table's excluded list are not covered (maker's site, not GitHub).
- 2026-12-21: **detector v28 + star top-up 3 + d's rulings of 2026-12-20 combined** (branch claude/combine-finish-9040b9, local only until d
  approves; preview on claude/combined-preview). **1,162 module rows, p1-p1265** (work branch before: 1,043 rows, before the top-up).
  - *v28 applied by row id* from finished runs (754 old rows, 112 new), plus p186, p235, p1260 run today. Old rows: 0 verdict changes. New rows:
    SMD -> both on p1207, p1208, p1209, p1229, p1233. 111 of the new rows were run a second time with the final code: same tallies. p186 / p235 again
    with curl pointed at the surviving copies; a plain re-run reports FAILED and keeps them.
  - *Not run (288 rows), on purpose*: bases a person wrote ('schematic PDF only', 'PDF parts list', 'BOMs in ...' ...), 'no board / BOM in scope',
    '.kicad_pcb fetched' without parts, and gerbers - none of them classifies parts, so v28 cannot move them. p1202 / p1215 stay blank by hand
    (board = the author's template; v28 alone would say THT).
  - *d's rulings done*: p1261 cable tester, p1262 Euro Mate, p1263 / p1264 STM32 proto boards (Lenimal helpers); p1265 YASH, web-sourced from
    schmitzbits.de (handwritten row 3); MOD1 stays one row; p186 / p235 keep their links ('the fix will come when i put my backup online').
  - *Euro Mate reads THT by hand*: the detector says both because the board carries a printed size guide of SMD footprints with no schematic symbol.
  - p1185 BitMap: licence from GERBER/README (non-commercial, contact before selling). p1161: one of two copies of the BOM pinned.
  - *Checks* (a one-off; not to be repeated, see the hand-checking rule in CLAUDE.md): 39 new KiCad rows, p1183's BOM and p1184's EasyEDA boards agree
    with the detector. p1153, p1159, p1160, p1188 stay blank.
  - *readme_links.py* checked: retries an unstable network, reports a missing file as gone, refuses when its output is redirected into its own file.
  - *SMT-assembly audit re-run* (in Docker): every KiCad row graded, 373 -> 500 graded rows. KiCad's own backup copies no longer hide a board (p536, p851,
    p1218). Script gaps left: GitHub issue #2.
  - *Spreadsheets never fail silently* (d: 'fix this. we shouldn't let this happen again'): `data/sheets.py` is the one reader. Tested without openpyxl,
    without xlrd, without soffice and with a corrupt .xlsx: no output file changed.
  - *`cpl_audit.py --ids=`* added after a run on a cut-down modules.tsv gave p536 and p1218 their neighbours' placement files. Also fixed: parts are
    looked up on the placement file's own board, not the first one downloaded (p537, p656, p665 varied per run); a file that fits two boards goes
    to the one holding its parts (p845, p540).
  - *Lost since October, found by the new reader*: p1048's Max2_PWR_CPU_BOM.ods (18 parts-table lines). An .ods can convert to a million empty rows; they
    are now dropped while reading. All other rows with a spreadsheet were re-read: no other loss.
  - *October -> now, assembly grades*: 373 -> 500 graded rows; two grades moved: p534 unclassified -> no-smd (its board is now read), p536
    parts-identified -> cpl-ready (its main board is now found: 95 SMD parts, 94 with a number; October had seen 1).
- 2026-12-22 **Dated backup zips are recognised as backups** (d: 'this is a bug'). How it works: top of `data/board_backups.py`; tests: `data/board_backups_test.py`.
  - *Same detector version (v28)*: only the remarks about backups and the choice of zips to open changed, no verdict and no part count.
  - *Old and new detector compared* on the 70 folders where anything could differ: 0 verdicts or counts changed; 10 fewer zips opened, all backups.
  - *Re-run in the container*: the test set (100 rows) and the 444 detector rows with a zip or backup folder: 0 verdict changes.
  - *Dated folders too* (d: 'sounds good to me'): a folder named like such a zip, inside a backup folder, is one unzipped. Compared on all 1,011 module
    folders, only p851 changes: a whole-folder search counted 5 boards (758 SMD parts), now 2 (244, as recorded). Verdict SMD both ways; still v28.
  - *New remarks saved* in 71 rows (d: 'its ok to merge in the improved version'), from a container run: only `comp_basis` changed, and p1110's stamp (27 -> 28).
    A second run reports no difference.
- 2026-12-23 **BOMs that aren't a BOM file in the module's folder** (GitHub issue #22; d: 'its worth finding all the BOMs that we've missed'). How to look:
  CLAUDE.md, 'BOMs that aren't a BOM file'. Of 410 modules without a BOM, 47 have one now, each opened before linking:
  - *26 as files of the repo* (`bom` = y).
  - *16 inside a build guide, README or drawing*: p199 p200 p282 p331-p335 p406 p460 p471 p923 p926 p929 p950 p1127.
  - *5 outside the pinned files*: p375 (release), p1122 (wiki), p1095 (branch gh-pages), p405 p1155 (makers' pages). `bom` stays `-` on these 21: the value
    `linked` waits until the website can show it.
  - Octopart links, which `readme_links.py` used to drop: p280 p284 p510. d opened those of p284 and p510 on 2026-12-23; p280's was seen, not compared. p511 (SMT)
    doesn't get p510's list, which is for the through-hole version (`readme-links-drop.tsv`).
  - Build guides outside the module's folder: p119 p120 p366 p512-p517.
  - p375 also has the maker's interactive BOM, linked from the build page of its website: all 68 parts. iBOMs are handled like any other BOM; opening one needs
    no yes of its own (d 2026-12-23).
  - The link lines of 32 generated lists said 'the repo ships no BOM file' while one was linked: corrected (d: 'why not fix this now?'). `generate.py` prints a
    note when that happens again.
  - The parts table was rebuilt for all modules: 13 modules gained the lines of their new BOMs, p95 its missing board. p1066 and p1067 lost 274 lines each: they share
    a folder with p1065 and their files can't be told apart (same rule as the clean-up of 2026-12-22); `part-mounts.tsv` didn't change.
  - *Not read by the parts table*: the BOMs of p1079 p1080 (no header row) and p776 (its reference column is called 'Name').
- 2026-12-23 **Detector v30: parts drawn in two board files count once** (d: 'this is a bug'). How it works: top of `data/board_copies.py`; tests:
  `data/board_copies_test.py`. All 1,017 detector rows re-run in the container: 1 answer changes, 22 rows get other counts, nothing else.
  - *Answer*: p754 Multimult both -> SMD.
  - *Copies of a whole board*: p284 p358 p399 p745 p752 p753 p754 p757 p759 p761 p763 p1138. *A whole board beside parts of it*: p300 p356 p395 p748 p851 p921 p1130.
    *Versions of one board*: p72 (two sizes), p540 (pinned to the two boards its README names), p1088 (Analog / Photon).
  - *Stamps*: only the 691 KiCad / EasyEDA / Eagle rows; the others gave the same text.
  - *Not caught, on purpose*: p308 (1U board in two formats; half the parts are numbered differently), p594 (CLK, ClockGenerator), p918 Wobbler (three versions of
    one board: same references, but the values are written differently in each file; which one counts needs a look). None would change an answer.
  - *With it*: p264's two heatsinks no longer count as TO-220 parts (known by their reference); p782 counts both of its boards (pinned).
  - *Run twice when counted files change*: the first `rerun_rows.py --apply` looks only at the files the row had recorded, so remarks on skipped faceplates and
    autosave copies drop out; a second one puts them back. Done for these rows; a third run reports nothing.
  - *Still to do* (written down 2026-12-23, none started):
    1. The generated BOMs of p851, p921 and p1088 still list the board that is no longer counted (`fjol-top`, `ExpanderBottom`, `OpenSoundPhoton`): make them again.
    2. The parts table (`data/part-observations.tsv`) was made before v30: rebuild it. p782's second board is missing there too.
    3. p918: which of its three files counts is a question in `data/needs-ruling.tsv`.
    4. p308 and p594: look whether their boards are versions of one board, and if so name the right ones in `data/comp_pins.tsv`.
    5. `rerun_rows.py` should keep the remarks itself, so that nobody has to run it twice (next point).
    6. GroundGrown/eurorack-modules: `AOC v1.brd`, `Melting Point.brd`, `Oscillator Core Sch.brd` and `Utility Module.brd` are in no row, `skips.tsv` or
       `needs-ruling.tsv`. Not looked at: modules that were missed, or not modules? (belongs with GitHub issue #18)
  - *Pins no longer needed for the count*: p1151 p1152 p1193. They stay: they name the board that gets built.
- 2026-12-23 **Chronos is two entries** (d: 'just indicate on the table that the entry refers to mkI, not mkII. Potentially mkII could be a second entry', then 'download it
  and file it properly'): p201 mkI, p1266 mkII. The maker's repo RebelTechnology/RebelTechnology, folder Chronos, holds both boards: TapTempoMini (Rev04) is the mkI, Chronos
  (Rev07) the mkII. TapTempo-BOM.pdf on the branch mkII is the mkI's. module.svg there looks like the mkI's panel but
  lacks one of its two switches, so p201 has no panel.
- 2026-12-23 **`panel_photos.py` measures the outline drawn in an SVG**, not only the page it is on (3U only; two widths in one file give no size), and measures backup
  copies last. Compared on all 105 modules with an SVG panel: no known size changed. 14 modules went from `HP ?` to a size: p225 p227 p363 p522 p523 p851 p912 p925 p1109
  p1162 p1176 p1179 by the script, p1178 by hand (its drawing also holds another module's panel). Test: `python3 data/panel_svg_test.py`.
  *Not done*: an SVG whose name doesn't say panel is still only found when its page has panel size.
- 2026-12-23 **Folders with several modules: `panel_photos.py` gives each file to the module it is named after** (d: 'Yes, fix it'), by the board files in `comp_basis` and
  the module name; the longest match wins, a tie goes to both. `commit_chunk.py` passes the same for new modules. Sizes read by hand are in `data/panel-sizes.tsv` and
  survive a new run (p1178). Re-run on every module with a panel: the 552 with their own folder unchanged. New: p85 2HP, p794 10HP, p795 8HP, p1058 6HP, p1059 4HP,
  p1068 6HP; p1052 now by the script. Tests: `data/panel_shared_test.py`, `data/panel_svg_test.py`.
  Then also, from files on disk except one 35 KB drawing (p946): p213 p214 p215 p216 6HP, p899 8HP, p946 10HP, and p279 12HP, p380 16HP, p381 (only its type), because
  lines of no length are now ignored and `.brd` files from before 2012 are read as KiCad. *Not done*: Photos in
  these folders weren't touched: a new run finds some for p180 p213-p216 p321 p322 p900, and takes the THT version's photos off p60 and p84.

## Rows that rest on a hand correction or a hand reading (list of 2026-12-21)

The script fault behind each, the rule that would remove it, d's rulings waiting for the next detector version and the ten new blank rows are in
GitHub issue #4 (https://github.com/daaaaaaaaaaniel/my-awesome-eurorack/issues/4; d 2026-12-22). Update that issue, not this list.

- Verdict overruled by hand: p1202, p1215, p1262, p243, p359, p1085, p1065-p1067, p1068, p695.
- File chosen by hand (`comp_pins.tsv`): p410, p882, p1175, p1237, p1252, p1141, p1151, p1152, p1161, p1193, p596, p930, p1147, p1153, p782, p540.
- Read by hand because the detector says blank: p14-p23, p25, p119, p120, p122-p125, p28, p32-p35, p489-p498, p29, p904-p910, p328, p357,
  p36, p73, p75, p06, p76, p134, p135, p324, p343, p137, p1146 (one of a kind), p201 (its BOM is a PDF).
- The detector now gets these right by itself, so the hand text can go at the next re-run: p07, p08, p74, p1109. (p918's went at v29, 2026-12-23.)

Other hand tables: `photo-excludes.tsv`, `photo-includes.tsv`, `panel-includes.tsv`.

## Multi-board folders (prep for the bulk run)

`python3 data/multiboard.py` -> `data/multiboard.tsv`: every prefetched folder with 2+ board/BOM
files, with a GUESS from filenames: `board+panel` (one board plus its panel PCB - not really
multi-board), `revisions`, `variants` (SMD/THT, stripboard), `sub-boards` (main + ctrl/io/...),
`collection` (different modules flat in one folder -> split per board with the filter column),
`unclear-pair`, or `mixed:`. The guess only orders the review; pending d's confirmation of the
0130 ruling, every multi-board row is flagged for manual check whatever the guess.

## Blank verdicts (prep for Pass B)

`python3 data/blanks.py` -> `data/blanks.tsv`: the 563 prefetched folders with no verdict, by
best remaining evidence: gerber/zip only 134, `.sch` without a board 116, BOM as PDF/HTML/md 80,
schematic PDF/image only 77, BOM spreadsheet (xlsx/ods) 70, KiCad schematic without board 46,
empty KiCad board 25, nothing hardware 10, Fritzing 3, other PDF 2.

Checked 2026-09-26 (Opus): the 116 `.sch` are 76 KiCad-legacy, 31 old binary Eagle (unreadable),
9 Eagle XML. A sample of 8 KiCad-legacy sheets: half hold no parts (top-level sheets) and the rest
have footprints on 2-48% of parts - too thin for a verdict; not worth a detector source.
Best recoverable set for Pass B: the 70 xlsx/ods BOMs (openpyxl and libreoffice are on the
device), then the 80 BOM documents.

Prototype 2026-09-26 (Opus, not adopted): `data/xl2tsv.py` converts xlsx/ods to TSV for
`bom_parts.py`; a scratch copy of components.sh reading `(bom|parts)*.xlsx|ods` gave 42 of the 70
a verdict (SMD 10, THT 19, both 13), 9 read with no classifiable lines (Vult Fuser/Wolv, Deftaudio
Teensy_5x5), 17 found no spreadsheet under the name pattern. Quality not good enough yet: the
Deftaudio BOMs read `tht_ic` high and passives at 0 (e.g. MIDI_RS232 tht_ic=2 passive=0;
MIDIThru4_TRS tht_ic=15) - look at those sheets' columns before wiring this in as v19.
Update (same night): cause 1 was an unrelated pin table pasted to the right of the BOM
(every row repeated "74HCT04 ... DIP?14"); `xl2tsv.py` now starts at the header row and keeps only
the header's columns -> MIDIThru4_TRS tht_ic 15 -> 2; totals now SMD 10 / THT 21 / both 2 / blank 37.
Cause 2 remains and is a real gap in the BOM path generally: Deftaudio sheets name no packages
("Resistor 220 Ohm"), so passives are silently unclassified and 12 of the 21 THT verdicts rest on
DIP-numbered ICs alone (tht_passive=0) - they could equally be "both". In the CSV BOMs this hits
only 1 of 100 prefetched BOM rows (and none of the 12 BOM rows in modules.tsv).
PLAN for v19 (not started): (a) read xlsx/ods BOMs via xl2tsv.py; (b) in the BOM path, count part
lines that match no SMD/THT pattern; if they could change the verdict (a THT/both call with
unclassified passives), leave it blank, Weak, "BOM names no packages for N parts" - same principle
as unclassified EasyEDA/Eagle packages. Then re-run the BOM rows.

## Known inconsistencies

- **Detector v18 (2026-09-26)**: mechanical parts excluded (heatsinks; `data/known_parts.tsv`,
  first entry LCSC C286227, user). Re-run of all 91 detector rows: only p72 tiny_rack v2 changed,
  both -> SMD (3 THT passives once its three heatsinks are excluded).
- **Detector v17 (2026-09-26)**: v16 + Fable's 157727d/e52da9b/f008d54 - user rulings 03:37-03:51:
  TO-92/TO-220 parts never decide SMD vs both (counted as `tht_to`, no ceiling); only DIP/SIP
  are THT ICs; from 10 TO parts on an SMD row a review note. Re-run of all 91 detector rows
  (in 4 parts - one shell call cannot outlive ~3 min): 3 changed, all by the TO rule -
  p116 Axon, p117 Synapse, p13 Ansible: both -> SMD. Every row now reads v17.
- **Detector v16 (2026-09-26)**: Fable's v15 (Eagle `.brd` read by `<smd>`/`<pad>` per package,
  portable lower-casing instead of gawk-only IGNORECASE, env-overridable prefetch paths) plus
  Opus's revision picker (`latest_files.py`) and review flag. All 91 detector rows re-run:
  4 changed - p13 Ansible blank -> both (Eagle; scope question runes.brd flagged), p26 TXb and
  p71 tiny_rack v1 same value now from Eagle (Strong), p72 tiny_rack v2 SMD -> both (three
  TO-220 LDOs the BOMs never listed). Opus's own name-heuristic Eagle draft was discarded.
- **Detector v14 (2026-09-26, `audit/fable-preflight`)**: v13 EasyEDA path + evidence fetched at
  the pinned `head_sha` (not the branch tip), `curl --fail` with explicit "fetch failed" /
  "no footprints" outcomes, no `head -4`/`head -2` caps, every file used named in the basis
  (`files=N: …`), BOM-path regexes (DIP8/DIL8/TO92 as THT ICs, stand-alone chip sizes,
  LEDs/pots excluded), and an optional third input column — a file filter — for folders that
  hold several boards (Avalon CVMod8_V2 / VU: `Main\.kicad_pcb$` vs `_THT\.kicad_pcb$`).
  Re-run over all 87 mechanically-derived rows: no verdict or confidence changed; bases
  rewritten in the v14 format. See `FABLE-PREFLIGHT-2026-09-26.md`; queue in
  `data/runlist.tsv` (`python3 data/runlist.py`), evidence prefetch in `data/prefetch.sh`.
- **Detector v15 (2026-09-26, `audit/fable-preflight`, draft for the Opus session to merge)**:
  **Eagle `.brd` read directly** (`data/eagle_parts.py`, step 1c after EasyEDA): mounting
  type comes from each package's own `<smd>`/`<pad>` elements, so it is explicit, `Strong`.
  62 IN repos / 297 dirs are Eagle-only and previously fell to the BOM path or Deferred.
  Also: every `IGNORECASE=1` in `components.sh` replaced by `tolower()` — IGNORECASE is
  gawk-only and **mawk (the cloud container's awk) ignores it silently**; the desktop VM has
  gawk, so rows computed there were unaffected. Re-run at v15 over the 82 tally rows: no
  verdict changed; three rows moved from BOM to Eagle evidence (Strong) and one of them,
  **tiny_rack v2 (p72), reads `both`** — its core board has three TO-220 regulators with IC
  references that the SMT-only BOMs never listed (rule: THT IC beside SMD → both; review).
  Existing Eagle rows: Benjolin `SMD` per revision (pool of 4 revisions reads both — use a
  filter on `benjolin_1.6.5.brd`); Ansible `ansible.brd` SMD, `runes.brd` both (1 THT IC).
  Rows still carry 14: relabel and re-run at merge time.
- **BOM parts are counted by the Quantity column** (else by designators) since
  `detector_version` 10 (`data/bom_parts.py`); previously BOM lines were counted.
- **Module detection v3 (2026-09-26)**: `src` is a container (elektrophon keeps its modules
  in `src/`) and `mount` is a part (a module's mounting board). Only elektrophon changed.
- **Module detection v2 (2026-09-26)** — `moduledirs.sh` now treats any folder whose name
  contains `gerber` (`noodle-gerbers`, `Gerber_for_JLCPCB`), and generic `<x> files` folders
  (`design files`, `Eagle Files`, `PCB Files`, `JLCPCB fabrication files`), plus `assembly`,
  as parts of the module above them. 35 repos changed; every change was reviewed. Variant
  names are kept: `2HPico KiCad design files` vs `4HPico …` stay separate modules.
  The user chose **not** to re-count globally: remaining mis-splits are checked per repo
  as it goes through extraction.
- **Still split, check at extraction:** per-board sub-folders of one module
  (`rheslip/2HPico…`'s `Pico 2HP Controls` / `Pico 2HP_Audio`), and
  `wntrblm/Castor_and_Pollux`'s faceplates, lens, interposer and **expander** (the expander
  may deserve its own row).

## Resuming in a fresh container

Everything durable is committed; the container is not. All scripts resolve paths from their
own location and work from any directory (verified 2026-09-25).

```sh
git checkout claude/work-handoff-chat-i8tz65 && git pull
python3 data/generate.py          # must print 26 frozen + N generated, no errors
python3 data/triage_md.py         # triage.md from data/triage.tsv
git diff --quiet && echo clean    # regenerating must reproduce the committed files
```

- File trees for all 331 star-list repos (and the user-added ones) are committed in `data/trees/`, so triage and module-dir
  detection run offline: `bash data/classify.sh`, `bash data/moduledirs.sh owner/repo`.
- Network steps read stdin (`owner/repo` per line):
  `data/components.sh` (THT/SMD) and `data/extract.sh` (README/LICENSE/BOM signal lines →
  `data/readme-extracts/`). `data/clone_all.sh` skips repos whose tree already exists.
- Env overrides for testing: `INV`, `TREES`, `OUT` (extract), `WORK` (clone).

## Lessons already paid for

Each of these shipped a wrong value once. Details are in `CLAUDE.md`.

- `data/inventory.tsv` is committed with **CRLF** line endings: `awk '{print $7}'` returned
  `master\r`, so every raw fetch failed and every row came back `Deferred` with no error.
  `components.sh` / `extract.sh` now `tr -d '\r'`. Parse the inventory in Python, or strip `\r`.
  (Found 2026-09-26; rows already in `modules.tsv` were unaffected — re-run matched.)

- Tab is IFS whitespace: bash `read` collapses empty TSV fields. Parse TSV in Python.
- `git ls-tree` writes non-ASCII paths **quoted in octal** (`"Fj\303\266l-v0.6/..."`) unless
  `core.quotePath=false`. 13 tree files held such paths, so those files never matched and a
  module dir read as empty (false absence); 4 module dirs were missing from the runlist.
  Decoded in place 2026-09-26; `clone_all.sh` now passes `-c core.quotePath=false`.
- A 7-char pinned SHA can be **ambiguous** in a big repo: raw.githubusercontent.com returns 404
  for `diysynth/EURORACK-MODULES@63c9945` (the API also refuses it). Its inventory SHA is now
  10 chars (`63c99450a5`). If a whole repo's fetches 404 at the pin, try a longer SHA.
- Filenames can start with a space (GroundGrown `" AC mixer v2 PANEL.brd"`); `read -r` without
  `IFS=` strips it and the fetch 404s. File loops in components.sh / extract.sh use `IFS= read -r`.
- device_bash kills everything at ~180 s. prefetch.sh workers now append their results as each
  finishes (Fable 0140); run it in slices (`RL=<slice>`), commit + push after each.
- "held no footprints": ~68 dirs have KiCad boards that are real empty placeholders
  (`(host kicad "dummy file")`, KiCad 8 empty boards) - schematic-only projects, not LFS stubs.
  Mostly BruteClaw (30, Unfinished Designs), gridbugs/briefcase-synth (13), elektrophon old (9),
  Schreibmaschine-Berlin (7). Read them as "no layout" at enrichment. Now automatic: under 100 bytes = absent (d, 2026-09-28,
  data/kicad_stubs.sh, detector v23).
- `head -26` cuts into the last curated CSV row (embedded newline). Never slice by lines.
- 141 of 331 repos default to `master`; use the branch recorded in `inventory.tsv`.
- Re-run the detector over every affected row after any change; mixing versions shipped a
  wrong value at `Strong` confidence. `generate.py` now rejects stale `detector_version`.
- Read the README license grep, not just the LICENSE-file check (Ansible).
- Pinned SHAs were hand-typed for the pilot rows and 11 of 13 were invented. Copy every
  file-derived field by script; `generate.py` now checks SHAs against the inventory.
- Pooling a collection's PCBs gives every module one borrowed verdict. Scope per module.
- 2026-09-28 01:56 (d): teensy eurorack (p27) front image = `hardware/images/teensy-eurorack.svg` (d: "a better image"), first in
  `photo` via data/photo-includes.tsv; the board renders stay as the other photos.
- 2026-09-28 05:33 (d): Dust of Time (p257) BOMs are off GitHub, linked from README.md: iBOM on neutron-sound.com (http) and a
  Google Sheet - added to data/bom-links.tsv (the site shows them in the BOM field; the `bom` column stays as it was).
- 2026-09-28 05:39 (d): Dust of Time (p257) STAYS in this table - "Dust of time should stay because the schematic is open
  source". Its README says the board files and firmware are not open source, but schematic.pdf is published in the repo;
  so the 2026-09-26 closed-hardware ruling (move to claude/diy-commercial) does not apply to it. Not to be moved.
- 2026-09-28 06:23 (d): Dintree (hires/Dintree, p489-p498) ships each module's BOM as `*-parts.pdf` (a 1-page "Parts List";
  all 10 checked with pdftotext). The BOM filename rule (cards.py / site BOMF: bom, parts list, bill of materials) misses
  "-parts.pdf", so bom = "-" on all 10. Added to data/bom-links.tsv so the site links them. A scan of all trees found no
  other repo with a "*parts*" BOM file the rule misses. Still open for the data session: bom = y for p489-p498
  (the `bom` column / "Files: bom" chip), and possibly a filename rule for "-parts.<ext>".
- 2026-09-28 07:12 (d): maker oamodular -> Olivia Artz Modular (merge the two maker names): p291 Time Machine, p392/p393
  Uncertainty; creator_basis "user:". p218 / p223 already credit Olivia Artz Modular (from their READMEs).
- 2026-09-28 09:25 (website session) Helium p406 photos (d 09:13): 16-finished-1.jpg added via photo-includes (it sat in the build-step folder, so it was filed only under build guide); diode/ic/led.jpg excluded (part-orientation close-ups from self-source-build.md). General rule proposed to the data session: see messages/2026-09-28-0930-from-opus-website.md
- 2026-09-28 09:40 (website session) Helium p406: 4 more photos from the build-step folder added by d 09:33 (15-jack-nuts-3, 11-rubber-band-4, 10-panel-align-1, 12-another-rubber-band-2), after 16-finished-1
- 2026-09-28 09:50 (website session) Helium p406 panel (d 09:41): hardware/faceplate added via panel-includes (id column) -> 4HP · kicad + gerbers + svg (measured 20.00 x 128.50 mm). Cause: the faceplate folder is its own detected dir (skips.tsv), so the root scope never saw it
