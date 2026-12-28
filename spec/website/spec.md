# Website: first notes

**This page is a collection of notes about a function that isn't designed yet, so nobody should build from it.**

## What it is for

`website` shows the modules, their details and their documents. By [the rule for all functions](../README.md#one-rule-for-all-functions), it works nothing out itself. It shows what the other functions have saved.

## What is settled

- **It is published only after a full check, and only on d's own yes** (d, 2026-12-22).
- **A generated BOM is marked as ours,** never as the maker's. If both exist, they stand beside each other (d, 2026-12-22).
- **Components on the back of a board aren't shown as a problem** (d, 2026-09-28).
- **The search box already has a specification of its own,** with d's rules from 2026-12-23. It is `site/SEARCH.md` on the branch `claude/site-component-search-6b6c73`, which isn't merged yet. The search also reads the parts table. **Its branch still reads the old one,** `data/part-observations.tsv`, which will be deleted ([step 9 of the plan](../components/switch.md#the-order-of-the-steps)). Before the branch is merged, the search has to use the parts table of the component program, `parts-table.tsv`. That table isn't in git, because it is too big and can be made again at any time. So somebody has to decide how the website gets it.

- **A sentence can't be wrong without anybody noticing** (d, 2026-12-27: 'why is so much of the text wrong?'). `site/build.py` takes every sentence about the assembly from one table, by everything that decides whether it is true. If a case isn't in the table, the build stops and names the module. `site/smt_test.py` goes through all situations that the component program allows, also those that no module has today. **Two gaps are left,** and no module has either of them today (checked on 2026-12-27). First, if the program itself answers `THT` because all SMD parts are optional, it doesn't count them, and `answers.tsv` doesn't say that they exist. If no board has a grade either, the page would say 'every part is through-hole'. To close this gap, the program has to write into `answers.tsv` that it left optional SMD parts out. Second, if the program counts SMD parts by mistake and somebody enters `THT` by hand, the page would say 'SMD parts optional', although there are none. The website can't tell this from real optional parts.

- **Evidence belongs on the pages for visitors, our own remarks don't** (d, 2026-12-28). `data/public_text.py` says which text belongs where, and `site/build.py` stops if a visitor would read our internal wording.
- **There is one website, with a developer mode.** d, 2026-12-28: 'a developer version that includes information for me to look at, like a debug interface to help me spot issues', and 'maybe there's just one live version of the website, and if i add something special to the URL or if I flip a toggle box i can enter developer view mode?' `?developer` at the end of any address turns it on. It then shows `for_developers`, what our programs couldn't settle, and a list of everything to look at. The top of `site/developer.py` on the branch `website` explains how it works. `site/developer_test.py` makes sure that no page for visitors contains such a text.
- **Visitors see only the name of the maker, not how we know it.** d, 2026-12-28: 'this doesn’t need to be displayed on the website at all. just display the name without repeating the justification', and 'or it can remain in the developer view. that’s fine too.' So `creator_basis` is shown only in developer mode.

## What isn't done yet

- **Nothing checks whether a panel drawing shows the whole panel.** The page of a module without photos shows the first drawing from `data/panel-files.tsv`. For ltrooney's Sequencer (p70), the picture is only a small part of the drawing, and in Passive Multiple (p69) the title is cut off. The makers' drawings are complete, so our small pictures cause it. They are made by the service wsrv.nl. We tell it to cut away the empty page around the drawing (`trim=10` in `site/build.py`), and for p70 it also cuts away the thin gray outline and most of the panel. `trim=1` doesn't help. Without `trim`, the whole panel is there, but tiny on a large page. For p69, the service probably uses another, wider font, but nobody has checked this. The page links the maker's drawing itself, so visitors can still see all of it.
- **The list for developers repeats a question for every module that it is about** (2026-12-28). `developer.html` has one line for each line of `data/to-look-at.tsv`, and a question about a shared folder has one line there for each module. So the question about p142 is on the list 45 times, once for each module in the repo `odeliy/schema-cave`. The list has 186 lines for 138 questions. One line that names all the modules would be enough. On the pages of the modules, this causes no repetition.

## What isn't decided

- **Which results the website has to read.** This has to follow from what the website is for, not from what today's script does. d, 2026-12-24: 'You justified it with evidence about today's script. My claim was about the spec. They are not necessarily the same.' So the first question is who uses the website, and what they want to find out there.
- **Whether it shows files from our backup when a maker has deleted them.** [The notes on the backup](../backup/spec.md#what-isnt-decided) say what has to be settled first.
- **What the page of a module shows if the same panel is there in several file types** ([issue 17](https://github.com/daaaaaaaaaniel/my-awesome-eurorack/issues/17)).
