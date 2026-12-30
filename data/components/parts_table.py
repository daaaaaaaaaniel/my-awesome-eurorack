"""Step 3. Select documents, identify components and record the evidence."""
import sys
sys.dont_write_bytecode = True

from collections import Counter, defaultdict
import json
import re

import part_numbers
from common import (LISTS, NOT_KNOWN, NOTHING_FOUND, SAVED, REPORT, Problem, code_stamp, digest, encode,
                    message, options, outright_words, parallel, read_state, read_table, reference_letters, saved_name, split_references, state_dir, tsv, write_state)
from patterns import (BACKUP, VERSION, backup_key, board_signature, chip_or_socket, contained, footprint_name, library_name,
                      name_reason, placeholder, placement_choice, proteus_package, quantity, pot_letter, references, resistance, lists_repeated, same_bom, saved_by_kicad, valkey, version, word_tokens)

MD = ('module local_repo document kind used why new modules status reason previous out_of_date '
      'placement_board placement_reason gerbers same_hardware sheets').split()
DETAIL = [k for k in SAVED if k not in
          ('local_repo','document','kind','references','quantity')]
PARTS = ('module local_repo document kind used references count quantity component_kind soldered '
         'known_package chip_reference kind_by_letters variants').split()+DETAIL+['from_other_modules','own_facts']


# crutch-post-beta.md: Names of libraries in footprints
LIBRARY = {'smd':'SMD','smt':'SMD','tht':'THT'}
# crutch-post-beta.md: Flat pads that don't mean SMD
THT_ON_FLAT_PADS = re.compile(r'(?<![a-z])(?:no[\W_]*holes?|pad[\W_]*mount)(?![a-z])',re.I)
LEGS = {'pot','potentiometer','encoder'}


# crutch-post-beta.md: Things that aren't components
NOT_PLACED = re.compile(r'(?:hole|img|copper fill|pad|fiducial)\s*\d*',re.I)
BARE_BOARD = re.compile(r'(?:pcb|panel|faceplate)[\W_]*$',re.I)


# crutch-post-beta.md: Panel hardware that looks like something else
FOR_WIRES = re.compile(r'(?:wire|solder)[\W_]*pad|solder[\W_]*wire',re.I)


