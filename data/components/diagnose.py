#!/usr/bin/env python3
"""Tables for finding patterns that the program doesn't know yet. They change no result, and the program doesn't use them.

  python3 data/components/diagnose.py

Run it after update.py. It uses the results in data/components/current, or --input and --output as update.py does. It writes these files to the folder 'diagnosis' in the output folder:

- bom-headings.tsv: one line for each different heading in the BOMs, with samples
- bom-columns.tsv: the same, but with one line for each column of each BOM
- boms-not-read.tsv: files that look like a BOM, but in which the program found no table, or which it couldn't read
- unknown-words.tsv: words that the word list doesn't contain, in the names of components whose kind or soldering is open
- open-components.tsv: these components themselves, only for modules without an answer
- boards-disagree.tsv: components in BOMs and schematics where the program says SMD or THT, but the boards of other makers
  show the opposite for the same footprint name

A module is 'unclear' here if the program reads its components, but has no answer, and the main table has none either. In
unknown-words.tsv and open-components.tsv, these modules come first."""
import sys
sys.dont_write_bytecode = True

from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re

import ibom
import tables
from common import (DOCS, Problem, Words, archive_parts, index, inputs, message, norm,
                    options, parallel, read_table, tsv)
from find import Ownership
from parts_table import Classifier, ref_letters
from patterns import bom_name, decode_text, footprint_name, word_tokens
from solder import IGNORE
from sources import extension, load_member

COLUMNS = 'modules modules_without_answer repo document table table_used column heading taken_for why filled rows sample'.split()
HEADINGS = ('heading spellings columns boms modules modules_without_answer taken_for not_used_because in_list '
            'without_answer sample_1 bom_1 sample_2 bom_2 sample_3 bom_3').split()
NOT_READ = 'modules modules_without_answer repo document reason sample'.split()
UNKNOWN = ('word unclear_modules repos components modules modules_without_answer found_in kind_open soldering_open letters without_answer '
           'example_1 example_2 example_3').split()
OPEN = 'module unclear repo document kind references count component_kind soldered value footprint title description marks notes'.split()
DISAGREE = 'module repo document kind references count component_kind value footprint program_says boards_show makers'.split()

HERE = Path(__file__).resolve().parent
found = []
ways = []                       # where the tables of each way to read a PDF begin in `found`
plain_analyse, plain_read = tables.analyse, tables.read_tables


def recorded(headings,rows,words):
    """The program's own function, but it also keeps the raw table."""
    plan = plain_analyse(headings,rows,words)
    found.append((headings,rows,plan))
    return dict(plan,number=len(found)-1)


def read_in_one_way(*args,**more):
    ways.append(len(found))
    return plain_read(*args,**more)


def reasons(plan):
    """Column -> why the program doesn't use it. The names of the columns stand in front of the reasons."""
    result,rest = {},list(plan['omitted'])
    for i,name in enumerate(plan['names']):
        if rest and rest[0].startswith(name+' ('):
            result[i] = rest.pop(0)[len(name)+2:-1]
    return result


def sample(cells,n=3):
    return ' ¦ '.join([' '.join(c.split())[:60] for c in cells if c.strip()][:n])


def of_table(data,path,words,rules):
    found.clear()
    ways.clear()
    tables.analyse,tables.read_tables = recorded,read_in_one_way
    try:
        plans,reason = tables.inspect_tables(data,path,extension(path),words,rules)
    finally:
        tables.analyse,tables.read_tables = plain_analyse,plain_read
    if 'iBOM' in plans:
        return None,''
    used = {t['number']:kind for kind,plan in plans.items() for t in plan['tables']}
    # The program reads a PDF in two ways and uses the better one. Only that one counts here.
    second = len(ways)>1 and (any(n>=ways[1] for n in used) or not used and ways[1]==0)
    result = []
    for number,(heads,rows,plan) in enumerate(found):
        if len(ways)>1 and (number>=ways[1])!=second:
            continue
        why = reasons(plan)
        for i,name in enumerate(plan['names']):
            cells = [r[i] if i<len(r) else '' for r in rows]
            heading = heads[i] if i<len(heads) else ''
            if not heading.strip() and not any(c.strip() for c in cells):
                continue
            key = plan['keys'][i]
            result.append(dict(table=number+1,table_used=used.get(number,'no'),column=i+1,heading=' '.join(heading.split()),
                taken_for='left out by the word list' if key=='ignore' else (key or 'nothing').replace('_',' '),why=why.get(i,''),
                filled=sum(bool(c.strip()) for c in cells),rows=len(rows),sample=sample(cells)))
    return result,reason


