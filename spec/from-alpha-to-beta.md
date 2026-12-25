# From alpha to beta

This page is for whoever turns a working alpha into a finished beta. It holds for every program in this project. It gives guidance and reasons, but no single cases. What belongs to one program only, such as its known faults and what its beta adds, stands on that program's own page, for example in [phases.md](components/phases.md).

## What changes when the beta begins

| | Alpha | Beta |
|---|---|---|
| What it has to show | that the program runs from start to end, whether its shape works, and which rules are wrong | that it can replace what we use today |
| A wrong result | is recorded | gets corrected |
| A blank with its reason | is fine | is acceptable, but 'we should aim to reduce the number of blanks' (d, 2026-12-24). A guess is still worse than a blank |
| What gets corrected at once | only what keeps the program from getting to the end, or hides whether its shape works | everything, in the order below |

It's easy to judge an alpha as strictly as a beta. But correcting every fault at once delays the moment when the whole program runs for the first time, and only then does it show which faults matter.

## Before the first correction

1. **Archive the alpha.** Its spec, its crutch and its word lists get `-alpha` in their names and never change again. The beta begins with copies of all three (d, 2026-12-24).
   - All three belong together. An archived spec that links to a changed crutch describes a program that never existed.
   - Don't change any rule in the same step. Then the two versions can be compared line by line from the beginning.
2. **Run the program once on everything, with complete input.** If files are missing, nobody can tell which faults come from the rules and which from the input. Whoever corrects rules at this point may correct the wrong ones.
3. **Compare the results with the old ones, and sort the differences by their cause, not by module.** A cause can be a rule, the code, the input, or a mistake in the old results.

## Who is right when two results differ?

**The maker's documents decide, and not the old results** (d, 2026-12-23). The old results are something to measure against, but not the goal. 'It's a significant error to treat the present state as the ideal version' (d, 2026-12-23).

- **The old result can be the wrong one.** A difference isn't a fault of the new program until somebody has looked it up.
- **The same result doesn't prove that the program is right.** It can be right for the wrong reason, and then the same fault leads to a wrong result elsewhere.
- **Results worked out by hand from the spec** show whether the program follows the spec. They don't show whether the spec is right.
- **Look into the file itself, not at what a program says about it.** An error message shows what the program believes, and that can be the mistake. A rule that is made from the message alone can be wrong.
- **Say how you know it.** 'Right' and 'wrong' need a place in a document, or a decision by d. If the documents don't settle it, only a person can decide.

**Two questions help with unclear cases:**

- **What would a person conclude** who knows none of our rules, but has all of the module's documents in front of them? For d, that is the 'true' evaluation (2026-12-24). A person takes what is missing in one document from another. The program doesn't have to imitate a person, but its answer should stand up to that comparison.
- **What is the answer for?** If it's clear what somebody does with the answer, many unclear cases settle themselves, without a special rule for each. But keep two things apart: either the documents show that several things are possible, or they don't say anything. In the second case, the answer stays open.

## Which fault comes first?

'First, I want the easiest fix. Later, I want the best fix.' 'Progress should drive towards the fast fixes first and the challenging ones later' (d, 2026-12-24).

- **Why not the best fix at once?** The first aim is to be as good as what we have today. If every fault waits for its best solution, the beta is never finished.
- **Among the fast fixes,** take those first that correct wrong results, and then those that help the most modules.
- **Try out an idea before you write it down as a rule.** The results of the last run are often enough for that, and it takes minutes. An idea that sounds as if it would settle many cases can turn out to settle only a few.
- **Also try it on cases whose right answer is known.** That shows whether the idea is right, and not only how much it settles.
- **Write down what the trial showed,** also if the idea isn't used. Otherwise, somebody tries it again. Each program has a page for this, for example [trials.md](components/trials.md).
- **Numbers decide the order, not what is right.** A rule can be right even if it settles only a few cases today.

## The workflow for one fault

The workflow is d's (2026-12-24), with a few additions.