# spec-post-beta.md: How does the program find a word in a name?
class Classifier:
    def __init__(self):
        self.rows = list(read_table(LISTS/'component-words.tsv'))
        self.letters = {r['letters'].upper():r['kind'] for r in read_table(LISTS/'reference-letters.tsv')}
        self.rank = {r['word']:i for i,r in enumerate(self.rows)}
        self.outright = set(outright_words(self.rows))
        self.lengths = sorted({len(k.split()) for k in self.rank})
        self.found = {}
        self.restore = {s.lstrip('0'):s for s in self.rank if s.startswith('0') and s.isdigit()}
        self.stamp = digest([self.rows,code_stamp('parts_table','patterns','patterns/3')])

    def relevant_letters(self,evidence):
        used=set()
        for d,rows in evidence:
            for r in rows:
                refs=(references(r['references'],quantity(r['quantity'])) if d['kind']=='BOM'
                      else split_references(r['references']))
                for ref in refs:
                    prefix=ref_letters(ref)
                    if prefix:
                        used.add(prefix)
        return {s:self.letters.get(s) for s in used}

    def matches(self,name,footprint=False):
        """The entries of the word list in a name, in the order of the list"""
        if (name,footprint) not in self.found:
            self.found[name,footprint] = self.search(name,footprint)
        return self.found[name,footprint]

    def search(self,name,footprint):
        tokens = word_tokens(name)
        def entries(sizes):
            for size in sizes:
                for i in range(len(tokens)-size+1):
                    word = ' '.join(tokens[i:i+size])
                    if word in self.rank:
                        yield self.rank[word],range(i,i+size)
        if footprint:
            # A number that belongs to a longer entry, such as `do 201`, stays as it is.
            keep = {i for _,places in entries([n for n in self.lengths if n>1]) for i in places}
            tokens = [t if i in keep else self.restore.get(t,t) for i,t in enumerate(tokens)]
        return [self.rows[i] for i in sorted({rank for rank,_ in entries(self.lengths)})]

    # crutch-post-beta.md: Names of libraries in footprints
    def footprint_soldering(self,footprint,words):
        """What the footprint says outright, or else the name of its library."""
        plain = next((w['soldered'] for w in words if w['word'] in self.outright),'')
        said = {LIBRARY[t] for t in word_tokens(library_name(footprint)) if t in LIBRARY}
        return plain or (said.pop() if len(said)==1 else '')

    # crutch-post-beta.md: Words in descriptions
    def described_kind(self,words,letter_kind):
        """The kind that the words of a description name, if it counts beside the letters of the reference"""
        first = next((w for w in words if w['kind']),None)
        if not first:
            return ''
        if first['kind']=='accessory' or first['kind']=='panel hardware' and (
                letter_kind not in ('chip','transistor') or 'header' in first['word']):
            return first['kind']
        return 'other' if first['kind']=='other' and not letter_kind else ''

    def described_soldering(self,words,kind):
        if kind=='panel hardware':
            plain = [w for w in words if w['word'] in self.outright]
            return next((w['soldered'] for w in plain+[w for w in words if w['kind']==kind] if w['soldered']),'')
        said = {w['soldered'] for w in words if w['soldered']}
        return said.pop() if len(said)==1 else ''

    # crutch-post-beta.md: Flat pads that don't mean SMD
    def panel_with_holes(self,row):
        """Panel hardware whose flat pads don't mean SMD"""
        name,text = row.get('footprint',''),row.get('description','')
        if THT_ON_FLAT_PADS.search(footprint_name(name)):
            return True
        if row.get('drilled_pads','')=='' or row.get('flat_pads','')=='':
            return False
        if int(row['drilled_pads'])>=3 and LEGS & set(word_tokens(footprint_name(name))):
            return True
        plain = {w['soldered'] for w in self.matches(name)+self.matches(text) if w['word'] in self.outright}
        return 'SMD' not in plain and any(w['word'] in ('through hole','thru hole') for w in self.matches(text))

    # crutch-post-beta.md: Titles in a BOM
    def from_title(self,title):
        words = self.matches(title)
        kind = next((w['kind'] for w in words if w['kind']),'')
        said = {w['soldered'] for w in words if w['soldered']}
        return kind if kind=='other' else '', said.pop() if len(said)==1 else ''

    # crutch-post-beta.md: Things that aren't components
    def not_a_component(self,row,ref,kind='',solder=''):
        """`kind` and `solder` are what the names and pads say."""
        flat,drilled = row.get('flat_pads',''),row.get('drilled_pads','')
        if flat!='' and drilled!='' and int(flat)+int(drilled)<2:
            return True
        # a solder jumper
        if flat!='' and int(flat) and drilled!='' and not int(drilled) and 'jumper' in word_tokens(footprint_name(row.get('footprint',''))):
            return True
        if row.get('description','').strip().casefold().startswith('mounting hole'):
            return True
        if ref.strip().startswith('#'):
            return True
        if placeholder(ref) and 'not in BOM' in row.get('marks','').split(' | '):
            return True
        if not kind and ref.strip().upper().startswith(('PCB','PPCB')):
            return True
        if not kind and NOT_PLACED.fullmatch(ref.strip()):
            return True
        if not kind and self.bare_board(row,ref):
            return True
        ordinary = re.fullmatch(r'\d+',ref.strip()[len(ref_letters(ref)):]) and ref_letters(ref) in self.letters
        return row.get('connected')=='no' and not ordinary and (kind,solder)!=('panel hardware','THT')

    def bare_board(self,row,ref):
        text = row.get('value','').strip() or row.get('description','').strip()
        return bool(not ref.strip() and BARE_BOARD.search(text) and len(text.split())<=8)

    # crutch-post-beta.md: Things that aren't components (A bare board can have SMD parts that are already soldered)
    def soldered_by_factory(self,row):
        beside = [row.get('maker_notes','')]+([row.get('description','')] if row.get('value','').strip() else [])
        return any({'smd','smt'} & set(word_tokens(text)) for text in beside)

    # spec-post-beta.md: Is it SMD or THT? (The maker's notes)
    def with_notes(self,row):
        """The row, with what the notes say if nothing else shows how the component is soldered. They never show its kind."""
        if row['soldered']!='unknown' or not row['maker_notes'] or row['variants'] or row['component_kind']=='not a component':
            return row
        notes,kind = self.matches(row['maker_notes']),row['component_kind']
        solder = self.described_soldering(notes,kind)
        if not solder:
            return row
        if solder=='THT' and kind in ('chip','transistor') and not any(
                w['kind']==kind and w['soldered']=='THT' and w['package']=='yes' for w in notes):
            kind = 'other'
        # What another document of the module says still counts more.
        return dict(row,component_kind=kind,soldered=solder,own_facts=row['own_facts'] or json.dumps([row[k] for k in CLASS]))

    # crutch-post-beta.md: Panel hardware that looks like something else
    def disguised_panel(self,row,ref,fp,letter_kind):
        flat,drilled = row.get('flat_pads',''),row.get('drilled_pads','')
        if flat=='' and drilled=='' and pot_letter(row.get('value','')):
            return True
        if flat!='' and drilled!='' and int(flat)==0 and 3<=int(drilled)<=5 and resistance(row.get('value','')):
            group = {'array','network'} & set(word_tokens(footprint_name(row.get('footprint',''))))
            if not group and ref_letters(ref)!='RN':
                return True
        return letter_kind=='panel hardware' and any(
            w['kind']=='chip' and w['soldered']=='THT' and w['package']=='yes' for w in fp)

    def wired_panel(self,row,ref):
        """A footprint for wires stands for the jack, pot, switch or LED at their other end."""
        flat,drilled = row.get('flat_pads',''),row.get('drilled_pads','')
        return bool(FOR_WIRES.search(footprint_name(row.get('footprint',''))) and
                    (flat=='' or drilled=='' or int(flat)+int(drilled)>=2) and
                    (ref_letters(ref) in ('RV','VR','POT','SW') or
                     {'jack','pot','switch','led'} & set(word_tokens(row.get('value','')))))

    # spec-post-beta.md: What kind of component is it? / Is it SMD or THT?
    def identify(self,row,ref,named_tht=False):
        """`named_tht`: the name of the file or of a folder says THT."""
        footprint = row.get('footprint','')
        fp = self.matches(footprint_name(footprint),True)
        words = fp + self.matches(row.get('value',''))
        letter_kind = self.letters.get(ref_letters(ref),'')
        flat,drilled = row.get('flat_pads',''),row.get('drilled_pads','')
        pads_shown = flat!='' and drilled!=''
        described = self.matches(row.get('description','')) if flat=='' and drilled=='' else []
        kind = next((w['kind'] for w in words if w['kind']),'') or (
            '' if words else self.described_kind(described,letter_kind))
        by_letters = bool(letter_kind and not kind)
        kind = kind or letter_kind
        if kind not in ('accessory','not a component') and self.disguised_panel(row,ref,fp,letter_kind):
            kind,by_letters = 'panel hardware',False
        solder = row.get('mounting') or self.footprint_soldering(footprint,fp) or next((w['soldered'] for w in words if w['soldered']),'')
        proteus = proteus_package(footprint)
        if proteus:
            kind,solder = kind or 'other',solder or 'THT'
        if not solder:
            solder = self.described_soldering(described,kind)
            if solder:
                words = words+described
        if row.get('title') and not (kind and solder):
            kind,solder = (a or b for a,b in zip((kind,solder),self.from_title(row['title'])))
        if pads_shown:
            solder = 'SMD' if int(flat) else 'THT'
        # crutch-post-beta.md: Flat pads that don't mean SMD
        if kind=='panel hardware' and self.panel_with_holes(row):
            solder = 'THT'
        elif kind!='panel hardware' and not (pads_shown and solder=='THT') and len(
                {w['soldered'] for w in fp if w['word'] in self.outright})==2:
            solder = 'SMD or THT'
        if self.wired_panel(row,ref):
            kind,solder,by_letters = 'panel hardware','THT',False
        socket = '' if letter_kind=='panel hardware' else chip_or_socket(
            row.get('value',''),footprint,row.get('description',''),ref_letters(ref))
        if socket:
            kind,by_letters = socket,False
            if not pads_shown:
                said = fp+self.matches(row.get('value',''))+self.matches(row.get('description',''))
                solder = row.get('mounting') or next((w['soldered'] for w in said if w['word'] in self.outright),'THT')
        if not solder and named_tht:
            solder = 'THT'
        if not kind and self.bare_board(row,ref) and self.soldered_by_factory(row):
            solder = 'SMD'
        elif self.not_a_component(row,ref,kind,solder):
            kind,by_letters = 'not a component',False
        if kind=='not a component':
            solder = ''
        if not socket and solder=='THT' and kind in ('chip','transistor') and not any(
                w['kind']==kind and w['soldered']=='THT' and w['package']=='yes' for w in words):
            kind='other'
        return (kind or 'unknown',solder or ('unknown' if kind!='not a component' else ''),
                'yes' if proteus or socket or any(w['package']=='yes' for w in words) else 'no',
                'yes' if letter_kind=='chip' else 'no','yes' if by_letters else 'no')


