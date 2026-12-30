# How to evaluate a spec

This page helps to decide whether a specification in this folder is good enough to build from, and what to improve if it isn't. It is meant for the author of a spec and for anybody who reviews one. The questions come from d's feedback on the first spec, the one for the component program (d, 2026-12-24). The quotes are d's.

## Eleven questions

1. **Can d use it?** Take questions that d has asked, or would ask, and look for the answers as somebody who doesn't know the page. If the answers are hard to find, the spec is 'unreadable and unusable', even if everything in it is right. In the end, only d can answer this question.
2. **Is it as simple as it can be?** If a spec is too complex, 'it needs to be communicated more concisely and using better rules'. A new arrangement doesn't help. Look for rules that follow from another rule, and for rules that need exceptions. Often a simpler question makes a rule unnecessary. Purpose and context are worth their length, repetition isn't.
3. **Does every rule have a reason of its own?** The reason has to hold even if the old scripts had never existed. That something works this way today is an explanation, not a justification.
4. **Does every text correspond to code?** 'A change to any text will correspond to a clear part of the code that needs to be changed.' If the same rule stands in two places, somebody can change one and forget the other. A word list or a table counts as a place too. If two builders would write different programs from the same text, the text is unclear.
5. **Is the language unambiguous?** Each sentence says who does what, when and why. Each word has one meaning, and each thing has one name. The rules say what counts, and patterns for recognising it are kept apart from them (see [the guide below](#what-belongs-in-the-spec-and-what-in-the-crutch)).
6. **Are the assumptions stated?** Look for 'a hidden, covert assumption that ought to be stated directly'. It is often something that the author finds obvious. Look at what the program needs before it can start: do these files exist, where are they, and who makes them?
7. **Are the gaps recorded?** 'Its important to record gaps when they are uncovered and leave them recorded until they get resolved.' A gap can be recorded without a solution.
8. **Is it right for its version?** A prototype needs the whole shape, and errors in its rules are acceptable. A missing or unclear shape isn't. A version that replaces something needs more.
9. **Does it say how we recognise whether the program has worked?** Somebody has to look at certain results and know what they should show. Otherwise the program is finished, and nobody knows whether it is good.
10. **Which step of a routine update still needs an agent or a person, and why?** The aim is 'minimal agent reliance' (d, 2026-12-28, [the second rule for all functions](README.md#a-second-rule-routine-updates-run-without-an-agent)). The spec names each such step with its reason. If the only reason is that the program can't do it yet, that is a gap, and it is recorded.
11. **Does every column have a reason?** Begin with what is needed, not with what the program happens to know. 'Could be useful' isn't a reason. (Proposal, belongs to [the third rule for all functions](README.md#a-third-rule-every-column-has-a-reason))

## What belongs in the spec, and what in the crutch?

A spec says what counts, and why. A page of patterns, such as [crutch-post-beta.md](components/crutch-post-beta.md), says how the program recognises it. This is a guide and not a rule. 'There are all sorts of possible exceptions' (d, 2026-12-24), so look at each case by itself.

- **A good first question:** Would this sentence still be right if somebody found a better way to recognise the thing? If yes, it says what counts, and belongs in the spec. If no, it's one way of recognising it, and belongs in the crutch.
- **A shortcut:** does the sentence prescribe specific symbols, words or limits to match? Then it usually belongs in the crutch. This question is itself a crutch: it is quick to use and right most of the time, but sometimes wrong. For example, `dnp` is a specific symbol and still belongs in the spec.

| Case | Could there be a better way to recognise it? | So it belongs in |
|---|---|---|
| Only the newest version counts | The sentence stays right in any case | spec |
| `v2` and `rev3` are versions | yes | crutch |
| `dnp` in KiCad | no, KiCad defines it | spec |
| The colon after a library name | yes, because other programs may write it differently | crutch |

This is where different kinds of sentences usually belong:

| What it is | Where it usually belongs | Example |
|---|---|---|
| What counts, and why | spec | A backup is left out if its original is there |
| A symbol that a file format defines | spec, because it can't mislead | `pcbdata` in an iBOM |
| A symbol, word or limit for recognising something | crutch | 'Most cells' means more than half of them |
| A long list of words with their meanings | word list | `0805` means SMD |
| What a pattern gets wrong | crutch, with the pattern | A front panel with another name isn't recognised |
| Another known fault, or an open question | `phases.md` | Assembly templates count as boards |
| An example that only illustrates a rule | wherever the rule is | `R11` |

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