1. **Pick a fault that can be fixed.** Modules with the same fault for the same reason are one fault.
2. **Find the easiest fix for the cause.** An exception for a single module isn't a fix, because the next module with the same cause is wrong again.
3. **Is a better fix already known?** If it takes about as long, use it. If not, write it down in one line beside the easy one (d, 2026-12-24). Otherwise, nobody knows later which fixes were meant to be temporary. The same holds when a better fix appears later.
4. **Decide where the fix belongs:** in the spec, in the crutch, in a word list, only in the code, or in several of these. [This guide](evaluating-a-spec.md#what-belongs-in-the-spec-and-what-in-the-crutch) helps. Use it for every new rule, also for one that a reviewer proposes. Otherwise, patterns get into the spec unnoticed and have to be moved later.
5. **Change the page first, then the code.** If the code comes first, the page soon describes another program. If the page has examples that serve as a test, add one for the fault. Then the test shows if a later fix brings it back.
6. **Test it** (see below). If the fix doesn't work, go back to step 2.
7. **Take the fault off the list of known faults,** and go on with the next one. A fault that isn't fixed yet stays on the list, also if nobody is working on it.

If a fault needs a decision from d, write down the question and go on with the next fault, so that nothing has to wait.

**The crutch may stay.** It should become less necessary, because 'a better spec means less reliance on the crutch'. But that is an aim. A beta that is as good as the old program is finished, even if it still relies on the crutch nearly as much as the alpha. Only the version after it has to do without a crutch (d, 2026-12-24).

## How much to test

A fix can repair one module and break another. Testing everything each time can be too slow, and testing only the affected modules misses what nobody expected. d prefers a mix: the affected modules and a sample of the others (2026-12-24). How much that is depends on what the fix changes:

| What the fix changes | What gets tested |
|---|---|
| only how results are worked out from what is already saved | everything, because that is fast |
| how files are read | the modules that it can affect, and a sample of the others with files of every kind |
| several fixes together, and before the beta is finished | everything |

- **Look at the data behind the answers too.** An answer can stay right although the data that it is made from gets worse. Another result that uses the same data is then wrong, and nobody notices.
- **Look at every answer that changes,** also at those that seem to get better.
- **From time to time, compare a run from nothing with a repeated run.** Both have to give the same results. This shows faults that come and go. Normal tests miss them, because the next run can repair such a fault by itself.

## Who does what

- **One session keeps the pages, and another one writes the code from them.** The one with the code asks when a rule is missing or unclear, and doesn't fill the gap silently. So we notice when a page can't be understood by itself. The cost is some back and forth.
- **Whoever checks the results hasn't written them.**
- **The old program may show what the new one has forgotten,** but nothing is copied from it. Otherwise, its faults move along.

## When is the beta finished?

- It is 'at parity or superior to the old codebase' (d, 2026-12-24). That means (agreed with d, 2026-12-25):
  - **No right result gets lost.** If the old scripts had a right answer, the new program has it too. More good answers elsewhere don't make up for a lost one.
    - **An answer that a person worked out stays** (d, 2026-12-25), with a note that a person decided it and what it is based on. Some right answers come from something that the program can't read, such as a drawing. If the program has no answer there, its blank doesn't replace the person's answer, so nothing is lost.
    - **This doesn't excuse a fault** (the coordinator's reading, not d's words). If the program can read the document but gets it wrong, that is still a fault. And if it finds another answer than the person, that is a difference like any other: somebody explains it, and the maker's documents decide.
  - **There are no new wrong results.** If the old and the new result differ, [the maker's documents decide](#who-is-right-when-two-results-differ) which one is right.
  - **Each kind of result is judged separately.** Better results of one kind don't make up for worse ones of another kind. The program's own page says which kinds it has.
  - **The details count too,** not only the final answer. A right answer can be made from wrong data.
  - **It works reliably.** It isn't slower than the old scripts, two runs with the same input give the same results, and it says so if it couldn't read something.
- Every difference from the old results is explained, d has seen the differences, and d says yes.
- Each program can add its own conditions on its own page.
