"""Step 4, last part. What answers.tsv says about a module, apart from the program's own answer."""
from collections import Counter, defaultdict
import json

from common import NOT_KNOWN, Problem, read_table
from parts_table import CLASS, refkey, valkey
from solder import IGNORE, builder_needs, factory_marks, marks_of

NUMBERS = 'smd smd_chips tht tht_chips panel_hardware unclear'.split()
ON_WEB_PAGE = 'the documents are only on a web page'
LOOK = 'answer by hand to look at'
DOES_NOT_FIT = "numbers don't fit the answer"


# spec-post-beta.md: What if somebody has worked out the answer by hand?
def by_hand(root):
    """module -> its entry"""
    entries = {}
    for r in read_table(root/'by-hand.tsv',('module','answer','documents','reason','by','changed')):
        if r['module'] in entries or r['answer'] not in ('THT','SMD','both','blank'):
            raise Problem('invalid entry for '+r['module']+' in by-hand.tsv')
        entries[r['module']] = r
    return entries


NO_ANSWER,TEST,OTHER_EVIDENCE,OTHER_ANSWER = COMPARED = ('no answer from the program','same answer, same evidence','same answer, other evidence','another answer')


def same_evidence(program,by_hand):
    """Whether the entry names each document that the program's answer comes from. An archive includes its files"""
    return bool(program) and all(any(d==h or d.startswith(h+'!') for h in by_hand) for d in program)


def final_answer(program,entry,same):
    """The answer that counts, and how the program's own answer fits the entry. The program takes over if both answers and their evidence are the same"""
    if not entry:
        return program,''
    answer = '' if entry=='blank' else entry
    if not program:
        return answer,NO_ANSWER
    if program!=answer:
        return answer,OTHER_ANSWER
    return answer,TEST if same else OTHER_EVIDENCE


def with_entry(program_answer,documents,entry):
    """The fields of answers.tsv that depend on the entry. `documents`: those that the program's answer comes from"""
    if not entry:
        return dict(answer=program_answer,by='program',program_answer=program_answer)
    answer,compared = final_answer(program_answer,entry['answer'],same_evidence(*(t.split(' | ') if t else [] for t in (documents,entry['documents']))))
    return dict(answer=answer,by='program' if compared==TEST else entry['by'],program_answer=program_answer,reason_by_hand=entry['reason'],compared=compared,
                look='changed or not there any more: '+entry['changed'] if entry['changed'] else '')


# spec-post-beta.md: What is in answers.tsv? (The numbers of components)
def field_of(kind,solder,needed,answer):
    if solder=='SMD or THT':
        solder = {'THT':'THT','SMD':'SMD','both':'SMD'}.get(answer,'unknown')
    elif solder=='unknown' and answer=='THT':
        solder = 'THT'              # only the gerbers can have shown it, and they show it for the whole board
    if not needed or solder not in ('SMD','THT'):
        return 'unclear'
    return 'smd' if solder=='SMD' else 'panel_hardware' if kind=='panel hardware' else 'tht'


def once(documents):
    """The same component in several documents: a Counter of (field, kind) for each of them. It counts once, as in solder.overlap()."""
    if len(documents)==1:
        return documents[0]
    size = max(d.total() for d in documents)
    result = Counter()
    for field in ('smd','tht','panel_hardware'):
        result += max(({k:n for k,n in d.items() if k[0]==field} for d in documents),key=lambda d:sum(d.values()))
    if result.total()>size:         # one says SMD and the other THT
        result = Counter()
    result['unclear',''] += size-result.total()
    return result


def tally(rows,answer):
    """(field, kind) -> number, for the rows that the program has counted for its answer"""
    by_doc = defaultdict(list)
    for row in rows:
        by_doc[row['document']].append(row)
    factory = {doc:factory_marks(group) for doc,group in by_doc.items()}
    total,named = Counter(),defaultdict(lambda:defaultdict(Counter))
    for row in rows:
        refs = json.loads(row['references'])
        facts = json.loads(row['variants']) if row['variants'] else [[row[k] for k in CLASS]]*max(1,len(refs))
        # The number of references counts. Without references and without a known quantity, it is one component.
        each = 1 if refs or row['quantity']==NOT_KNOWN else int(row['count'])
        for i,(kind,solder,*_) in enumerate(facts):
            if kind in IGNORE:
                continue
            what = field_of(kind,solder,builder_needs(kind,solder,marks_of(row),factory[row['document']]),answer),kind
            # Each board has its own `R1`. In all other documents, the same reference and value is the same component.
            if refs and refkey(refs[i]) and row['kind']!='board':
                named[refkey(refs[i]),valkey(row['value'])][row['document']][what] += 1
            else:
                total[what] += each
    for documents in named.values():
        total += once(list(documents.values()))
    return total


def component_numbers(total):
    def count(field,*kinds):
        return sum(n for (f,kind),n in total.items() if f==field and (not kinds or kind in kinds))
    chips = count('tht','chip')
    # A chip and its socket are one component for the reader.
    sockets = count('tht','chip socket')
    return dict(smd=count('smd'),smd_chips=count('smd','chip'),tht=count('tht')-min(chips,sockets),tht_chips=chips,
                panel_hardware=count('panel_hardware'),unclear=count('unclear'))


def fits(answer,total):
    """Do the numbers fit the program's answer?"""
    n = component_numbers(total)
    if answer=='THT':
        return not n['smd']
    if answer=='SMD':
        return (n['smd']>0 and not n['tht_chips'] and not total['tht','chip socket'] and n['tht']-total['tht','transistor']<=5)
    return answer!='both' or n['smd']>0 and n['tht']>0


# spec-post-beta.md: Which grade does the whole module get?
def module_grade(boards):
    """`boards`: the module's lines in grades.tsv. Returns the grade, and the reason if there is none."""
    without = [': '.join(filter(None,[b.get('board',''),b.get('reason','')])) for b in boards if not b.get('grade')]
    if without:
        return '',' | '.join(without)
    # From worst to best (d, 2026-12-28). `no-smd` is neither.
    grades = {b['grade'] for b in boards}
    return next(g for g in ('needs-cleanup','parts-identified','cpl-ready','no-smd') if g in grades),''
