# Modules: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`modules` records which makers' repos we take. It also records what is a module in them, what isn't, and where the files of each module are. In d's words, it has to 'figure out what documents belong to a given module' (2026-12-24).

The [crawler](../crawler/spec.md) finds repos, and what has changed in them. `modules` records what we decide about them. All other functions read it. The component program, for example, gets the folder and the files of each module from `places.tsv`, which is described in [step 1 of its specification](../components/spec-post-beta.md).

## What is settled

- **The rules for this decision stand in `CLAUDE.md`,** under 'Triage' and at the beginning of 'Table conventions'. For example, a module that can be built in two different ways gets two rows. A specification of `modules` has to account for each of these rules.
- **Whatever we leave out is recorded with its reason and date,** and nobody opens it again without d's yes (d, 2026-09-26). Some reasons only hold for now, for example that a module hasn't been published yet. These are looked at again when the repo has changed (d, 2026-12-20).
- **A new module in a repo that we already have must not go unnoticed.** d, 2026-12-24: 'we need to fix this gap, or at the very least, the spec must account for it.' There are two forms:
  - **The new module has a folder of its own.** Then its files belong to no module.
  - **The new module is inside the folder of an old one,** for example because that folder is the whole repo. This is worse, because the old module gets a wrong result.

  In the alpha, the component program reports both. Its specification says how, in step 1.
- **Whether a module goes into the main table or into the list of commercial modules isn't something that a program can work out.** d called it 'a wholistic decision' (2026-10-23). The licence counts, and also whether there are production files, and whether the module is only available noncommercially. A program can only collect these facts for d. The exact policy is still open (`STATE.md`).
- **A new repo is a duplicate only if its latest commit is contained in a repo that we already take** (d, 2026-12-28). A fork that somebody has developed further isn't one. d: 'if the new repo has a latest commit that isn't contained in the other repo, its not a duplicate.'
- **If several modules share a folder, whoever adds such a module names its files.** d found this complex and asked whether our current practice has a precedent (2026-12-23). It does: this is already done today.

## Proposal, not decided

`modules` works out once, for all files, what each file is for a module. Each function then decides for itself whether it can use the file.

| Question | Who answers it |
|---|---|
| Which module does the file belong to? Is it current, an older version, a backup or an identical copy? | `modules` |
| Can I use this file for my result? | each function for itself |

- **An example:** a board without components belongs to the module, but `components` can't use it.
- **What `modules` needs for this:** only the paths, the fingerprints and our own decisions. It doesn't open any file.
- **What else would move here:** the report on boards and schematics that nobody has decided about.
- **What it solves:** all functions give the same answer, so three of the [overlaps in the overview](../README.md#where-functions-still-overlap) would be gone.
- **What it doesn't solve:** it doesn't make sure that the files fit together. If a maker changes only the board, the panel of version 1 is still the right one for the board of version 2.
- **What it costs:** `components` would then depend on `modules`, which needs a specification of its own first. The alpha doesn't depend on this proposal.

## Proposals for updates without an agent, not decided

These follow from [the second rule for all functions](../README.md#a-second-rule-routine-updates-run-without-an-agent) (2026-12-28).

- **A person only sees the unclear cases.** The program collects what somebody needs to decide them. [The notes on `checking`](../checking/spec.md#proposals-not-decided) say how such a question is shown, and which ones come first.
- **`crawler` reports each completely new repo to `modules`.** The component program can't do this: it only reads repos that already have a module in our list, so it never sees a new one.

## What isn't solved

- **Some folders in makers' repos were never looked at,** and no list says so. [Issue 18](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/18) has the folders found so far. One cause is that the search for modules only knows certain file types and ignores all others without a message. Another is that two of our lists of file types have drifted apart. By [the rule for all functions](../README.md#one-rule-for-all-functions), there should be only one such list.
- **Some modules have their boards in another repo than the one in our list of modules,** and one module has them in two other repos ([issue 16](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/16)). `places.tsv` has only one local repo for each module.

- **Four scripts find out from an agent's sentence which module a folder belongs to.** For example, they search 'part of the LittleBen row' for the name of the module, and they can come to different answers. `modules` will work it out instead ([overview](../README.md#scripts-that-still-read-sentences-by-agents)). In a trial on 2026-12-28 with the 121 folders in `data/skip-panels.tsv`, `data/module-files.tsv` gave the same module for 81, and the position of the folder for 38 more. **Still missing:** a rule that recognises old versions and backups, because neither of the two shows that.
- `data/skip_panels.py` passes over too many lines of `data/skips.tsv`. `NOT_CURRENT` in line 15 looks for `older` without a word boundary, so it also finds it in 'folder'. At least 9 lines that name a panel folder are affected (found on 2026-12-28 with 695e1ca37). The correction changes `data/skip-panels.tsv`, which the component program reads, so it needs a complete run.

## What isn't decided

- **Whether the program recognises modules by itself,** by the rules for it, and only leaves the unclear cases open. d, 2026-12-27: 'instructions about recognizing modules, which is a job that, as I understand it, only the `modules` program is supposed to do'. The aim of [updates without an agent](../README.md#a-second-rule-routine-updates-run-without-an-agent) speaks for it too. Until 2026-12-28, this page said that people decide what a module is. That was never d's decision.
- Which version supports modules that don't come from a GitHub repo, and which one looks into the other branches of makers' repos. Both are recorded in [the plan of the component program](../components/phases.md#not-decided-yet), but they concern `modules` too.
