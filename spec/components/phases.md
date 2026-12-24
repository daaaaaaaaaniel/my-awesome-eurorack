# Component program: the three versions

**Now:** the specification is written, and there is no program code yet. d says when the alpha begins.

## Alpha: the whole shape, but rough

- **What it is for:** a rapid prototype that shows whether the whole program works in this shape.
- **What it contains:** it aims at everything on [spec.md](spec.md), so it isn't made smaller on purpose. But parts may still be missing (d, 2026-12-23).
- **Acceptable faults:** wrong values, components that aren't recognised, files that the program fails to open, long runs, and missing parts of the program. The alpha lists what is missing, so that nobody takes a gap for a result.
- **Where its results go:** only into `data/components/`, also the parts table and the generated BOMs. Today's files, the main table and the website stay as they are.
- **Finished when:** the program runs from start to end and shows whether the shape works.

## Beta: as good as today or better, with less work for the computer

- **What it is for:** it replaces today's scripts.
- **What it contains:** everything on [spec.md](spec.md), with the errors of the alpha corrected and its gaps filled. First, the old scripts are searched for anything that the alpha forgot (d, 2026-12-23).
- **Acceptable faults:** a blank with its reason. A wrong result is a fault that gets corrected.
- **Where its results go:** into the main table and onto the website.
- **Finished when:** every difference from today's results is explained, d has seen the differences and says yes, the old scripts are gone, and `CLAUDE.md` describes the new program.

## Full version: what doesn't exist today

- **What it is for:** connecting the parts of all modules with the distributors that sell them.
- **What it contains** (d, 2026-12-23; the list isn't complete):
  - one consolidated list of all parts, each matched to distributors such as Tayda, Digi-Key and LCSC
  - the data and structures for connecting to the APIs of JLCPCB and Digi-Key
- **Its rules** aren't on [spec.md](spec.md). The full version gets a specification of its own, and that also says which faults are acceptable and when it is finished.

The consolidated list isn't the parts table. The parts table has one line for each group of equal components in each file. The consolidated list has one entry for each real part, however many modules use it.

## Not decided yet

- How THT/SMD answers given by hand pass over to the rules. The beta needs this.
- Whether the THT/SMD answer should come from all documents of a module together (an idea of d's), and whether logos should be counted.