# crutch-post-beta.md: Files and folders whose name says THT
def name_says_tht(path):
    return bool(re.search(r' (?:tht|through hole) ',' '+' '.join(word_tokens(path))+' '))


# crutch-post-beta.md: Sockets of chips
def socketed(info):
    """The facts about a component whose reference also belongs to a chip socket"""
    return (info[0],'THT',*info[2:]) if tuple(info[:2])==('chip','unknown') else tuple(info)


def ref_letters(ref):
    ref = ref.rsplit(':',1)[-1].strip().upper()
    # `S_R20`: the maker has written the part of the circuit in front.
    if (inner := re.match(r'[A-Z]+_([A-Z]+)\d',ref)) and inner[1] in reference_letters():
        return inner[1]
    match=re.match(r'[A-Z]+',ref)
    return match[0] if match else ''


# spec-post-beta.md: When do two documents name the same component?
def refkey(s):
    return s.strip().casefold()


def individuals(rows):
    for row in rows:
        for ref in json.loads(row['references']):
            yield ref,row


def values_of(rows):
    """reference -> its values. This is what the program compares to find out whether one document repeats another"""
    result = defaultdict(set)
    for ref,row in individuals(rows):
        if refkey(ref) and row['component_kind'] not in ('accessory','chip socket','not a component'):
            result[refkey(ref)] |= {row['value']} if valkey(row['value']) else set()
    return result


