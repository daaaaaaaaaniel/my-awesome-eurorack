"""Step 4: what the documents say about each component for the factory, and the assembly grade that follows from it."""
import sys
sys.dont_write_bytecode = True

from collections import Counter, defaultdict
import json
import re

from common import NOT_KNOWN, encode
from parts_table import Matches, individuals, of_other_boards, refkey, repeats, values_of
from patterns import SIZE, another_package, footprint_name, placeholder, same_side, valkey
from solder import IGNORE

SHOPS = ['lcsc','mouser','digikey','tayda','other_order_number']
NUMBERS = ['part_number']+SHOPS
FACTORY = 'module board references count value footprint side marks counts position numbers contradictions'.split()
FACTORY_MARKS = {'not fitted','not in BOM','not in placement file'}
# spec-post-beta.md: What does the factory need to know about each component?
NO_REFERENCE,TWICE = UNCERTAIN = ('no reference','same reference twice')
# These never lower the grade (d, 2026-12-28).
NOT_MARKED,NO_NUMBER = REMARKS = ('not marked as SMD','no number')
# spec-post-beta.md: What if there is no placement file either?
NO_VALUE,NOT_KNOWN_SMD = ('no value','nobody knows whether it is SMD')
NO_SMD_KNOWN = 'nothing says whether the components are SMD'
NOT_ENOUGH,FOR_SEVERAL = "the documents don't say enough about every part",'the parts list is also for other modules'
# spec-post-beta.md: What if the documents contradict each other?
NOT_IN_FILE,NOT_ON_BOARD,VALUE,PACKAGE,SIDE,MARK = ('not in the placement file','not on the board','another value',
                                                    'another package','another side','another mark')


def marks(row):
    return set(row['marks'].split(' | ')) & FACTORY_MARKS


# spec-post-beta.md: Which components does the grade count?
def eligible(row):
    return row['component_kind'] not in IGNORE and not marks(row)


def is_smd(row):
    return row['soldered'] in ('SMD','SMD or THT') and row['component_kind'] not in IGNORE


def eligible_smd(row):
    return is_smd(row) and eligible(row)


def is_unclear(row):
    return row['soldered']=='unknown' and row['component_kind']!='panel hardware' and eligible(row)


# crutch-post-beta.md: General names of parts
def same_part(first,second):
    """(reference, value, footprint) of a component on the board and of one in another document"""
    def bare(text):
        return re.sub(r'[\W_]','',text.casefold())
    names=[bare(footprint_name(part[2])) for part in (first,second)]
    if refkey(first[0])!=refkey(second[0]) or '' in (first[0].strip(),*names) or names[0]!=names[1]:
        return False
    a,b=(part[1].casefold().strip() for part in (first,second))
    if not a or not b:
        return True
    if valkey(a)[:1]==valkey(b)[:1]=='#':
        return False
    def contains(text,part,where=''):
        return bool(re.search(where+re.escape(part)+(r'(?!\d)' if part[-1:].isdigit() else ''),text))
    # A number alone, such as `4001`, can also be the name of a part.
    for amount,other in ((a,b),(b,a)):
        if valkey(amount).startswith('#') and not amount.isdigit():
            return contains(other,amount,'^')
    return contains(a,b) or contains(b,a) or not all(re.search(r'\d',v) for v in (a,b))


class Rows(Matches):
    """The rows of one or more documents"""
    def __init__(self,rows):
        super().__init__([r for r in rows if r['component_kind']!='chip socket'])

    def named(self,ref):
        return self.index.get(refkey(ref),[])

    def compared(self,ref,row):
        """(rows that mean this component, rows with the same reference but another value, rows with another package)"""
        same=self.matches(ref,row)
        same+=[r for r in self.named(ref) if not any(r is s for s in same) and
               same_part((ref,row['value'],row['footprint']),(ref,r['value'],r['footprint']))]
        package=[r for r in same if another_package(row['footprint'],r['footprint'])]
        fits=[r for r in same if not any(r is p for p in package)]
        value=[r for r in self.named(ref) if not any(r is s for s in same)]
        return fits,value,package

    def fits(self,ref,row):
        return self.compared(ref,row)[0]


