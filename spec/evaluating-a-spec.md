# How to evaluate a spec

This page helps to decide whether a specification in this folder is good enough to build from, and what to improve if it isn't. It is meant for the author of a spec and for anybody who reviews one. The questions come from d's feedback on the first spec, the one for the component program (d, 2026-12-24). The quotes are d's.

## Nine questions

1. **Can d use it?** Take questions that d has asked, or would ask, and look for the answers as somebody who doesn't know the page. If the answers are hard to find, the spec is 'unreadable and unusable', even if everything in it is right. In the end, only d can answer this question.
2. **Is it as simple as it can be?** If a spec is too complex, 'it needs to be communicated more concisely and using better rules'. A new arrangement doesn't help. Look for rules that follow from another rule, and for rules that need exceptions. Often a simpler question makes a rule unnecessary. Purpose and context are worth their length, repetition isn't.
3. **Does every rule have a reason of its own?** The reason has to hold even if the old scripts had never existed. That something works this way today is an explanation, not a justification.
4. **Does every text correspond to code?** 'A change to any text will correspond to a clear part of the code that needs to be changed.' If the same rule stands in two places, somebody can change one and forget the other. A word list or a table counts as a place too. If two builders would write different programs from the same text, the text is unclear.
5. **Is the language unambiguous?** Each sentence says who does what, when and why. Each word has one meaning, and each thing has one name. The rules describe what counts and are mostly 'symbol-agnostic'. Specific symbols to match usually belong on a page of patterns, such as [crutch.md](components/crutch.md). But that is a guide and not a rule, so look at each case by itself.
6. **Are the assumptions stated?** Look for 'a hidden, covert assumption that ought to be stated directly'. It is often something that the author finds obvious. Look at what the program needs before it can start: do these files exist, where are they, and who makes them?
7. **Are the gaps recorded?** 'Its important to record gaps when they are uncovered and leave them recorded until they get resolved.' A gap can be recorded without a solution.
8. **Is it right for its version?** A prototype needs the whole shape, and errors in its rules are acceptable. A missing or unclear shape isn't. A version that replaces something needs more.
9. **Does it say how we recognise whether the program has worked?** Somebody has to look at certain results and know what they should show. Otherwise the program is finished, and nobody knows whether it is good.

## How to judge

- **Read the spec like somebody who has to build the program tomorrow and knows nothing else.** Take a few invented, awkward cases through the whole program. Wherever you have to decide something that the page doesn't say, you have found a fault.
- **Do this again after you have improved the page.** A correction in one place can contradict a sentence in another.
- **Show the place on the page for every verdict.** A 'yes' without a place doesn't count. Also say what you haven't checked.
- **If you wrote the page, you know what it is supposed to mean,** and that hides its faults. Look hardest at the parts that were changed last and at those that you find obvious. A reader who has never seen the page finds more.
- **Judge the spec by what the program is for,** not by whether it gives the same results as today. Tests are allowed and can show something new, but they don't show which behaviour is right.

## How to improve

| What you have found | What to do |
|---|---|
| Something that a builder can't go on without | Fix it |
| Something that the first version will show anyway | Record it as a known shortcoming |
| Only wording | Leave it, unless the sentence can be misunderstood |
| Something that d has to decide | Name it, and don't decide it silently. If the page needs a rule until then, mark the rule as a proposal |

- Prefer a better rule to an additional one, and taking out to adding.
- Revise the page, don't rewrite it. Account for every rule that changes, moves or goes, because decisions get lost easily.
- Stop when what is left wouldn't change what anybody builds.