# crutch-post-beta.md: The same BOM in two files (The same pattern is used for other documents too)
def repeats(rows):
    """document -> the document of the same kind that it repeats. Boards never do: step 3 has compared them"""
    by = defaultdict(list)
    for r in rows:
        if r['kind']!='board':
            by[r['kind'],r['document']].append(r)
    result = {}
    for kind in {k for k,_ in by}:
        lists = [(document,values_of(group)) for (k,document),group in by.items() if k==kind]
        result.update(lists_repeated(sorted(lists,key=lambda l:(-len(l[1]),l[0]))))
    return result


# crutch-post-beta.md: The same BOM in two files (Which BOM belongs to a placement file?)
def of_other_boards(placed,lists):
    """`placed`: the references of a placement file. `lists`: (document, kind) -> its references and values. Returns the BOMs and iBOMs of other boards"""
    result = set()
    for kind in ('BOM','iBOM'):
        group = {source:values for source,values in lists.items() if source[1]==kind}
        best = max(sorted(group),key=lambda s:len(group[s].keys() & placed),default=None)
        if best is None or len(group[best].keys() & placed)*10<9*len(placed):
            continue
        most = len(group[best].keys() & placed)
        result |= {s for s,values in group.items() if len(values.keys() & placed)<most and not same_bom(values,group[best])}
    return result


class Matches:
    def __init__(self,rows):
        self.index=defaultdict(list)
        for ref,row in individuals(rows):
            if refkey(ref):
                self.index[refkey(ref)].append(row)

    def matches(self,ref,row):
        value=valkey(row['value'])
        return [r for r in self.index.get(refkey(ref),()) if not value or not valkey(r['value'])
                or valkey(r['value'])==value]

    def sockets(self,ref):
        return [r for r in self.index.get(refkey(ref),()) if r['component_kind']=='chip socket']


def placement_matches(board,placement):
    # Pair equal stated values first, then use remaining unnamed values once each.
    def counts(rows):
        result = defaultdict(Counter)
        for ref,_,value in rows:
            if ref:
                result[ref][value]+=1
        return result
    a,b = counts(board),counts(placement)
    n=0
    for ref in a.keys() & b.keys():
        left,right = a[ref],b[ref]
        x,y = left.pop('',0),right.pop('',0)
        exact = (left & right).total()
        first,second = min(left.total()-exact,y),min(right.total()-exact,x)
        n+=exact+first+second+min(y-first,x-second)
    return n