def of_ibom(data,words):
    text,_ = decode_text(data)
    pcb,config = ibom.literal(text,'pcbdata'),ibom.literal(text,'config')
    fields = pcb.get('bom',{}).get('fields',{})
    rows = list(fields.values()) if isinstance(fields,dict) else fields
    result = []
    for i,name in enumerate(config.get('fields',[])):
        cells = [str(r[i]) for r in rows if isinstance(r,list) and i<len(r) and r[i] is not None]
        key = words.heading(name)
        result.append(dict(table=1,table_used='iBOM',column=i+1,heading=name,why='' if key else 'unrecognised',
            taken_for='left out by the word list' if key=='ignore' else (key or 'nothing').replace('_',' '),
            filled=sum(bool(c.strip()) for c in cells),rows=len(cells),sample=sample(cells)))
    return result


def first_lines(data,path,words,rules):
    """What a file without a usable table looks like."""
    ext = extension(path)
    try:
        if ext in ('xls','xlsx','ods'):
            rows = [r for _,t in tables.spreadsheet(data,ext,rules,set()) for r in t]
        else:
            text = tables.pdf_text(data) if ext=='pdf' else re.sub(r'<[^>]*>',' ',decode_text(data)[0])
            rows = [[line] for line in text.splitlines() if line.strip()]
        return ' / '.join(sample([' ; '.join(filter(None,r))],1)+'' for r in rows[:6])
    except Exception as err:
        return message(err)


def read_repo(repo,root,docs,places,skips,rules):
    words,entries = Words(),{r['path']:r for r in index(root,repo)}
    owners = Ownership(places,skips)
    columns,missed = [],[]
    for d in docs:
        path = d['document']
        named = bom_name(path)
        modules = [m for m in d['modules'].split(' | ') if m] or (owners.lookup(path)[0] if named else [])
        if not modules or not (d['kind'] in ('BOM','iBOM') or named and d['kind'] in ('not a document','unknown')):
            continue
        about = dict(modules=' | '.join(modules),repo=repo,document=path)
        try:
            data = load_member(root,entries[archive_parts(path)[0]],path,rules,{})
        except Exception as err:
            missed.append(dict(about,reason=message(err)))
            continue
        try:
            if d['kind']=='iBOM':
                result,reason = of_ibom(data,words),d['reason']
            else:
                result,reason = of_table(data,path,words,rules)
        except Exception as err:
            result,reason = [],message(err)
        # An iBOM without columns of its own still says everything with its pads.
        if d['kind'] in ('not a document','unknown') or d['status']!='readable' or (not result and d['kind']=='BOM'):
            missed.append(dict(about,reason=' | '.join(dict.fromkeys(filter(None,[*d['reason'].split(' | '),reason]))),sample=first_lines(data,path,words,rules)))
        columns += [dict(about,**c) for c in result or []]
    return columns,missed


def collate(columns,blank,words):
    groups = defaultdict(list)
    for c in columns:
        # Columns without a heading are only alike if the program takes them for the same.
        groups[norm(c['heading']) or c['heading'],'' if c['heading'] else c['taken_for']].append(c)
    for (name,_),cs in groups.items():
        modules = {m for c in cs for m in c['modules'].split(' | ')}
        spellings = Counter(c['heading'] for c in cs)
        row = dict(heading=name or '(no heading)',spellings=' ¦ '.join(s for s,_ in spellings.most_common(6)),columns=len(cs),
            boms=len({(c['repo'],c['document']) for c in cs}),modules=len(modules),modules_without_answer=len(modules & blank),
            taken_for=' ¦ '.join(f'{k}: {n}' for k,n in Counter(c['taken_for'] for c in cs).most_common()),
            not_used_because=' ¦ '.join(f'{k}: {n}' for k,n in Counter(c['why'] for c in cs if c['why']).most_common()),
            in_list='field-names' if name in words.fields else 'unclear-field-names' if name in words.unclear
                    else 'known words' if words.heading(name) else '',
            without_answer=shorter(modules & blank))
        # Samples from different modules, and modules without an answer first
        seen,n = set(),0
        for c in sorted(cs,key=lambda c:(not set(c['modules'].split(' | ')) & blank,not c['sample'],c['repo'],c['document'])):
            if c['modules'] in seen or not c['sample']:
                continue
            seen.add(c['modules'])
            n += 1
            row.update({f'sample_{n}':c['sample'],f'bom_{n}':c['repo']+'/'+c['document']})
            if n==3:
                break
        yield row


