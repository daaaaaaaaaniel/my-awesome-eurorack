"""Step 3, last part. What the documents of all modules show about part numbers, footprints and chips.
spec-post-beta.md: What can other modules show?"""
import sys
sys.dont_write_bytecode = True

from collections import Counter, defaultdict
import json
import re

from common import NOT_KNOWN, norm
from patterns import footprint_name, measure

NUMBERS = ['part_number','lcsc','mouser','digikey','tayda']
FILLED = ['component_kind','soldered','manufacturer',*NUMBERS,'voltage','power','tolerance']
TABLE = ['number_in','number',*FILLED,'modules','contradictions']


def plain(text):
    return ''.join(text.split()).upper()


# crutch-post-beta.md: Full part numbers
def full(number):
    return len(number)>=6 and bool(re.search(r'[^\W\d_]',number) and re.search(r'\d',number))


def numbers_of(row):
    for field in NUMBERS:
        number = plain(row[field])
        if number and (field!='part_number' or full(number)):
            yield field,number


# spec-post-beta.md: How many components does a row of a BOM stand for? (What somebody has ordered)
def highest(row):
    """The quantity. If nobody knows it, it can be more than five, and six then stands for all of these numbers."""
    return 6 if row['quantity']==NOT_KNOWN else int(row['quantity'] or row['count'])


def numbers_in(row):
    """How many components a row stands for: its references, and its quantity"""
    return int(row['count']),highest(row)


def same(field,value):
    return norm(value) if field=='manufacturer' else plain(value)


def said(row):
    """What a row of the parts table says about its part. Another module can only use these facts."""
    kind = row['component_kind']
    if row['kind_by_letters']=='no' and kind not in ('unknown','mixed','not a component'):
        yield 'component_kind',kind
    # SMD or THT only comes from pads.
    if row['kind'] in ('board','iBOM') and row['flat_pads']!='' and row['soldered'] in ('SMD','THT'):
        yield 'soldered',row['soldered']
    for field in FILLED[2:]:
        if row[field] and (field!='part_number' or full(plain(row[field]))):
            yield field,row[field]


# crutch-post-beta.md: Names of footprints on other boards
class Footprints:
    def __init__(self):
        self.flat = defaultdict(set)            # name -> do the pads of a component have a flat one?
        self.makers = defaultdict(set)

    @staticmethod
    def key(name):
        return re.sub(r'[^\w.]|_','',footprint_name(name).casefold())

    def add(self,maker,name,flat):
        self.flat[self.key(name)].add(flat)
        self.makers[self.key(name)].add(maker)

    def learned(self,name):
        name = self.key(name)
        if not re.search(r'\d',name) or len(self.makers.get(name,()))<2 or len(self.flat[name])!=1:
            return ''
        return 'SMD' if True in self.flat[name] else 'THT'


# crutch-post-beta.md: Sockets of chips (Which chip a socket belongs to)
SOCKET_PINS = re.compile(r'(?<![\d.])(?:6|8|14|16|18|20|22|24|28|32|40)(?![\d.])')


def socket_pins(row):
    found = set(SOCKET_PINS.findall(' '.join(row[k] for k in ('value','footprint','description'))))
    return int(found.pop()) if len(found)==1 else 0


def chip_name(text):
    """The first word of the name, up to its last digit"""
    word = re.search(r'[^\W_]+',text)
    name = re.sub(r'\D+$','',word[0]).upper() if word else ''
    return name if not name.isdigit() or len(name)>=4 else ''


def chips_with_socket(chips,sockets):
    """`chips`: (name, how many, pins or 0). `sockets`: (how many, pins). The names of the chips that have a socket"""
    needed,there = Counter(),Counter()
    for _,n,pins in chips:
        needed[pins] += n
    unknown = needed.pop(0,0)           # a socket can also be for one of these
    for n,pins in sockets:
        there[pins] += n
    return [name for name,_,pins in chips if pins and there[pins]>=needed[pins]+unknown]


BOARDS = 'boards of other modules'


def maker(repo):
    return repo.split('/')[0].casefold()


# crutch-post-beta.md: Numbers that don't fit the value
def own_value(row):
    refs = json.loads(row['references']) if isinstance(row['references'],str) else row['references']
    return measure(row['value'],refs[0] if refs else '')