# crutch-post-beta.md: The same board in two files
DRAWN_TWICE = ('same board as ','front panel drawn a second time')
OLDER = ', which has a higher version'


# spec-post-beta.md: Which documents does the program use for a module? (Schematics that belong to something left out)
def leave_out_schematics(docs,another_board):
    """`another_board`: the program can read a board of the module that has components, and uses it."""
    def drawings(kind):
        found = defaultdict(list)
        for d in docs:
            if d['kind']==kind:
                stem,_,ext = d['document'].casefold().rpartition('.')
                found[stem].append((ext,d))
        return found
    boards = drawings('board')
    for stem,schematics in drawings('schematic').items():
        same = [d for _,d in boards[stem]]
        schematics = [(ext,d) for ext,d in schematics if not d['why']]
        newer = next((d for ext,d in schematics if ext=='kicad_sch' and d['status']=='readable'),None)
        for ext,d in schematics:
            if ext=='sch' and newer:
                d['why']='older format of '+newer['document']
            elif another_board and same and all(b['why'] for b in same):
                d['why']='its board is left out: '+same[0]['why']
                # Its components are on a larger board, but it can name part numbers that this one lacks.
                d['completes']=any(b['why'].startswith(DRAWN_TWICE) for b in same)


def version_in_name(path):
    """The last version number in the name of the file"""
    found = VERSION.findall(re.split(r'[/!]',path)[-1])
    return ([int(n) for n in re.split('[._]',found[-1][0])],found[-1][1].casefold()) if found else None


def one_of_each(boards):
    """The boards whose components aren't on another one, with their signatures"""
    kept,replaced = [],[]
    for d in boards:
        d['why']=''
    for d in sorted(boards,key=lambda d:(-len(d['points']),d['new']=='yes',d['document'])):
        sig = board_signature(d['points'])
        for other,bigger in kept:
            if contained(sig,bigger):
                numbers = [version_in_name(b['document']) for b in (d,other)]
                if all(numbers) and numbers[0]>numbers[1] and len(d['points'])*4>=3*len(other['points']):
                    # The newer version stays, also if it is smaller. Without the old one, everything is compared again.
                    kept = one_of_each([b for b in boards if b is not other])
                    other['why']=DRAWN_TWICE[0]+d['document']+OLDER
                    return kept
                d['why']=DRAWN_TWICE[0]+other['document']
                break
        else:
            kept.append((d,sig))
    return kept


