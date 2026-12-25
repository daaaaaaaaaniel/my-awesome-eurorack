"""Step 3, last part. What the documents of all modules say about each part number and order number.
spec-beta.md: What can a part number from another module show?"""
import sys
sys.dont_write_bytecode = True

from collections import Counter, defaultdict
import json
import re

from common import norm

NUMBERS = ['part_number','lcsc','mouser','digikey','tayda']
FILLED = ['component_kind','soldered','manufacturer',*NUMBERS,'voltage','power','tolerance']
TABLE = ['number_in','number',*FILLED,'modules','contradictions']


def plain(text):
    return ''.join(text.split()).upper()


# crutch-beta.md: Full part numbers
def full(number):
    return len(number)>=6 and bool(re.search(r'[^\W\d_]',number) and re.search(r'\d',number))


def numbers_of(row):
    for field in NUMBERS:
        number = plain(row[field])
        if number and (field!='part_number' or full(number)):
            yield field,number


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


class Known:
    """Number -> field -> value -> the documents that say it"""
    def __init__(self,rows):
        self.facts = defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
        self.modules = defaultdict(set)         # document -> its modules
        self.users = defaultdict(set)           # number -> modules
        self.spelling = defaultdict(Counter)
        for row in rows:
            source = row['local_repo'],row['document'].removeprefix(row['local_repo']+'/')
            if row['component_kind']=='not a component':
                continue
            for number in numbers_of(row):
                self.modules[source].add(row['module'])
                self.users[number].add(row['module'])
                self.spelling[number][row[number[0]].strip()] += 1
                for field,value in said(row):
                    if field!=number[0]:
                        entry = self.facts[number][field][same(field,value)]
                        if (source,value) not in entry:
                            entry.append((source,value))

    def elsewhere(self,number,field,module):
        """(value, module, document) if all documents agree, and one of them doesn't belong to this module"""
        values = self.facts[number][field] if number in self.facts and field in self.facts[number] else {}
        if len(values)!=1:
            return None
        found = [(order(m),m,source[1],value) for source,value in next(iter(values.values()))
                 for m in self.modules[source] if module not in self.modules[source]]
        return (min(found)[3],*min(found)[1:3]) if found else None

    def fill(self,row,facts):
        """`facts`: the columns that describe the kind and the soldering, in the order of the parts table"""
        row = dict(row,from_other_modules='',own_facts='')
        numbers = list(numbers_of(row))
        if not numbers or row['component_kind']=='not a component':
            return row
        own,sources,new = [row[k] for k in facts],[],{}
        for field in FILLED:
            blank = row[field] in ('','unknown') and not (row['variants'] and field in facts)
            found = [f for n in numbers if (f:=self.elsewhere(n,field,row['module']))] if blank else []
            if len({same(field,f[0]) for f in found})==1:
                new[field],module,document = min(found,key=lambda f:(order(f[1]),f[2]))
                sources.append(f'{field}: {module} {document}')
        row.update(new,from_other_modules=' | '.join(sources))
        if new.get('soldered')=='THT' and row['component_kind'] in ('chip','transistor') and not any(
                (f:=self.elsewhere(n,'component_kind',row['module'])) and f[0]==row['component_kind'] for n in numbers):
            row['component_kind'] = 'other'     # no board shows a typical THT package
        if 'component_kind' in new:
            row['kind_by_letters'] = 'no'
        if [row[k] for k in facts]!=own:
            row['own_facts'] = json.dumps(own)
        return row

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