class Documents:
    """Several documents, each by itself"""
    def __init__(self,rows):
        by=defaultdict(list)
        for r in rows:
            by[r['document'],r['kind']].append(r)
        self.rows={k:Rows(v) for k,v in by.items()}

    def __iter__(self):
        return iter(self.rows.items())


def said(found):
    """`found`: (contradiction, what the document says, document). The same statement of several documents stands there once."""
    by=defaultdict(dict)
    for kind,detail,document in found:
        by[kind,detail].update({document:None} if document else {})
    return tuple((kind,detail,tuple(documents)) for (kind,detail),documents in by.items())


def written(contradictions):
    return ' · '.join(kind+(': '+detail if detail else '')+(' ['+' | '.join(documents)+']' if documents else '')
                      for kind,detail,documents in contradictions)


# spec-post-beta.md: What if the documents contradict each other?
def compare(ref,row,placement,others,elsewhere):
    """(rows that mean this component, by document; contradictions). `elsewhere`: the other boards of the module"""
    fitting,found,named={},[],False
    own=marks(row)
    for documents in (placement,others):
        for (document,kind),rows in documents:
            fits,value,package=rows.compared(ref,row)
            named=named or kind=='placement file' and bool(rows.named(ref))
            if not fits:
                for label,wrong,field in ((VALUE,value,'value'),(PACKAGE,package,'footprint')):
                    found+=[(label,r[field],document) for r in wrong
                            if kind=='placement file' or not elsewhere.fits(ref,r)]
                if kind!='placement file' or not value:
                    continue
            if kind=='placement file' and all(not same_side(row['side'],r['side']) for r in fits+value):
                found.append((SIDE,(fits+value)[0]['side'],document))
            if not fits:
                continue
            fitting[document,kind]=fits
            theirs=set.intersection(*map(marks,fits))
            against={'placement file':{'not fitted','not in placement file'},'schematic':set()}.get(kind,{'not fitted','not in BOM'})
            if theirs and not own or own & against and not theirs:
                found.append((MARK,' and '.join(sorted(theirs)) or 'none',document))
    if placement.rows and not named and not own and not placeholder(ref):
        found.append((NOT_IN_FILE,'',''))
    return fitting,said(found)


# spec-post-beta.md: What does the factory need to know about each component?
def numbers_of(row,fitting):
    """Every number, with the documents that name it"""
    result=defaultdict(dict)
    for r in [row]+[r for rows in fitting.values() for r in rows]:
        for field in NUMBERS:
            if r[field].strip():
                result[field,r[field].strip()][r['document']]=None
    return tuple((field,number,tuple(documents)) for (field,number),documents in result.items())


def enough(ref,row,same,rows):
    """Does this placement file name each component that its rows for this one can mean? `same`: the components of the board with this reference"""
    named=rows.named(ref)
    def meant(r):
        fits={id(x) for x in rows.fits(ref,r) if same_side(r['side'],x['side'])}
        return {i for i,x in enumerate(named) if id(x) in fits}
    own,each=meant(row),[meant(r) for r in same]
    others=[e for e in each if e & own]
    return bool(own) and len(own)>=sum(e<=own for e in others) and len(set().union(*others))>=len(others)


def position(ref,row,same,placement):
    """`board`, the path of a placement file, or why nobody can tell which component is meant. `same`: the components of the board with this reference"""
    if placeholder(ref):
        return NO_REFERENCE
    if len(same)<2:
        return 'board'
    for (document,_),rows in placement:
        if enough(ref,row,same,rows):
            return document
    return TWICE