# spec-post-beta.md: Which documents does the program use for a module?
def select_documents(docs):
    def active():
        return [d for d in docs if not d['why']]
    for d in docs:
        d['why']=name_reason(d['document'],d['kind'],d.get('files',[]))
        if not d['why'] and d['status']=='readable' and d['kind']!='gerbers' and not d['has_parts']:
            d['why']=NOTHING_FOUND if d.get('nothing_found') else 'no components'
    # Such a copy is out of date if the maker's own file is gone. So any other document of this kind counts more.
    others = {d['kind'] for d in active() if d['status']=='readable' and not saved_by_kicad(d['document'])}
    originals = {(d['kind'],backup_key(d['document'])) for d in active()
                 if not BACKUP.search(d['document'])}
    families = defaultdict(list)
    for d in active():
        path = d['document']
        if BACKUP.search(path) and (d['kind'],backup_key(path)) in originals:
            d['why']='backup'
            continue
        if saved_by_kicad(path) and d['kind'] in others:
            d['why']='automatic copy of KiCad'
            continue
        base,num = version(path)
        families[d['kind'],base].append((num,d))

    def identity(d):
        return d['kind'],d['fingerprint'] or d['document']
    obsolete = set()
    for group in families.values():
        last = max(num for num,d in group)
        latest = {identity(d) for num,d in group if num==last}
        for num,d in group:
            if num<last:
                d['why']='old version'
                if identity(d) not in latest:
                    obsolete.add(identity(d))
    copies = defaultdict(list)
    for d in active():
        if identity(d) in obsolete:
            d['why']='copy of old version'
        else:
            copies[identity(d)].append(d)
    def priority(d):
        return (d['status']!='readable',d.get('out_of_date')=='yes',
                d['new']=='yes',d['document'])
    for same in copies.values():
        for d in sorted(same,key=priority)[1:]:
            d['why']='identical copy'
    boards = [d for d in active() if d['kind']=='board' and d['status']=='readable']
    kept = one_of_each(boards)
    # crutch-post-beta.md: The same board in two files (Drawings of the front panel)
    for d,sig in kept[::-1]:
        others = {ref for b,_ in kept if b is not d for ref,_,_ in b['points']}
        if d.get('panel_only') and all(ref and ref in others for ref,_,_ in d['points']):
            d['why']=DRAWN_TWICE[1]
            kept.remove((d,sig))
    leave_out_schematics(docs,bool(kept))
    # spec-post-beta.md: Which documents does the program use for a module? (Layout drawings beside a board, or beside each other)
    drawings = [d for d in active() if d['kind']=='layout drawing']
    if kept or any(d['kind']=='iBOM' and d['status']=='readable' for d in active()):
        for d in drawings:
            d['why']='the module has a board or an iBOM'
    else:
        order = ['stripboard','perfboard','breadboard']
        drawings.sort(key=lambda d:(d['status']!='readable',order.index(d['drawn_on']) if d['drawn_on'] in order else len(order),
                                    -d['components'],d['document']))
        for d in drawings[1:]:
            d['why']='another layout drawing counts: '+drawings[0]['document']
    # crutch-post-beta.md: The same BOM in two files
    boms = [(d,d['bom']) for d in active() if d['kind']=='BOM' and d['status']=='readable' and d.get('bom')]
    boms.sort(key=lambda b:(-len(b[1]),b[0]['document'].lower().endswith('.pdf'),-b[0]['known'],b[0]['document']))
    # With a board, each placement file belongs to one of the boards, and two of them can complete each other.
    placed = [] if kept else sorted(((d,d['bom']) for d in active() if d['kind']=='placement file' and d['status']=='readable' and d.get('bom')),
                                    key=lambda b:(-len(b[1]),b[0]['document']))
    for what,group in (('BOM',boms),('placement file',placed)):
        again = lists_repeated([(d['document'],values) for d,values in group])
        for d,_ in group:
            if d['document'] in again:
                d['why']=f"same {what} as {again[d['document']]}"
                d['completes']=True
    # spec-post-beta.md: Which board does a placement file belong to?
    for d in docs:
        d['used']='no' if d['why'] else 'yes'
        if d.get('completes'):
            d['used']='completes'
        if d['kind']!='placement file':
            continue
        if d['why'] or d['status']!='readable':
            d['placement_reason']=d['why'] or d['status']
            continue
        scores = {b['document']:placement_matches(b['points'],d['points']) for b,_ in kept}
        d['placement_board'],d['placement_reason']=placement_choice(scores,len(d['points']))


# spec-post-beta.md: How many components does a row of a BOM stand for?
# spec-post-beta.md: What is in the parts table?
CLASS = ['component_kind','soldered','known_package','chip_reference','kind_by_letters']


def group_parts(kind,rows,classifier,named_tht=False):
    groups = {}
    # crutch-post-beta.md: Sockets of chips. The socket can have a row of its own, with the reference of its chip.
    sockets = set()
    if kind=='BOM':
        for row in rows:
            for ref in references(row['references'],quantity(row['quantity'])):
                if classifier.identify(row,ref,named_tht)[0]=='chip socket':
                    sockets.add(refkey(ref))
    def identify(row,ref):
        info = classifier.identify(row,ref,named_tht)
        return socketed(info) if ref and refkey(ref) in sockets else info
    for i,row in enumerate(rows):
        qty = quantity(row['quantity']) if kind=='BOM' else None
        refs = references(row['references'],qty) if kind=='BOM' else split_references(row['references'])
        mismatch = bool(refs and qty is not None and qty!=len(refs))
        details = tuple(row[k] for k in DETAIL)
        variants = [identify(row,r) for r in refs or ['']]
        def store(labels,info,count,extra=''):
            key = details,info,i if mismatch else None
            if key not in groups:
                groups[key] = dict(zip(DETAIL,details)) | dict(zip(CLASS,info)) | dict(
                    references=[],count=0,quantity='',variants=extra)
            g = groups[key]
            g['references'].extend(labels)
            g['count']+=count
            if mismatch:
                g['quantity']=str(qty)
            elif kind=='BOM' and g['quantity']!=NOT_KNOWN and (qty is not None or g['quantity']!=''):
                g['quantity']=str(g['count'])
        if mismatch:
            # Keep both counts on one line, even when the reference letters differ.
            common = tuple(v[0] if len(set(v))==1 else 'mixed' for v in zip(*variants))
            store(refs,common,len(refs),encode(variants) if 'mixed' in common else '')
        elif refs:
            for ref,info in zip(refs,variants):
                store([ref],info,1)
        elif qty is not None:
            store([],variants[0],qty)
        elif row['quantity']==NOT_KNOWN:
            store([],variants[0],1)
            groups[details,variants[0],None]['quantity']=NOT_KNOWN
    for g in groups.values():
        g['references']=encode(g['references'])
    return list(groups.values())