def shorter(modules,n=12):
    names = sorted(modules,key=lambda s:int(re.sub(r'\D','',s) or 0))
    return ' '.join(names[:n])+(f' (+{len(names)-n})' if len(names)>n else '')


def is_open(row):
    """A component that the program uses, but whose kind or soldering it doesn't know"""
    return (row['used']=='yes' and row['component_kind'] not in IGNORE and
            (row['component_kind']=='unknown' or row['soldered'] not in ('SMD','THT','SMD or THT')))


def open_components(out,blank,unclear):
    """Only from the documents that the answer comes from"""
    sources = {r['module']:r['source'].split(' | ') for r in read_table(out/'answers.tsv',output=True)}
    for r in read_table(out/'parts-table.tsv',output=True):
        if r['module'] in blank and r['kind'] in sources[r['module']] and is_open(r):
            yield dict(r,repo=r['local_repo'],unclear='yes' if r['module'] in unclear else 'no',references=' '.join(json.loads(r['references'])))


def name_of(row):
    """The footprint name that counts for the comparison: without the library, capitals and punctuation marks"""
    name = norm(footprint_name(row['footprint']))
    return name if re.search(r'\d',name) and row['component_kind'] not in (*IGNORE,'panel hardware') else ''


def maker(row):
    return row['local_repo'].split('/')[0].casefold()


def boards_disagree(rows):
    """`rows`: the whole parts table. All names are collected first, so the order of the modules makes no difference."""
    shown = defaultdict(lambda:defaultdict(set))         # name -> maker -> what the pads show
    for r in rows:
        if r['kind'] in ('board','iBOM') and name_of(r):
            flat,drilled = int(r['flat_pads'] or 0),int(r['drilled_pads'] or 0)
            if flat or drilled:
                shown[name_of(r)][maker(r)].add('SMD' if flat else 'THT')
    result = {}
    for r in rows:
        if r['used']!='yes' or r['kind'] not in ('BOM','schematic') or r['soldered'] not in ('SMD','THT') or not name_of(r):
            continue
        others = [said for who,said in shown.get(name_of(r),{}).items() if who!=maker(r)]
        pads = set().union(*others)
        if len(others)<2 or len(pads)!=1 or r['soldered'] in pads:
            continue
        line = dict(r,repo=r['local_repo'],program_says=r['soldered'],boards_show=next(iter(pads)),makers=len(others))
        same = result.setdefault(tuple(line[k] for k in DISAGREE if k not in ('references','count')),dict(line,references=[],count=0))
        same['references'] += json.loads(r['references'])
        same['count'] += int(r['count'])
    return [dict(r,references=' '.join(r['references'])) for r in result.values()]


def unknown_words(out,blank,unclear):
    """Words, and words with the number after them, because the word list also has entries such as `sot 23`."""
    classifier = Classifier()
    known = {t for r in classifier.rows for t in r['word'].split()}
    cache = {}
    def words_of(text,footprint):
        if (text,footprint) not in cache:
            tokens = word_tokens(text)
            inside = set()
            for size in classifier.lengths:
                for i in range(len(tokens)-size+1):
                    if ' '.join(tokens[i:i+size]) in classifier.rank:
                        inside.update(range(i,i+size))
            result = set()
            for i,t in enumerate(tokens):
                if i in inside or t=='×' or classifier.restore.get(t) and footprint:
                    continue
                if t.isdigit():
                    if footprint and len(t)>2:
                        result.add(t)
                    continue
                if len(t)>1 and t not in known:
                    result.add(t)
                if i+1<len(tokens) and tokens[i+1].isdigit() and i+1 not in inside:
                    result.add(t+' '+tokens[i+1])
            cache[text,footprint] = result
        return cache[text,footprint]
    repo_of = {}
    words = defaultdict(lambda:dict(parts={},where=Counter(),kind=set(),solder=set(),letters=Counter(),examples={}))
    for r in read_table(out/'parts-table.tsv',output=True):
        if not is_open(r):
            continue
        repo_of[r['module']] = r['local_repo']
        kind,solder = r['component_kind']=='unknown',r['soldered'] not in ('SMD','THT')
        refs = json.loads(r['references'])
        # A component that is in two documents of a module counts once.
        ids = {(r['module'],ref):1 for ref in refs if ref} or {(r['module'],r['document'],r['value'],r['footprint'],r['description']):int(r['count'])}
        value = '' if tables.VALUE.fullmatch(''.join(r['value'].split())) else r['value']
        for field,text in (('footprint',footprint_name(r['footprint'])),('value',value),('description',r['description']),('title',r['title'])):
            for word in words_of(text,field=='footprint'):
                w = words[word]
                w['parts'].update(ids)
                w['where'][field] += len(ids) if refs else r['count'] and int(r['count'])
                w['kind'].update(ids if kind else ())
                w['solder'].update(ids if solder else ())
                w['letters'].update({ref_letters(ref) or '-':1 for ref in refs[:1]} or {'-':1})
                if len(w['examples'])<8 or r['module'] in blank:
                    w['examples'].setdefault(r['module'],f"{r['module']} {r['document'].split('/')[-1]}: {' '.join(refs[:3])} | {r['value'][:40]} | {r['footprint'][:60]} | {r['description'][:80]}")
    for word,w in words.items():
        modules = {i[0] for i in w['parts']}
        examples = [w['examples'][m] for m in sorted(w['examples'],key=lambda m:(m not in unclear,m not in blank,m))][:3]
        # The repos of the unclear modules, or else of all modules, with the number of modules
        repos = Counter(repo_of[m] for m in sorted(modules & unclear or modules))
        yield dict(word=word,unclear_modules=len(modules & unclear),repos=' '.join(f'{k}:{n}' for k,n in repos.most_common(8)),components=sum(w['parts'].values()),modules=len(modules),modules_without_answer=len(modules & blank),
            found_in=' '.join(f'{k}:{n}' for k,n in w['where'].most_common()),
            kind_open=sum(w['parts'][i] for i in w['kind']),soldering_open=sum(w['parts'][i] for i in w['solder']),
            letters=' '.join(k for k,_ in w['letters'].most_common(5)),without_answer=shorter(modules & unclear) or shorter(modules & blank),
            **{f'example_{i}':e for i,e in enumerate(examples,1)})