def lines_of(module,board,smd,placement,others,elsewhere,kicad=False):
    """One line for each SMD component in `smd`, a list of (reference, row). Without a `board`, the rows come from placement files."""
    counted=[(ref,r) for ref,r in smd if eligible(r)]
    same=defaultdict(list)
    for ref,r in counted:
        same[refkey(ref)].append(r)
    result=[]
    for ref,row in smd:
        fitting,contradictions=compare(ref,row,placement,others,elsewhere)
        counts=eligible(row)
        if not counts and not contradictions:
            continue
        result.append(dict(module=module,board=board,reference=ref,row=row,counts=counts,contradictions=contradictions,
                           position=('' if not counts else position(ref,row,same[refkey(ref)],placement)
                                     if board else row['document']),
                           unmarked=counts and kicad and row['mounting']!='SMD',
                           numbers=numbers_of(row,fitting)))
    return result


def only_elsewhere(module,board,rows,known,label,test):
    """Components that another document names, but not the board. They never count."""
    found=defaultdict(dict)
    first={}
    for ref,r in individuals(rows):
        if refkey(ref) and not placeholder(ref) and not known.named(ref) and test(r):
            k=refkey(ref),valkey(r['value'])
            first.setdefault(k,(ref,r))
            found[k][r['document']]=None
    return [dict(module=module,board=board,reference=first[k][0],row=first[k][1],counts=False,position='',numbers=(),
                 contradictions=((label,'',tuple(documents)),)) for k,documents in found.items()]


def grouped(lines):
    """factory-parts.tsv: components that are equal in everything except their references share one line."""
    result={}
    for l in lines:
        r=l['row']
        line=dict(module=l['module'],board=l['board'],**{k:r[k] for k in ('value','footprint','side','marks')},
                  counts='yes' if l['counts'] else 'no',position=l['position'],contradictions=written(l['contradictions']),
                  numbers=' · '.join(f"{field} {number} [{' | '.join(documents)}]" for field,number,documents in l['numbers']))
        result.setdefault(tuple(line.items()),[]).append(l['reference'])
    return [dict(k,references=encode(refs),count=len(refs)) for k,refs in result.items()]


def listed(items):
    """`items`: (reference, text). `R2, R3: no number; Q1 (2x): …`"""
    by=defaultdict(Counter)
    for ref,text in items:
        by[text][ref.strip() or '(no reference)']+=1
    return '; '.join(', '.join(ref+f' ({n}x)'*(n>1) for ref,n in refs.items())+': '+text for text,refs in by.items())


# spec-post-beta.md: How does the program work out the grade?
def lacking(line):
    """What keeps the grade from being higher, or nothing"""
    lacks=[line['position']]*(line['position'] in UNCERTAIN)
    return lacks and lacks+list(dict.fromkeys(kind for kind,*_ in line['contradictions']))


def remarks(line):
    """What somebody who orders has to know, although it doesn't change the grade"""
    if line.get('unmarked'):
        yield NOT_MARKED
    if not line['numbers']:
        why=dict.fromkeys(kind for kind,*_ in line['contradictions'] if kind in (VALUE,PACKAGE))
        yield ' · '.join([NO_NUMBER,*why])


def set_grade(result,lines):
    counted=[l for l in lines if l['counts']]
    result['smd_references']=[refkey(l['reference']) for l in counted if not is_unclear(l['row'])]
    lacks=[(l['reference'],lacking(l)) for l in counted if lacking(l)]
    remarked=sorted(((l['reference'],text) for l in counted for text in remarks(l)),key=lambda m:m[1]!=NOT_MARKED)
    result.update({k:sum(any(field==k for field,*_ in l['numbers']) for l in counted) for k in NUMBERS},
                  identified=sum(bool(l['numbers']) for l in counted),lacking=listed((ref,' · '.join(why)) for ref,why in lacks),
                  remarks=listed(remarked),grade='no-smd' if not counted else 'needs-cleanup' if lacks else 'cpl-ready')
    return result


