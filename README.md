# Archive

This branch keeps old work that is no longer used but could be interesting to look at again: designs that weren't chosen, trials and sample pages.

- **Nothing here is current.** The table is made on the branch `claude/work-handoff-chat-i8tz65`, and the website is published from `website`.
- **This branch is never merged into another branch.** Scripts and the website don't use it.
- Each item is an exact copy of the last version on its old branch. The steps in between are not kept.

## What is here

| Folder | What it is | Made | Why it was set aside | Old branch and last commit |
|---|---|---|---|---|
| [`layout-mockups/`](layout-mockups/) | Layouts for the module pages, each shown with Helium and some with Plaits: A (viewer first), B (build steps), C (compact datasheet), D and two earlier versions of D, and the layout used at that time | 2026-09-28 | D was chosen and is used on the website. A, B and C were not. | `layout-mockups`, 7d83589a7 |
| [`website-js/`](website-js/) | A trial in which the visitor's browser builds the module pages from data. `docs/` is the finished site with about 1,000 module pages, and `site/` is the code that made it | 2026-09-28 | It was never put on the website. Its photo gallery and the light grey background behind drawings were copied to the live site. Visitors without JavaScript saw only a title, the maker and a link. | `website-js`, d954d69d8 |
| [`derived-bom-samples/`](derived-bom-samples/) | One page with ten sample parts lists, made from schematics | 2026-09-28 | It was made to judge the idea. The parts lists are now in `data/derived-boms/` on the work branch. | `derived-bom-samples`, e835e0479 |
| [`readme-links-preview/`](readme-links-preview/) | One page showing the links found in the makers' READMEs, per module | 2026-09-28 | It was made to check the links. `data/readme_links_preview.py` on the work branch can make a new one. | `readme-links-preview`, 2ac577501 |

## How to look at the pages

GitHub shows web pages as code. To see them as pages, download this branch and open one of these files in a browser:

- `layout-mockups/index.html`
- `website-js/docs/index.html`
- `derived-bom-samples/samples.html`
- `readme-links-preview/readme-links-preview.html`

Photos, schematics and boards are loaded from the internet, so some may be missing if a maker has moved or deleted them. In `website-js`, the list "More by this maker" stays empty when a page is opened straight from a folder; it needs a web server.

The code in `website-js/site/` can't run on its own. It needs the data files of that time, which are in the history of the `website` branch around commit f388c2e7a.

## Adding something

Put each item in its own folder, named after its old branch, and add a line to the table above: what it is, when it was made, why it was set aside, and the old branch with its last commit. Work that still has to be finished doesn't belong here.
