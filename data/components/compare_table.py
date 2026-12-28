#!/usr/bin/env python3
"""Compare the THT/SMD answers of a run with the column 'components' of data/modules.tsv.

  python3 data/components/compare_table.py [--output FOLDER] [--ids p1,p2]

It has no purpose any more (2026-12-28): the column with the old answers was deleted, and answers.tsv names the answer of the run before
in `previous`. Use diagnose.py to see why an answer has changed. Nobody has decided yet whether this file is deleted.

It read the results in the output folder (default: data/components/current) and writes differences.tsv there: one line for each module
whose answer is different, with both sources and the components that decide. It changes nothing else. It looks
at the program's own answer, never at one that somebody has worked out by hand. It can't say who is right: the maker's document
decides that, not the table."""
import argparse
import collections
import csv
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import CURRENT, read_table, tsv
from solder import IGNORE

FIELDS = 'module repo folder table program source reason documents counts examples other_documents missing unreadable new table_basis'.split()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output', type=Path, default=CURRENT)
    p.add_argument('--ids', default='')
    a = p.parse_args()
    ids = set(a.ids.split(',')) - {''}
    csv.field_size_limit(10**9)
    with open(HERE.parent/'modules.tsv', encoding='utf-8', newline='') as f:
        old = {r['id']: r for r in csv.DictReader(f, delimiter='\t')}
    if 'components' not in next(iter(old.values())):
        sys.exit("compare_table.py: data/modules.tsv has no column 'components' any more, so there is nothing to compare with. "
                 "answers.tsv names the answer of the run before in 'previous'")
    answers = {r['module']: r for r in read_table(a.output/'answers.tsv', output=True)}
    totals = collections.Counter((old[i]['components'] or 'blank', r['program_answer'] or 'blank') for i, r in answers.items())
    different = {i for i, r in answers.items() if (r['program_answer'] != old[i]['components'] or i in ids) and (not ids or i in ids)}
    docs = collections.defaultdict(list)
    for d in read_table(a.output/'module-documents.tsv', output=True):
        if d['module'] in different:
            docs[d['module']].append(d)
    counts, examples = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for r in read_table(a.output/'parts-table.tsv', output=True):
        i = r['module']
        if i not in different or r['used'] != 'yes' or r['component_kind'] in IGNORE:
            continue
        kind = r['kind'], r['component_kind'], r['soldered'] or '?'
        counts[i][kind] += int(r['count'])
        if len([e for e in examples[i] if e[0] == kind]) < 4:
            refs = json.loads(r['references'])
            pads = f" {r['flat_pads']}flat {r['drilled_pads']}drilled" if r['flat_pads'] else ''
            examples[i].append((kind, f"{','.join(refs[:4])}{'...' if len(refs) > 4 else ''} {r['value']} [{r['footprint']}]{pads}{' '+r['marks'] if r['marks'] else ''}"))
    rows = []
    for i in sorted(different, key=lambda s: int(s[1:])):
        r, m = answers[i], old[i]
        used = r['source']
        rows.append(dict(module=i, repo=m['repo'], folder=m['module_dir'], table=m['components'] or 'blank', program=r['program_answer'] or 'blank',
            source=used, reason=r['reason'], documents=r['documents'], missing=r['missing'], unreadable=r['unreadable'], new=r['new'],
            counts=' | '.join(f'{k[0]}: {n} {k[1]} {k[2]}' for k, n in counts[i].most_common()),
            examples=' | '.join(f'{k[1]} {k[2]}: {e}' for k, e in examples[i] if not used or k[0] in used.split(' | ')),
            other_documents=' | '.join(f"{d['kind']} {d['document']} ({d['status']}{', '+d['why'] if d['why'] else ''}{', '+d['gerbers'] if d['gerbers'] else ''})" for d in docs[i]),
            table_basis=m['comp_basis']))
    tsv(a.output/'differences.tsv', FIELDS, rows)
    print(len(answers), 'answers;', len(old)-len(answers), 'modules of the table have none')
    same = sum(n for (x, y), n in totals.items() if x == y)
    empty = totals['blank', 'blank']
    # A blank on both sides isn't a matching answer, so it is counted separately.
    print(same-empty, 'have the same answer as the table;', empty, 'have no answer on both sides;', len(answers)-same, 'are different')
    print(sum(n for (_, y), n in totals.items() if y == 'blank'), 'modules have no answer from the program')
    for (x, y), n in totals.most_common():
        print(f'  {n:5}  table {x:6} program {y}')


if __name__ == '__main__':
    main()
