# Which modules we take, and how to add them

**These rules are in force today.** They are for a session that decides whether we take a module, adds one, or changes one to a newer version. Later, the program `modules` will follow them. It doesn't exist yet, and [its other page](spec.md) holds only first notes about it.

The hard rules in `CLAUDE.md` hold here too, above all rule 5: check the exclusion records before you research anything. The rules for the single columns, such as maker, licence and type, are in `CLAUDE.md`, 'The deliverable' and 'Table conventions'.

## What counts as one module

- **The unit of record is a buildable module variant, not a repository.** One repo can produce
  many rows, such as `musicdevghost/eurorack`. One *module* can produce several when it ships as
  distinct builds — EuroPi is through-hole, surface-mount and stripboard, so three rows.
  **A version number is not proof of a revision**: bummbummgarage's `vca-0.1` (shiftr's
  1-transistor VCA) and `vca-0.2` (Blåsol's vactrol VCA) are different circuits. Merge
  numbered folders into one row only when their credits and circuit match.
- **One hardware platform, many firmwares → one row per firmware**, with `notes` citing the
  hardware repo (user, 2026-09-25). The Forge series is the example: `ForgeSeries` holds one
  app per module (ClockForge, NoteForge, …) for the shared `ForgeSeries-Hardware` board.
- **Hardware and firmware in separate repos, one module** → one row for the hardware, whose
  `notes` link the firmware repo (user, 2026-09-25: `westlicht/performer-hardware` notes link
  `https://github.com/westlicht/performer`). The firmware repo itself gets no row.
- **One module built from sub-boards in git submodules** → a single row for the parent repo,
  with its evidence read from the submodule repos (user, 2026-09-25: `samjkent/modular-mixer`).
- **Repos outside the star list** may be added when the user asks (e.g. the Forge repos).
  They go into `data/inventory.tsv` with `page = user-added`, so SHA and link checks work.

## Which modules we take

**The exclusion test is the absence of hardware design files — NEVER the presence of firmware.**

- **Include** if the tree holds schematics, PCB/EDA files (`.kicad_pcb`, `.kicad_sch`, `.sch`,
  `.brd`, EasyEDA), gerbers, a BOM, or a stripboard/protoboard layout — *regardless* of how
  much firmware sits beside it.
- **Exclude** only when no such files exist anywhere in the tree, nor on the maker's site that the README links to.

**Asymmetry, and it matters:** a repo description is enough to *include* a repo but **never
enough to exclude one**. "A Norns for Eurorack" says nothing about whether `hardware/` exists.
Every candidate exclusion is checked against the real file tree before it is dropped. This is
affordable because tree scanning is free; it is READMEs that cost.

Verified examples of why: `Allen-Synthesis/EuroPi` and `PaulStoffregen/O_C_T41` both look like
firmware and both ship complete open hardware. A "has firmware" filter drops them silently —
the failure mode with no symptom.

**Some hardware lives off GitHub.** A maker may host the schematic on their own site
(Sonic Potions' Penrose schematic is on sonic-potions.com; the repo holds only firmware and
a panel drawing). So before a
repo without hardware files is called OUT, follow the links in its README to the maker's site. If the design is there, the repo is IN, and the row is made
from the web page (see 'Web-sourced rows' in `CLAUDE.md`). If d supplies the location, record it with a `user:` reason in `data/triage.tsv`.

**Scope:** power supplies are IN. Blind panels and cases are OUT of the CSV — but **cases
are recorded in `cases.md`**, one URL per line (deep link to the case folder), so they are
not lost. Only eurorack cases go there, not enclosures for standalone devices. **Software
that generates fabrication files for cases, panels, rails or frames** (3D printing, laser
cutting, milling) is listed there too, in its own section (user, 2026-09-25) — not one-off
`.scad` parts belonging to a single module. **Video-synth modules are
OUT** (user, 2026-09-25) — tell-tales: video sync separators such as LM1881, VGA/composite
outputs, "video" in the product name. So are standalone non-eurorack devices
(battery-powered boxes, desktop units).

**Rulings of 2026-09-26 (d):** *closed-hardware* modules (firmware/manual only) are OUT unless the
maker provides a schematic — then they go in the non-open-source table on `claude/diy-commercial`,
not here. Circuits on **+/-15 V** rails are OUT unless explicitly marked eurorack-compatible. A README or page that
says the circuit also works on +/-12 V counts as marked (d, 2026-12-20: p1260 3320VCF, p1265 YASH).
**Prototypes / untested / unfinished designs are IN**, marked in the `prototype` column — but an
empty KiCad template (no parts on the schematic, empty board) is not a design and gets no row.
Guitar pedals and standalone instruments are OUT (vauxflores XT-09, Eyecillator, XimeTron).

**Build-doc repos** — BOMs, build guides and manuals for kits, with PCBs bought rather
than fabbed from files: include a module **only if its schematic is in the repo**. A
schematic can hide as an image inside a build-guide PDF; check page-sized images, not just
text, before calling it absent.
A **partial schematic** (one section drawn, e.g. Karltron uVCO's expo converter) does not count:
the full circuit must be published (d, 2026-09-28).

**Hardware that isn't obviously a module** — expanders, adapters, test jigs, panel-only
designs. (1U tiles are modules: IN, marked `1U` in `notes`. **Bus boards are IN**, passive
ones included. **Dev/breakout boards are IN**, typed `dev board (<platform>)` — e.g. the
Daisy Seed breakouts — general-purpose ones only; a dev/test board made while developing one specific module is OUT (d, 2026-09-26: Addatone ARM_Dev_Board, Sol breakouts, tkilla64 helpers). All user, 2026-09-25.) If a subdirectory holds a PCB/schematic but does not read
as a module, it is **never silently skipped**: it goes to the `REVIEW` bucket of `data/triage.tsv` (listed in `triage.md`) for a ruling.

## When you add modules

- **A new module, or a newer version of a module that we already have:** `spec/components/switch.md`, 'A new module' and 'A newer version of a module', has the steps in
  order. Don't skip any of them. If modules share a
  folder, name the files of each one, or the program counts the wrong boards.
- **A new text in `License`** also needs a line in `data/license-map.tsv` on the branch `website`. Without it, the website shows 'not mapped'.
- **Size check before starting a repo** (user, 2026-09-26). Run `moduledirs.sh` first. If it
  finds **more than ~15 modules**, or folders the script does not recognise (modules under
  an unexpected wrapper, module text outside a README), **say so before starting**, and where they are. A heads-up, not a stop.
- **Recheck the 'for now' exclusions at every star-list top-up** (d, 2026-12-20): run `python3 data/recheck.py`. It asks
  GitHub whether the repos marked `RECHECK ALLOWED` in `triage.tsv` / `skips.tsv` changed since they were last looked at, and
  lists only those. Look at each one listed, then record it: `python3 data/recheck.py --looked REPO [FOLDER] 'RESULT'`
  (kept in `data/rechecks.tsv`). If a module now qualifies, take it through triage as usual and tell d; nothing is added by the
  script. New files off GitHub (a Dropbox manual, a maker's site) are not seen: check those by hand.
  **Enforced** (d, 2026-12-20): once new starred repos are in `inventory.tsv`, `generate.py` refuses to write until `recheck.py`
  has ended in 'nothing changed' (stamp: `data/recheck-done.tsv`, written by the script, never by hand). Bypass, for when it
  holds up work: `python3 data/generate.py --skip-recheck` - one run only, and it prints a reminder each time. If a top-up ends with
  the recheck still skipped, say so in the report to d.
- **Checkpoint big runs** (user, 2026-09-26): a run of more than 10-15 modules is split into
  chunks of at most ~15; after each chunk, regenerate and commit before starting the
  next, so an error late in a 30+ module run never orphans the earlier work.
- **Token report after each batch** (user, 2026-09-26), one line: rows written, tokens used, repos flagged.