def build_module(module,repo,evidence,classifier):
    docs,parts = [],[]
    for doc,rows in evidence:
        d = dict(doc,module=module,local_repo=repo)
        groups = group_parts(d['kind'],rows,classifier,name_says_tht(repo+'/'+d['document']))
        d['has_parts']=any(g['component_kind']!='not a component' for g in groups)
        real = [g for g in groups if g['component_kind']!='not a component']
        d['components']=sum(g['count'] for g in real)
        d['panel_only']=(all(g['component_kind']=='panel hardware' for g in real) and
                         sum(g['count'] for g in real if g['connected']=='no')*2>sum(g['count'] for g in real))
        if d['kind'] in ('BOM','placement file'):
            d['bom'],d['known'] = defaultdict(set),0
            for g in real:
                if g['component_kind'] not in ('accessory','chip socket'):
                    d['known']+=g['count'] if g['soldered']!='unknown' else 0
                    for ref in filter(None,map(refkey,json.loads(g['references']))):
                        d['bom'][ref] |= {g['value']} if valkey(g['value']) else set()
        d['points']=[]
        if d['kind'] in ('board','placement file'):
            for g in groups:
                for ref in json.loads(g['references']):
                    if g['component_kind']!='not a component' or d['kind']=='placement file':
                        d['points'].append((refkey(ref),g['footprint'],valkey(g['value'])))
        docs.append(d)
        parts.append(groups)
    select_documents(docs)
    result = []
    for d,groups in zip(docs,parts):
        for g in groups:
            result.append({k:d[k] for k in PARTS[:5]} | g)
    return dict(docs=[dict({k:d.get(k,'') for k in MD},sheets=' | '.join(d.get('sheets',()))) for d in docs],parts=result)


# spec-post-beta.md: When the program runs again
def split_repos(path):
    result = defaultdict(list)
    for r in read_table(path,output=True):
        result[r['local_repo']].append(r)
    return result


def collect(by_module,repo,out,documents,extracted):
    by_doc = defaultdict(list)
    for r in read_table(out/'saved'/saved_name(repo),SAVED,output=True):
        by_doc[r['document'],r['kind']].append({k:r[k] for k in DETAIL+['references','quantity']})
    meta = {(r['document'],r['kind']):r for r in documents if r['modules']}
    for report in extracted:
        path,kind=report['document'],report['kind']
        d = meta.get((path,kind)) or meta[path,'unknown']
        info = {k:d[k] for k in ('document','fingerprint','new','modules','same_hardware')}
        info['files']=json.loads(d['files'])
        info['kind']=kind
        # The website shows all sheets of a schematic, and `document` is only the main sheet.
        info['sheets']=[f for f in info['files'] if f!=path] if kind=='schematic' else []
        info['nothing_found']=NOTHING_FOUND in report['warnings'].split(' | ')
        for k in ('status','reason','previous','out_of_date','gerbers','drawn_on'):
            info[k]=report[k]
        if info['previous']=='yes':
            info['reason']=info['status']+' · '+info['reason']
            info['status']='readable'
        for module in info['modules'].split(' | '):
            by_module[module].append((info,by_doc[path,kind]))


