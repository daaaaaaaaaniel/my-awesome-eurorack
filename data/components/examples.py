"""Adapters used by spec/components/spec_test.py."""


import json
import re

import part_numbers
from answers import TEST, component_numbers, final_answer, module_grade, same_evidence, tally
from common import Words, is_number, is_optional, pads
from part_numbers import Footprints, chips_with_socket
from parts_table import Classifier, ref_letters, select_documents
from patterns import another_package, joined_rows, list_rows, name_reason, quantity, references, split_quantities, valkey
from solder import answer_with_optional, bom_is_enough, builder_needs, completed, conclusions, rest_is_tht, settled_by_gerbers
from tables import analyse, number_with_shop

from grades import NOT_ON_BOARD, NUMBERS, Rows, eligible_smd, grade_board, grade_documents, grade_placement, only_elsewhere, same_part, says_which
from results import usable

classifier = Classifier()


def pad_counts(flat, drilled):
    def numbers(s):
        return [k.strip() for k in s.split(',')] if s else []
    result = pads(numbers(flat), numbers(drilled))
    return "{flat_pads} flat, {drilled_pads} drilled".format(**result)


def columns(headings,rows):
    def split(row):
        return [v.strip() for v in row.split(';')] if row else []
    fields = analyse(split(headings),[split(r) for r in rows.split(' / ')],Words())['keys']
    return '; '.join({'part name':'reference'}.get(k,k or '-').replace('_',' ') for k in fields)


def kind(footprint,value,reference,flat,drilled):
    row = dict(footprint=footprint,value=value,flat_pads=flat,drilled_pads=drilled)
    k,s,*_ = classifier.identify(row,reference)
    return ' '.join(v for v in (k,s) if v and v!='unknown')


def kind_by_pads(footprint,value,reference,flat,drilled,description):
    row = dict(footprint=footprint,value=value,flat_pads=flat,drilled_pads=drilled,description=description)
    k,s,*_ = classifier.identify(row,reference)
    return ' '.join(v for v in (k,s) if v and (v!='unknown' or v==k))


def kind_from_description(description,footprint,value,reference):
    k,s,*_ = classifier.identify(dict(description=description,footprint=footprint,value=value),reference)
    return ' '.join(v for v in (k,s) if v and v!='unknown')


def kind_from_title(title,footprint,value,reference):
    k,s,*_ = classifier.identify(dict(title=title,footprint=footprint,value=value),reference)
    return ' '.join(v for v in (k,s) if v and v!='unknown')


def not_a_component(reference,description,marks,connected,component):
    k,s = re.fullmatch(r'(.*?)(?: (SMD or THT|SMD|THT))?',component).groups()
    row = dict(description=description,marks=marks,connected=connected)
    return 'yes' if classifier.not_a_component(row,reference,k,s or '') else ''


def needs(component,mark,panel_marked):
    kind,solder = component.rsplit(' ',1)
    return 'yes' if builder_needs(kind,solder,{mark},{mark} if panel_marked=='yes' else set()) else ''


def joined(rows):
    result = joined_rows([[v.strip() for v in r.split(';')] for r in rows.split(' / ')])
    return ' / '.join('; '.join(r) for r in result)


def complete(component,elsewhere):
    def rows(n,text):
        ref,value,kind,solder = re.fullmatch(r'(\S+)(?: (.*?))?: (.*?)(?: (SMD or THT|SMD|THT))?',text).groups()
        return [dict(document=str(n),kind='BOM',references=f'["{ref}"]',value=value or '',count='1',quantity='',variants='',
                     component_kind=kind,soldered=solder or 'unknown',known_package='no',chip_reference='no',
                     # The first component only has its reference. The others name their kind.
                     kind_by_letters='yes' if n==0 and kind==classifier.letters.get(ref_letters(ref)) else 'no')]
    parts = {(str(n),'BOM'):rows(n,t) for n,t in enumerate([component]+elsewhere.split(' / '))}
    row = completed(parts)['0','BOM'][0]
    return ' '.join(v for v in (row['component_kind'],row['soldered']) if v!='unknown')


def usable_bom(maker,boards):
    unnamed,named = 0,[]
    for item in maker.split(', '):
        if item.endswith(' or a known quantity'):
            continue
        m = re.fullmatch(r'(\d+) without a reference',item)
        unnamed += int(m[1]) if m else 0
        named += [] if m else references(item)
    return 'yes' if usable(set(named),unnamed,references(boards)) else ''


def values(refs,cells):
    groups = [len(references(r)) for r in refs.split(' / ')]
    return '; '.join(v for _,v in split_quantities(groups,cells.split(' / ')))


def same_value(first,second):
    return 'yes' if valkey(first)==valkey(second) else ''


def document(name,fp,points=()):
    kind = next((k for end,k in (('.diy','layout drawing'),('.kicad_sch','schematic'),('.sch','schematic')) if name.endswith(end)),'board')
    return dict(document=name,kind=kind,status='unreadable' if fp=='unreadable' else 'readable',fingerprint=fp,new='no',
                points=points,has_parts=fp!='empty',drawn_on=re.sub('.diy$','',name),components=1)


