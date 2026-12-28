# Checking: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`checking` makes sure that mistakes are found before results are published, and that d sees everything that needs a decision in one place. d, 2026-12-24: 'yes, `checking` should be a program too'.

These things come together here:

- boards and schematics that nobody has decided about
- missing files that have to be downloaded
- file extensions that no list knows
- answers that have changed
- the check whether the alpha has worked

## What is settled

These rules stand in `CLAUDE.md`, most of them under 'Working habits', and a specification of `checking` has to account for them. Some of them name today's scripts. What counts is the purpose of the rule, not the script.

- **A full check comes before anything is published.** `main` and the website change only after a full check, and only with d's yes (d, 2026-12-22). `CLAUDE.md` says what a full check is.
- **How much is checked depends on what has changed,** from a few test modules up to every module (d, 2026-12-22).
- **If a result is wrong, the rule that caused it is corrected,** so that other modules profit too. A single module is corrected by hand only if it is a true exception, or if changing the rule would cost more or risk more than it solves. Each correction by hand is recorded with its evidence, with what the program says, and with the reason why the rule wasn't changed (d, 2026-12-22).
- **Answers given by hand are compared with those of the program.** The program never changes them (d, 2026-12-23).
- **Nobody guesses what only d can decide.** The question is written down, and the work on that module waits (d, 2026-09-26).

For the component program, d has also decided that somebody looks at every changed answer before it is published. [Its plan](../components/phases.md) describes this for the beta.

## Proposals, not decided

- **There are two kinds of problems, and they are found in different ways:**

  | Problem | How it is found |
  |---|---|
  | A function notices it, for example a file that it can't read | The function reports it in its own outcome. `checking` brings these reports together |
  | No function notices it, for example a misread value | An agent compares samples with the makers' documents. `checking` says which samples, and keeps what was found |

- **`checking` works out no fact about a module.** It compares the new results with the last ones that were checked, and shows what is different. If it worked out an answer itself, two functions would do the same work.
- **It decides nothing and corrects nothing.** A decision goes to the function that it concerns. For example, a new board is entered in `places.tsv`.
- **A missing report is a problem too.** If a function didn't run or didn't report anything, `checking` names it. Otherwise, 'no report' would look like 'no problems'.

These proposals are about [updates without an agent](../README.md#a-second-rule-routine-updates-run-without-an-agent) (2026-12-28):

- **If it is unclear whether something is a new module, the question is shown once.** This isn't about every new module, only about the cases that [`modules`](../modules/spec.md#what-isnt-decided) can't settle by its rules. The question is shown again only if something about it has changed. Until somebody has decided, it stays in the list of open questions. It says:
  - the date when it was first seen
  - the files
  - what was decided about them before, if anything
  - the one thing that is open
- **Drawings in the same folder are one question,** for example a board and its schematic.
- **A drawing that appears inside the folder of a known module is looked at first.** The component program already uses it for this module, so the module's result may be wrong now. A drawing in a folder that belongs to no module can wait, because it changes no result.
- **If nothing is open, a run ends without any message to an agent.**

## What isn't decided

- How we recognise whether the alpha has worked, and who looks at which results. [The plan of the component program](../components/phases.md#not-decided-yet) has this question.
- Whether `checking` stops a publication by itself when something is open, or only shows it.
- Which checks still need an agent in a routine update. This page names two: somebody looks at every changed answer of the component program, and an agent compares samples with the makers' documents. Neither of them fits the aim of [updates without an agent](../README.md#a-second-rule-routine-updates-run-without-an-agent).
- What d gets to see: a page, a list or something else.
- Which version of the component program needs `checking` first. The alpha doesn't need it, because it writes its own report.
- When an answer given by hand is no longer needed. [The overview](../README.md#what-has-no-place-in-this-overview-yet) has this question, because it concerns several functions.
