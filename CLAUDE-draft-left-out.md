# What the draft of CLAUDE.md leaves out

[The draft](CLAUDE-draft.md) is about a sixth as long as [today's CLAUDE.md](CLAUDE.md). This page lists the rules of d that are missing there or are shorter, so that d can say which ones have to come back. Both pages go when the new `CLAUDE.md` is in place.

## Gone, and nothing takes their place

Please look at these first. Nobody follows these rules any more if they aren't in `CLAUDE.md`.

| Rule | Why the draft leaves it out |
|---|---|
| **How much to check after a change to the scripts,** in three steps, with a fixed set of 100 test modules (2026-12-22, 'in force until d changes it') | It is about the old script for THT/SMD answers. The component program has [a table of its own](spec/from-alpha-to-beta.md#how-much-to-test). For the other scripts, the draft only says: the tests, and everything that the change can touch |
| **There is no time limit on checks:** quick while building, thorough when it matters (2026-12-22) | shortened away |
| **Raise `detector_version` when a result changes** (2026-12-22), and the stamp on each row (2026-10-23) | belongs to the old script |
| **List every hand correction in `STATE.md`,** so that it can be reviewed later (2026-12-22) | Answers by hand are now in `data/components-by-hand.tsv`. Other hand corrections have no list any more |
| **'Review components' notes in the audit:** boards that were pooled, a chip among SMD parts, 10 or more TO-92 parts (2026-09-26) | they came from the old script |
| **A report of the tokens after each batch** (2026-09-26) | I don't know if d still wants it |
| **Look into the mailbox `folder-bus-2` before each chunk** (2026-09-26) | The sessions write to each other directly now |
| **Not adopted:** a limit of tokens for each repo, and no changes to the detector during a batch (2026-09-26) | nothing to follow |
| **Push after each chunk** (2026-09-26) | Every push needs d's yes now, so the draft only says 'commit' |

## Shorter in the draft

| Rule | What is missing |
|---|---|
| **Issues** (2026-12-21, 2026-12-22) | the exact line 'Checked against: branch, commit, date', the link to the line in that commit, and that an issue is closed when it's done. Also that the ban on `@claude` is to be reviewed later |
| **How work gets merged** (2026-12-22) | the steps: merge in a throwaway copy, check there, ask d, merge, compare with the tested copy, push, close the issue with a comment |
| **The coordinator** (2026-12-23) | that it receives the last message of each session by itself, and that it doesn't do long research |
| **Full checks** (2026-12-23) | that a full check doesn't update panels, photos and links |
| **`main`** (2026-12-22) | that texts which no script reads can go to `main` earlier if d says so |
| **The recheck of left-out repos** (2026-12-20) | how to record what you saw, that `generate.py` stops without a recheck, and that `--skip-recheck` goes around it. The scripts say all of this themselves |
| **The file store** (2026-12-22) | that everything stops if the store or the backup is missing, and what isn't kept there. `data/repofile.py` says it |
| **Files for AI agents** (2026-12-22) | that the ban holds 'until further notice' |
| **Designs that aren't on GitHub** | that a design on a maker's own site counts if d names the place |
| **`creator`** (2026-09-25) | the examples: Music Thing Modular, Look Mum No Computer |
| **`License`** (2026-09-28) | the examples of how licences look without the word 'license' |
| **`prototype`** (2026-09-26) | the examples, and that a version number says nothing |
| **A schematic in several files** (2026-09-26) | that the audit names all files. `generate.py` does this |
| **Lineage** | that it often stands at the end of a README, and that websites have their text in `index.md`. `data/extract.sh` looks there |

## Moved to another page or into a script

These still hold, but `CLAUDE.md` doesn't repeat them. **I looked for each of them in the place that is named here, but I didn't compare them word for word.**

| Rules | Where they are now |
|---|---|
| **SMD, THT and both:** what counts as panel hardware, more than five THT parts, transistors, heatsinks, plug-in boards, optional parts, sockets | [spec-beta.md](spec/components/spec-beta.md) |
| **Which file counts:** newest version, backups, copies, stencils, empty boards, several boards | [spec-beta.md](spec/components/spec-beta.md), [crutch-beta.md](spec/components/crutch-beta.md) |
| **The assembly grade,** and that all kinds of part numbers are equal | [spec-beta.md](spec/components/spec-beta.md) |
| **Generated BOMs:** one for each board and schematic, with a warning if they disagree | [spec-beta.md](spec/components/spec-beta.md) |
| **Panels, photos, build guides:** how HP is measured, 0HP, HP in the name, finished modules among the photos of the steps, folders with panels that belong to a module, how a picture is recognised as a drawing | `data/panel_photos.py`, `data/photo_check.py`, `data/skip_panels.py` |
| **Licences inside design files** | `data/design_licence_scan.py` |
| **What belongs in the backup** | `data/backup_files.py`, `spec/backup/spec.md` |

## History, no longer needed

The versions 13 to 30 of the old script, the retired handwritten rows, the audit of assembly readiness with the old scripts, the old way to generate BOMs, the parts table of October, and the notes about the cloud containers and about commands that differ on macOS.