def run(root,out):
    places,skips,rules,_ = inputs(root)
    blank = {r['module'] for r in read_table(out/'answers.tsv',output=True) if not r['answer']}
    csv.field_size_limit(10**9)
    with (HERE.parent/'modules.tsv').open(encoding='utf-8',newline='') as f:
        no_table = {r['id'] for r in csv.DictReader(f,delimiter='\t') if not r['components']}
    unclear = {r['module'] for r in read_table(out/'answers.tsv',output=True) if r['source'] and not r['answer']} & no_table
    docs,by_place,by_skip = defaultdict(list),defaultdict(list),defaultdict(list)
    for r in read_table(out/'documents.tsv',DOCS,output=True):
        docs[r['local_repo']].append(r)
    for r in places:
        by_place[r['repo']].append(r)
    for r in skips:
        by_skip[r['repo']].append(r)
    columns,missed = [],[]
    for repo,result,error in parallel(read_repo,[(r,root,docs[r],by_place[r],by_skip[r],rules) for r in sorted(docs)]):
        if error:
            raise Problem(repo+': '+error)
        columns += result[0]
        missed += result[1]
    for r in columns+missed:
        r['modules_without_answer'] = ' | '.join(m for m in r['modules'].split(' | ') if m in blank)
    folder = out/'diagnosis'
    most = lambda r:(-r['modules'],-r['modules_without_answer'],r.get('heading') or r.get('word'))
    headings = sorted(collate(columns,blank,Words()),key=most)
    unknown = sorted(unknown_words(out,blank,unclear),key=lambda r:(-r['unclear_modules'],-r['modules_without_answer'],-r['modules'],r['word']))
    tsv(folder/'bom-columns.tsv',COLUMNS,columns)
    tsv(folder/'bom-headings.tsv',HEADINGS,headings)
    tsv(folder/'boms-not-read.tsv',NOT_READ,missed)
    tsv(folder/'unknown-words.tsv',UNKNOWN,unknown)
    tsv(folder/'open-components.tsv',OPEN,sorted(open_components(out,blank,unclear),key=lambda r:(r['unclear']=='no',r['repo'])))
    disagree = boards_disagree(list(read_table(out/'parts-table.tsv',output=True)))
    tsv(folder/'boards-disagree.tsv',DISAGREE,disagree)
    print(f"{sum(r['count'] for r in disagree)} components in {len(disagree)} lines contradict the boards of other makers")
    print(f"{len({(c['repo'],c['document']) for c in columns})} BOMs, {len(columns)} columns, {len(headings)} different headings, "
          f'{len(missed)} files not read, {len(unknown)} unknown words, {len(blank)} modules without an answer, {len(unclear)} of them unclear')


if __name__=='__main__':
    try:
        run(*options())
    except (OSError,ValueError) as e:
        sys.exit(message(e))