def with_placement(line,files):
    """The contradictions between the board and its placement files, for grades.tsv"""
    row=line['row']
    own={VALUE:row['value'],PACKAGE:row['footprint'],SIDE:row['side'],MARK:' and '.join(sorted(marks(row))) or 'none'}
    for kind,detail,documents in line['contradictions']:
        placement=' | '.join(d for d in documents if d in files)         # a BOM can say the same as the placement file
        if kind in own and placement:
            yield line['reference'],f'{kind} · {own[kind]} on the board · {detail} in {placement}'
        elif kind==NOT_IN_FILE:
            yield line['reference'],kind
        elif placement:
            yield line['reference'],f'{kind} · {placement}'


def grade_board(module,board,rows,placement_rows,other_rows,other_boards):
    """(what the grade says, the lines that it comes from). `rows`: the components of the board"""
    smd=[(ref,r) for ref,r in individuals(rows) if is_smd(r)]
    if not any(r['soldered']=='SMD' and eligible(r) for _,r in smd):
        smd=[p for p in smd if not eligible(p[1])]          # the builder can use THT parts for all of the others
    kicad=board.lower().endswith(('.kicad_pcb','.kicad_pcb-bak'))
    lines=lines_of(module,board,smd,Documents(placement_rows),Documents(other_rows),Rows(other_boards),kicad)
    lines+=only_elsewhere(module,board,placement_rows,Rows(rows),NOT_ON_BOARD,lambda r:eligible(r) and r['component_kind']!='unknown')
    files={r['document'] for r in placement_rows}
    against=[c for l in lines for c in with_placement(l,files)] if files else []
    result=dict(smd=sum(l['counts'] for l in lines),unclear=sum(is_unclear(r) for _,r in individuals(rows)),contradictions=listed(against))
    return set_grade(result,lines),lines


# spec-post-beta.md: What if the program can't read any board of the module?
def left_out(ref,row,others):
    """Do all documents that name this component say that the factory doesn't get it?"""
    said=[marks(r) & {'not fitted','not in BOM'} for _,rows in others for r in rows.fits(ref,row)]
    return bool(said) and all(said)


def beside(placed,other_rows):
    """For each placement file: the other documents, without those of other boards"""
    lists=defaultdict(list)
    for r in other_rows:
        lists[r['document'],r['kind']].append(r)
    lists={k:values_of(v) for k,v in lists.items() if k[1] in ('BOM','iBOM')}
    result={}
    for document in dict.fromkeys(r['document'] for r in placed):
        named={refkey(ref) for ref,r in individuals(placed) if r['document']==document}-{''}
        apart=of_other_boards(named,lists)
        result[document]=Documents([r for r in other_rows if (r['document'],r['kind']) not in apart])
    return result


def grade_placement(module,placed,other_rows):
    """`placed`: the rows of the placement files, completed by the other documents"""
    others=beside(placed,other_rows)
    named=[(ref,r) for ref,r in individuals(placed) if eligible(r)]
    out=[p for p in named if left_out(*p,others[p[1]['document']])]
    found=[p for p in named if not any(p[0]==ref and p[1] is r for ref,r in out)]
    smd=[p for p in found if eligible_smd(p[1])]
    if not any(r['soldered']=='SMD' for _,r in smd):
        smd=[]
    unclear=[p for p in found if is_unclear(p[1])]
    # Each placement file can be for another board, but a number in one of them counts for the same component in another one.
    lines=[]
    for document,documents in others.items():
        def of(items):
            return [p for p in items if p[1]['document']==document]
        lines+=lines_of(module,'',of(smd+unclear),Documents([]),documents,Rows(placed))
        lines+=[dict(l,counts=False,position='') for l in lines_of(module,'',of([p for p in out if is_smd(p[1])]),Documents([]),documents,Rows(placed))]
    files=Rows(placed)
    for l in lines:
        l['numbers']=numbers_of(l['row'],{1:files.fits(l['reference'],l['row'])}) if not l['numbers'] else l['numbers']
    lines+=only_elsewhere(module,'',other_rows,files,NOT_IN_FILE,eligible_smd)
    result=dict(smd=len(smd),unclear=len(unclear))
    set_grade(result,lines)
    if unclear and not smd:
        result.pop('grade')
        result.update(lacking='',reason=NO_SMD_KNOWN)
    return result,lines