def selected(docs):
    select_documents(docs)
    return ', '.join(sorted(d['document'] for d in docs if d['used']=='yes'))


def boms_used(boms):
    docs = []
    for text in boms.split('; '):
        name,content = text.split(': ')
        values = {}
        for group in content.split(', '):
            refs,_,value = group.partition(' ')
            values.update({r:{valkey(value)}-{''} for r in references(refs)})
        docs.append(dict(document(name,name),kind='BOM',bom=values,known=0))
    return selected(docs)


def documents_used(documents):
    return selected([document(*p.split(': ')) for p in documents.split(', ')])


def boards_used(boards):
    docs=[]
    for item in boards.split(', '):
        name,refs = item.split(': ')
        docs.append(document(name,name,[(r,'fp','value') for r in references(refs)]))
    return selected(docs)


def left_out(path):
    kind = 'gerbers' if path.endswith(('/','.zip')) else 'board'
    return 'yes' if name_reason(path,kind) else 'no'


def newest(paths):
    return selected([document(p,p) for p in paths.split(', ')])


def listed(components):
    rows=[]
    for name,item in ((name,item) for name,bom in enumerate(components.split(' / ')) for item in bom.split(', ')):
        n,alt,kind,mount=re.fullmatch(r'(\d+)(?: or (\d+))? (.*?)(?: (SMD or THT|SMD|THT))?',item).groups()
        rows.append(dict(document=str(name),references='[]',count=n,quantity=alt or '',
                         component_kind=kind,soldered=mount or 'unknown',variants='',
                         chip_reference='yes' if kind=='chip' else 'no',
                         known_package='no',kind_by_letters='no',marks='',value=''))
    return rows


def concluded(components):
    return conclusions(listed(components))


def rest(components):
    rows = listed(components)
    for i,row in enumerate(rows):           # no component is in two of the BOMs
        row['references'] = json.dumps([f'X{i}_{n}' for n in range(int(row['count']))])
    return 'yes' if rest_is_tht(rows) else ''


def answer(components):
    return concluded(components)[0]


def answer_with_gerbers(components,gerbers):
    shown={'everything is THT':'no flat pads, but holes for components','flat pad':'at least one flat pad'}
    layers=[dict(kind='gerbers',status='readable',gerbers=shown[gerbers])]
    result,_,possible=concluded(components)
    return 'THT' if settled_by_gerbers(result,possible,layers,1) else result


def with_socket(chips,sockets):
    pattern = r'(\d+) (\S+)(?: with (\d+))?'
    chips = [re.fullmatch(pattern,c).groups() for c in chips.split(', ')]
    sockets = [re.fullmatch(r'(\d+) with (\d+)',s).groups() for s in sockets.split(', ')]
    return ', '.join(chips_with_socket([(name,int(n),int(pins or 0)) for n,name,pins in chips],
                                       [(int(n),int(pins)) for n,pins in sockets]))


def learned(name,boards):
    footprints = Footprints()
    for board in boards.split(', '):
        maker,footprint,shown = re.fullmatch(r'(.*?): (.*) (SMD|THT)',board).groups()
        footprints.add(maker,footprint,shown=='SMD')
    return footprints.learned(name)


def enough(bom,schematic,gerbers):
    return 'yes' if bom_is_enough(listed(bom),listed(schematic) if schematic else [],gerbers=='everything is THT') else ''


def with_optional(everything,needed):
    counts = answer_with_optional(set(everything.split(' or ')),set(needed.split(' or ')))
    return dict(everything=everything,needed=needed).get(counts,'')


def bare_board(value,description,notes):
    k,s,*_ = classifier.identify(dict(value=value,description=description,maker_notes=notes),'')
    return ' '.join(v for v in (k,s) if v)


def from_placement(components):
    rows,n = [],0
    for text in components.split(', '):
        count,kind,number = re.fullmatch(r'(\d+) (SMD|THT|unclear)( with number)?',text).groups()
        for n in range(n,n+int(count)):
            rows.append(factory_row(f'X{n} 10k','placement file',soldered={'unclear':'unknown'}.get(kind,kind),lcsc='C1' if number else ''))
        n += 1
    return grade_placement('p1',rows,[])[0].get('grade','')


def from_list(components,other_document):
    def rows(text,document):
        result=[]
        for part in text.split(', ') if text else []:
            ref,value,how,number=re.fullmatch(r'(\S+) (\S+)(?: (THT|unclear))?( with number)?',part).groups()
            result.append(factory_row(f'{ref} {value}','BOM',document,variants='',description='',soldered={'unclear':'unknown'}.get(how,how or 'SMD'),
                                      lcsc='C1' if number else ''))
        return result
    found=grade_documents('p1',rows(components,'list'),rows(other_document,'other'))
    return ' | '.join(found[0].get(k,'') for k in ('grade','lacking'))


