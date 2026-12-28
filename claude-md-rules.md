# What belongs in CLAUDE.md, and what doesn't

Read this page before you change `CLAUDE.md`. It records what d decided about the file, and why, so that nobody has to work it out again. The next steps of the revision are in `claude-md-plan.md`.

**Why it matters:** every session reads all of `CLAUDE.md` before it does anything. The old file 'became bloated because it was trying to do too much' (d). Then rules get missed, and old ones stand beside new ones.

## Ask these questions about every sentence

Ask them in this order.

1. **Does every session need it, whatever its job is?** If only some sessions need it, it mustn't stand among the rules for everybody. This also holds for an important rule, and for a fault that a test has just found. There are two good places:
   - **a section of `CLAUDE.md` that says in its first line who has to read it, and when.** No session can miss it, but every session loads it.
   - **a page of its own,** with a pointer in `CLAUDE.md` that says when to read it. That keeps the file short, but a session has to open the page.
2. **Is it an instruction?** A description, a wish, a reason or a piece of history doesn't tell a session what to do.
3. **Is this the only place that says it?** The same rule in two places will differ one day.
4. **Is it true today, and will it stay true?** No old counts, and no correct ones that will go out of date. A limit such as 'at most 15 modules in one go' is a rule and not a count.
5. **Does it make the work easier if somebody follows it?** An instruction that makes the work harder does more damage than one that is missing.

## Where everything else goes

| What it is | Where it goes |
|---|---|
| a rule for one kind of work | a section for that work, for example 'When you add modules' in `CLAUDE.md`, or a page of its own. The first line or the pointer says **when** to read it |
| a rule about what the table may contain | the spec of the program that fills it in, or the page about the columns |
| how a script works | the top of the script |
| what an old file is, until it is deleted | `spec/old-scripts.md` |
| a fault or a gap in a program | the page of that program in `spec/` |
| something that a script can enforce | the script |
| a rule for the reviewer | the skill `review-and-steer` |
| history | git |

**What stays:** the rules that no session may break, how sessions work with d and with each other, what `main`, the work branch and `website` are for, and where to find everything else.

## When you take something out

- **Check the new place first.** If the explanation there is wrong or missing, correct that before you point to it.
- **Leave a pointer** that names the file and the place. If the pointer would be longer than the rule, keep the rule.
- **Look for the same problem in the whole file,** and not only in the sentence that somebody named.
- **A rule on another page only helps if the session opens that page.** That is the price of a short file. So a new session tests the change before it goes live, and nobody tells it about the page.

## When you put something in

- **Newer doesn't mean better.** A new rule gets in if it helps the project, also when it contradicts an old one. Then the old one goes in the same change.
- **Quote the sentence word for word** when you ask d about it, or link the exact line.
- **Changes after a test are untested.** Say so before anybody pushes them.

## What d said

Everything above follows from these remarks. The wording above is Claude's, and where the two differ, d's words count.

| Date | What it was about | d's words |
|---|---|---|
| 2026-10-24 | a new section about the installed tools | 'it has never been necessary before, so we shouldn't add it until we have tested it and know we're not adding bloat or introducing problems.' |
| 2026-12-22 | how to make sure that a script is used | 'should it be in CLAUDE.md, or should it be built into the pipeline to force usage of this script?' |
| 2026-12-22 | a text about how something works | 'maybe it doesn't belong in CLAUDE.md because it provides merely a description, not instructions.' |
| 2026-12-23 | a second definition of the full check | 'We don't need redundancy that could introduce drift and stale code.' |
| 2026-12-27 | the rule 'the newer decision counts' | 'It risks letting bad new rules accumulate simply because they are new.' |
| 2026-12-27 | the aim 'Nothing wrong gets into the table' | 'This doesn't belong in CLAUDE.md. Do you understand why?' Claude's answer, which d hasn't corrected: most sessions never fill in a value, the rule belongs to the programs that do, and a wish isn't an instruction |
| 2026-12-27 | the whole file | 'we should keep only essential information that all agents will need to read within CLAUDE.md. Other info should be reorganized so that it can be found in other files, and CLAUDE.md should point to those files so agents know where to look.' |
| 2026-12-27 | how agents work | 'CLAUDE.md should probably contain rules about how I like to work with agents in this project.' |
| 2026-12-27 | what may go live | 'should not contain any instructions that, when followed, would make our future work far more difficult' |
| 2026-12-27 | a set of rules that contradict each other | 'the new CLAUDE.md is written as if the rules form a coherent set. This is misleading because we are in a transition period.' |
| 2026-12-27 | asking for comments | 'please provide the relevant information verbatim or link me to the exact line in question.' |
| 2026-12-27 | taking out a long explanation | 'be sure to record in CLAUDE.md the reference to the relevant file and place that contains the information', and 'verify that its explanation is correct before deferring to it' |
| 2026-12-27 | the length of a reference | 'CLAUDE.md should use the shorter text.' |
| 2026-12-27 | what an old file is | 'it should be recorded somewhere so that agents can make sense of it until it gets deleted', and 'Don't just fix the one sentence. Fix the problem holistically.' |
| 2026-12-27 | counts | 'Accurate current counts shouldn't be part of CLAUDE.md if they will go stale, either.' |
| 2026-12-27 | rules for recognising modules | they are for a job that 'only the `modules` program is supposed to do' |
| 2026-12-27 | the steps for new modules | 'this isn't relevant for all sessions. It probably belongs elsewhere.' |
| 2026-12-27 | the same steps, after Claude had moved them to another page | 'it doesn't need to be out of CLAUDE.md, so long as its nested under a section that the agent is told to read only under specific circumstances.' |
| 2026-12-27 | changes after the tests | 'If we end up making dramatic changes that haven't been tested, we risk damaging the project.' |

**An example.** On 2026-12-27, a test found that a new module could get a false 'no licence', because nothing named the step that reads the README. Claude put that step into `CLAUDE.md`, under 'When you add modules', where the first line says that only sessions that add modules need it. But the list of changes for d showed the step without this heading, so it looked like a rule for everybody. d: 'this correction was a mistake. It didn't belong in CLAUDE.md, it belonged elsewhere, as I already said.' Two things follow from it:

- **Show d the section as well** when you show a change: its heading, and the line that says who has to read it.
- **Look for the page that already has the other steps** before you add one here. In this case it was `spec/components/switch.md`, 'A new module'.
