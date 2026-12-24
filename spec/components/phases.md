# Component program: phases of development

**Now:** phase 1. [spec.md](spec.md) describes the full version.

| Phase | What we do | Finished when |
|---|---|---|
| 1. Specification | describe the full program | d says that the building can begin |
| 2. Prototype | build all four steps for a few different modules | its results have been compared with the makers' files, and the old scripts have been searched for anything we forgot (d) |
| 3. Full version | all modules, all documents, all four results | every result is as good as today's, or better |
| 4. Switch | the main table and the website use the new results. The old scripts go, and `CLAUDE.md` is updated | d has seen the differences and says yes |
| 5. Improvements | one at a time | |

**The prototype** opens boards, iBOMs and BOMs. It makes the THT/SMD answer and the parts table. Everything is started by hand, and nothing goes to the website.

**The full version** adds schematics, placement files, gerbers, generated BOMs, the assembly grade and the automatic updates. It also reads BOMs in PDFs. Where several modules share a folder, a script writes their files into the module list once, from what is recorded today.

**Ideas for improvements**

- Work out the THT/SMD answer from all documents of a module together (d, 2026-12-23).
- Compare a module's documents with each other, to find mistakes.
- Open files of more drawing programs, such as Altium and DipTrace.
- Decide whether logos should be counted (d).

**Not decided yet:** how answers given by hand pass over to the rules.