# spec-post-beta.md: What if there is no placement file either?
def each(rows):
    """Every component of a BOM, an iBOM or a schematic by itself, with its own facts. Without a reference, it is ''"""
    for row in rows:
        refs=json.loads(row['references']) or ['']
        facts=json.loads(row['variants']) if row['variants'] else []
        if refs==[''] and row['quantity']!=NOT_KNOWN:
            refs=refs*int(row['count'])
        for i,ref in enumerate(refs):
            yield ref,dict(row,component_kind=facts[i][0],soldered=facts[i][1]) if i<len(facts) else row


# crutch-post-beta.md: Values that say which part it is
MEASURE = re.compile(r'(?<![\w.])\d+(?:[.,]\d+)?[\s-]*(?:%|(?:mm|cm|mil|m?w|watts?|k?v|volts?|m?a|pins?|pos|positions?|ways?|poles?)(?![a-z]))',re.I)


def says_which(row):
    """Does the value say which part it is, or else the description? A general name, such as `Schottky`, has no digit."""
    return bool(re.search(r'\d',row['value']) or re.search(r'\d',MEASURE.sub('',SIZE.sub('',row.get('description','')))))


def grade_documents(module,named,other_rows):
    """(what the grade says, the lines that it comes from), or nothing if no component can be SMD. `named`: the components that the THT/SMD
    answer uses. They come from BOMs, iBOMs or schematics."""
    found=[(ref,r) for ref,r in each(named) if eligible(r)]
    smd=[p for p in found if is_smd(p[1])]
    if not any(r['soldered']=='SMD' for _,r in smd):
        smd=[]
    unclear=[p for p in found if is_unclear(p[1])]
    if not smd and not unclear:
        return None
    if not smd:
        return dict(smd=0,unclear=len(unclear),reason=NO_SMD_KNOWN),[]
    twice={k for k,n in Counter((refkey(ref),r['document']) for ref,r in smd+unclear).items() if n>1}
    lines,lacks,copy_of,seen=[],[],repeats(named),defaultdict(set)
    for ref,row in sorted(smd+unclear,key=lambda p:(p[1]['document'] in copy_of,not p[1]['value'])):
        document=row['document']
        said=seen[copy_of.get(document,document),refkey(ref)]
        if refkey(ref) and said-{document}:
            continue                                   # this document repeats another one, which names it too
        said.add(document)
        fitting,contradictions=compare(ref,row,Documents([]),Documents(other_rows),Rows([]))
        line=dict(module=module,board='',reference=ref,row=row,counts=True,contradictions=contradictions,position='',numbers=numbers_of(row,fitting))
        lines.append(line)
        why=[text for text,true in ((NO_REFERENCE,placeholder(ref)),(TWICE,not placeholder(ref) and (refkey(ref),row['document']) in twice),
                                    (NO_VALUE,not line['numbers'] and not any(says_which(r) for r in [row,*(r for rows in fitting.values() for r in rows)])),
                                    (NOT_KNOWN_SMD,row['soldered']=='unknown')) if true]
        if why:
            lacks.append((ref,' · '.join(why)))
    result=set_grade(dict(smd=len(lines)-sum(is_unclear(l['row']) for l in lines),unclear=sum(is_unclear(l['row']) for l in lines)),lines)
    result.update(lacking=listed(lacks),grade='' if lacks else 'parts-identified')
    if lacks:
        result['reason']=NOT_ENOUGH
    return result,lines