def factory_row(text,kind,document='',**extra):
    ref,value,size,back,mark = re.fullmatch(r'(\S+) (\S+)(?: (\d{4}))?( back)?(?: (not .*))?',text).groups()
    unmarked = mark=='not marked as SMD'
    value = '' if value=='-' else value
    return dict(dict(document=document or kind,kind=kind,references=json.dumps([ref]),value=value,footprint='R_'+(size or '0805'),side='bottom' if back else 'top',
                     marks='' if unmarked or not mark else mark,mounting='' if unmarked else 'SMD',component_kind='other',soldered='SMD'),
                **dict(dict.fromkeys(NUMBERS,''),**extra))


def factory_rows(text,kind,**extra):
    """` / ` separates two documents."""
    return [factory_row(t,kind,f'{kind} {n}',**extra) for n,doc in enumerate(text.split(' / ')) for t in doc.split(', ')] if text else []


def board_grade(board,placement_file,with_number):
    result,_ = grade_board('p1','main.kicad_pcb',factory_rows(board,'board'),factory_rows(placement_file,'placement file'),
                           factory_rows(with_number,'BOM',lcsc='C1'),[])
    return ' | '.join(result[k] for k in ('grade','lacking','remarks'))


def contradictions(board,placement_file,bom,other_board):
    rows,others,boms = factory_rows(board,'board'),factory_rows(other_board,'board'),factory_rows(bom,'BOM')
    _,lines = grade_board('p1','main.kicad_pcb',rows,factory_rows(placement_file,'placement file'),boms,others)
    lines += only_elsewhere('p1','',boms,Rows(rows+others),NOT_ON_BOARD,eligible_smd)
    return ', '.join(l['reference']+' '+kind for l in lines for kind,*_ in l['contradictions'])


def number_fits(value,reference,others):
    """`others`: one value for each of the other makers"""
    known = part_numbers.Known([])
    def row(maker,value):
        return dict(local_repo=maker+'/x',references=[reference],value=value)
    for i,other in enumerate(others.split(', ')):
        r = row(f'maker{i}',other)
        if amount := part_numbers.own_value(r):
            known.values['number'][amount].setdefault(part_numbers.maker(r['local_repo']),other)
    return '' if known.misfit('number',row('own',value)) else 'yes'


def with_answer_by_hand(program,by_hand,same):
    result,compared = final_answer(program,by_hand,same=='yes')
    return (result or 'blank')+', by '+('hand' if compared not in ('',TEST) else 'program')+(': '+compared if compared else '')


def numbers(components,answer):
    rows = []
    for item in components.split(', '):
        n,mount,kind = re.fullmatch(r'(\d+) (SMD or THT|SMD|THT|unknown) (.*)',item).groups()
        rows.append(dict(document='x',kind='BOM',references='[]',count=n,quantity='',variants='',marks='',value='',component_kind=kind,soldered=mount,
                         known_package='no',chip_reference='no',kind_by_letters='no'))
    return ', '.join(f'{k} {v}' for k,v in component_numbers(tally(rows,answer)).items())


def grade_of_module(boards):
    lines = []
    for board in boards.split(', '):
        name,grade = board.split(': ')
        known = grade in ('parts-identified','cpl-ready','needs-cleanup','no-smd')
        lines.append(dict(board=name,grade=grade if known else '',reason='' if known else grade))
    return module_grade(lines)[0]


RUN = dict(number_with_shop=lambda cell:' '.join(number_with_shop(cell) or ()), final_answer=with_answer_by_hand,
           same_evidence=lambda program,by_hand:'yes' if same_evidence(*([d for d in t.split(', ') if d] for t in (program,by_hand))) else '', component_numbers=numbers, module_grade=grade_of_module,
           number_fits=number_fits, pads=pad_counts, references=lambda cell,qty:' '.join(references(cell,quantity(qty))),
           columns=columns, kind=kind, kind_by_pads=kind_by_pads, rest_is_tht=rest,
           kind_from_description=kind_from_description, kind_from_title=kind_from_title,
           completed=complete, usable=usable_bom, values=values, same_value=same_value, joined_rows=joined, not_a_component=not_a_component, builder_needs=needs, documents_used=documents_used, boards_used=boards_used, boms_used=boms_used,
           left_out=left_out, newest=newest, answer=answer,
           answer_with_gerbers=answer_with_gerbers, chips_with_socket=with_socket, learned=learned, grade_from_placement=from_placement, grade_from_list=from_list, says_which=lambda value,description:'yes' if says_which(dict(value=value,description=description)) else '', board_grade=board_grade, contradictions=contradictions,
           another_package=lambda first,second:'yes' if another_package(first,second) else '',
           heading=lambda name:(Words().heading(name) or '').replace('_',' '), is_number=lambda cell:'yes' if is_number(cell) else '',
           list_rows=lambda lines:' / '.join('; '.join(v or '-' for v in (row if row[3] else row[:3])) for row in list_rows(lines.split(' / '))),
           bom_is_enough=enough, bare_board=bare_board, is_optional=lambda cell:'yes' if is_optional(cell) else '', answer_with_optional=with_optional,
           same_part=lambda first,second:'yes' if same_part(*(['' if v=='-' else v for v in re.fullmatch(r'(\S+) (.*) (\S+)',p).groups()] for p in (first,second))) else '')