def make_repo(repo,out,modules,documents,extracted,others=()):
    """`others`: (repo, its modules here, documents, extracted) for modules with files in several local repos."""
    classifier = Classifier()
    directory = state_dir(out,repo)
    previous = read_state(directory/'parts.json',{})
    by_module = defaultdict(list)
    collect(by_module,repo,out,documents,extracted)
    for other,mine,*tables in others:
        found = defaultdict(list)
        collect(found,other,out,*tables)
        for module in mine:
            # Two repos can have files with the same name, so the name of the other repo stands in front.
            by_module[module] += [(dict(i,document=other+'/'+i['document'],sheets=[other+'/'+s for s in i['sheets']]),rows)
                                  for i,rows in found[module]]
    current = {}
    for module in modules:
        evidence = by_module[module]
        # Only fingerprint equality matters here. A move on the board can
        # change the Git hash without changing parts or duplicate groups.
        groups={}
        material=[]
        for info,rows in evidence:
            fp=info['fingerprint'] or info['document']
            first=groups.setdefault((info['kind'],fp),info['document'])
            material.append((dict(info,fingerprint=first),rows))
        key = digest([classifier.stamp,classifier.relevant_letters(evidence),material])
        if previous.get(module,{}).get('key')==key:
            current[module]=previous[module]
        else:
            current[module]=dict(key=key,**build_module(module,repo,evidence,classifier))
    write_state(directory/'parts.json',current)
    return len(current)


def stage_info(out,stage):
    modules = read_state(out/'.state'/'modules.json',None)
    if modules is None:
        raise Problem('module list absent, run find first')
    for name in modules:
        if not re.fullmatch(r'[\w.-]+',name) or name in ('.','..'):
            raise Problem('invalid module name')
    assignments = defaultdict(list)
    for module,repos in modules.items():
        assignments[repos[0]].append(module)
    skip = ('parts','results') if stage=='parts' else ('results',)
    issues = [r for r in read_table(out/'report.tsv',REPORT,output=True)
              if not (r['issue']=='repo failed' and r['path'] in skip)]
    failed = {r['local_repo'] for r in issues if r['issue']=='repo failed'}
    # Without one of its repos, a module keeps its earlier results.
    failed |= {repos[0] for repos in modules.values() if failed & set(repos)}
    return assignments,issues,failed


def other_repos(out):
    """For each repo: the other repos that its modules have files in, with these modules."""
    result = defaultdict(lambda:defaultdict(list))
    for module,repos in read_state(out/'.state'/'modules.json',{}).items():
        for other in repos[1:]:
            result[repos[0]][other].append(module)
    return result


def finish_report(out,issues):
    tsv(out/'report.tsv',REPORT,sorted(issues,key=lambda r:tuple(r[k] for k in REPORT)))


def snapshots(out,repos,name):
    for repo in sorted(repos):
        yield from read_state(state_dir(out,repo)/(name+'.json'),{}).values()


def run(root,out):
    assignments,issues,failed = stage_info(out,'parts')
    docs = split_repos(out/'documents.tsv')
    reports = split_repos(out/'extraction-report.tsv')
    more = other_repos(out)
    jobs = [(r,out,assignments[r],docs[r],reports[r],[(o,m,docs[o],reports[o]) for o,m in more[r].items()] if r in more else [])
            for r in sorted(assignments) if r not in failed]
    for repo,_,error in parallel(make_repo,jobs):
        if error:
            issues.append(dict(local_repo=repo,issue='repo failed',path='parts',detail=error))
    # Write full tables from per-repo checkpoints without keeping all parts in memory.
    tsv(out/'module-documents.tsv',MD,(r for s in snapshots(out,assignments,'parts') for r in s['docs']))
    # spec-post-beta.md: What can other modules show? The saved parts of each repo stay without these facts.
    known = part_numbers.Known(r for s in snapshots(out,assignments,'parts') for r in s['parts'])
    tsv(out/'part-numbers.tsv',part_numbers.TABLE,known.table())
    classifier = Classifier()
    tsv(out/'parts-table.tsv',PARTS,(classifier.with_notes(r) for s in snapshots(out,assignments,'parts') for r in known.completed(s['parts'],CLASS)))
    issues = [i for i in issues if i['issue']!='new drawing']
    new = defaultdict(set)
    for s in snapshots(out,assignments,'parts'):
        for d in s['docs']:
            if d['new']=='yes' and d['used']=='yes':
                new[d['local_repo'],d['document']].add(d['module'])
    for (repo,path),owners in new.items():
        issues.append(dict(local_repo=repo,issue='new drawing',path=path,detail=' | '.join(sorted(owners))))
    finish_report(out,issues)
    print(f'{len(new)} new drawings after selection')


if __name__=='__main__':
    try:
        run(*options())
    except (OSError,ValueError) as e:
        sys.exit(message(e))