class Known:
    """Number -> field -> value -> the documents that say it"""
    def __init__(self,rows):
        self.footprints = Footprints()
        self.pins = defaultdict(set)            # name of a chip -> its numbers of pins on all boards
        self.facts = defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
        self.modules = defaultdict(set)         # document -> its modules
        self.users = defaultdict(set)           # number -> modules
        self.spelling = defaultdict(Counter)
        self.values = defaultdict(lambda:defaultdict(dict))         # number -> value -> maker -> as it was written
        for row in rows:
            source = row['local_repo'],row['document'].removeprefix(row['local_repo']+'/')
            if row['component_kind']=='not a component':
                continue
            if row['kind'] in ('board','iBOM') and row['flat_pads']!='':
                self.learn(row)
            for number in numbers_of(row):
                self.modules[source].add(row['module'])
                self.users[number].add(row['module'])
                self.spelling[number][row[number[0]].strip()] += 1
                if value := own_value(row):
                    self.values[number][value].setdefault(maker(row['local_repo']),row['value'].strip())
                for field,value in said(row):
                    if field!=number[0]:
                        entry = self.facts[number][field][same(field,value)]
                        if (source,value) not in entry:
                            entry.append((source,value))

    def learn(self,row):
        if row['component_kind'] not in ('panel hardware','accessory'):
            self.footprints.add(row['local_repo'].split('/')[0].casefold(),row['footprint'],int(row['flat_pads'])>0)
        if row['component_kind']=='chip' and row['soldered']=='THT' and chip_name(row['value']):
            self.pins[chip_name(row['value'])].add(int(row['drilled_pads']))

    def pins_of(self,row):
        pins = self.pins.get(chip_name(row['value'] or row['part_number'] or row['description']),())
        return min(pins) if len(pins)==1 else 0

    def misfit(self,number,row):
        """The value that this number has for most other makers, if this component has another one"""
        value = own_value(row)
        if not value or number not in self.values:
            return ''
        own = maker(row['local_repo'])
        others = {v:[text for m,text in sorted(said.items()) if m!=own] for v,said in self.values[number].items()}
        most = max(map(len,others.values()))
        if len(others.get(value,()))==most:
            return ''               # also if nobody else gives any value
        return others[min(v for v in others if len(others[v])==most)][0]

    def elsewhere(self,number,field,module):
        """(value, module, document) if all documents agree, and one of them doesn't belong to this module"""
        values = self.facts[number][field] if number in self.facts and field in self.facts[number] else {}
        if len(values)!=1:
            return None
        # Two makers have to say it: one can have written down a wrong number, or a similar part from another shop.
        if field not in ('component_kind','soldered') and len({maker(source[0]) for source,_ in next(iter(values.values()))})<2:
            return None
        found = [(order(m),m,source[1],value) for source,value in next(iter(values.values()))
                 for m in self.modules[source] if module not in self.modules[source]]
        return (min(found)[3],*min(found)[1:3]) if found else None

    def fill(self,row,facts):
        """`facts`: the columns that describe the kind and the soldering, in the order of the parts table"""
        row = dict(row,from_other_modules='',own_facts='')
        numbers = list(numbers_of(row))
        if row['component_kind']=='not a component':
            return row
        for number in numbers:
            if other := self.misfit(number,row):
                note = f"the number {row[number[0]].strip()} doesn't fit the value: in other modules, it stands for {other}"
                row['notes'] = ' | '.join(filter(None,[row['notes'],note]))
                numbers = []
                break
        own,sources,new = [row[k] for k in facts],[],{}
        for field in FILLED:
            blank = row[field] in ('','unknown') and not (row['variants'] and field in facts)
            found = [f for n in numbers if (f:=self.elsewhere(n,field,row['module']))] if blank else []
            if len({same(field,f[0]) for f in found})==1:
                new[field],module,document = min(found,key=lambda f:(order(f[1]),f[2]))
                sources.append(f'{field}: {module} {document}')
        if (row['soldered']=='unknown' and 'soldered' not in new and not row['variants'] and row['flat_pads']=='' and
                new.get('component_kind',row['component_kind'])!='panel hardware' and (shown:=self.footprints.learned(row['footprint']))):
            new['soldered'] = shown
            sources.append('soldered: '+BOARDS)
        row.update(new,from_other_modules=' | '.join(sources))
        if new.get('soldered')=='THT' and row['component_kind'] in ('chip','transistor') and not any(
                (f:=self.elsewhere(n,'component_kind',row['module'])) and f[0]==row['component_kind'] for n in numbers):
            row['component_kind'] = 'other'     # no board shows a typical THT package
        if 'component_kind' in new:
            row['kind_by_letters'] = 'no'
        if [row[k] for k in facts]!=own:
            row['own_facts'] = json.dumps(own)
        return row

    def completed(self,parts,facts):
        """The parts of one module, with what other modules show"""
        parts,boms = [self.fill(r,facts) for r in parts],defaultdict(list)
        for row in parts:
            if row['kind']=='BOM':
                boms[row['document']].append(row)
        for rows in boms.values():
            sockets = [(min(numbers_in(r)),socket_pins(r)) for r in rows if r['component_kind']=='chip socket']
            chips = [r for r in rows if r['soldered'] in ('THT','unknown') and (r['component_kind']=='chip' or
                     r['component_kind']=='unknown' and self.pins_of(r))] if sockets else []
            fitting = {id(r) for r in chips_with_socket([(r,max(numbers_in(r)),self.pins_of(r)) for r in chips],sockets)}
            for row in chips:
                if id(row) in fitting and row['soldered']=='unknown':
                    row['own_facts'] = row['own_facts'] or json.dumps([row[k] for k in facts])
                    row['soldered'] = 'THT'
                    row['from_other_modules'] = ' | '.join(filter(None,[row['from_other_modules'],'soldered: '+BOARDS]))
        return parts

    def table(self):
        for number in sorted(self.users):
            facts,line,against = self.facts.get(number,{}),{},[]
            for field in FILLED:
                values = facts.get(field,{})
                if len(values)==1:
                    line[field] = Counter(v for _,v in next(iter(values.values()))).most_common(1)[0][0]
                elif values:
                    against.append(field+': '+' / '.join(sorted(e[0][1] for e in values.values())))
            spelling = self.spelling[number].most_common(1)[0][0]
            line[number[0]] = spelling
            yield dict(line,number_in=number[0],number=spelling,modules=' '.join(sorted(self.users[number],key=order)),
                       contradictions=' | '.join(against))


def order(module):
    return int(re.sub(r'\D','',module) or 0),module
