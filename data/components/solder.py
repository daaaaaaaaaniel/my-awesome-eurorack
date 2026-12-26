"""Step 4. Exact threshold states for the soldering question."""
from collections import Counter, defaultdict
from itertools import combinations, product
from math import comb
import json

from part_numbers import highest
from parts_table import CLASS, Matches, refkey, socketed, valkey
from patterns import placeholder

# spec-beta.md: How does the program work out the answer?
# Only these facts can affect the decision. Six THT others already pass
# the threshold. A THT chip passes it on its own.
# (any soldering, any SMD, THT threshold count, at least one non-panel core part)
EMPTY = (False,False,0,False)
ZERO = {EMPTY}
IGNORE = ('accessory','not a component')
OPTIONAL = {'not fitted','not in BOM','board only'}


def combine(left,right):
    return {(a or x,b or y,min(6,c+z),d or w)
            for a,b,c,d in left for x,y,z,w in right}


def repeated(states,n):
    # All components can vary independently. Stop when adding one more
    # cannot change the set of possible answers, even for a huge quantity.
    result = ZERO
    for _ in range(n):
        after=combine(result,states)
        if after==result:
            break
        result=after
    return result


def verdict(state):
    present,smd,tht,_ = state
    if not present:
        return ''
    if not smd:
        return 'THT'
    return 'both' if tht==6 else 'SMD'


# spec-beta.md: What do the maker's marks mean for the builder?
# crutch-beta.md: Marks that are meant for the factory
FACTORY = {'not fitted','not in BOM'}


def marks_of(row):
    return set(row['marks'].split(' | '))


def factory_marks(rows):
    """The marks that one document uses for THT panel hardware."""
    return {m for r in rows if r['component_kind']=='panel hardware' and r['soldered']=='THT'
            for m in marks_of(r) & FACTORY}


def builder_needs(kind,solder,marks,factory):
    """Does the builder need a component in spite of its marks? False if the document doesn't say it."""
    optional = marks & OPTIONAL
    return not optional or kind=='panel hardware' or (solder=='THT' and optional <= factory)


# spec-beta.md: What if the documents are incomplete?
def possibilities(info,marks,shared,issues,factory=frozenset()):
    kind,solder,package,chip_letter,_ = info
    if kind in IGNORE:
        return ZERO
    options = set()
    if not builder_needs(kind,solder,marks,factory):
        issues.add('optional components')
        options.add(EMPTY)
    if shared:
        issues.add('shared document')
        options.add(EMPTY)
    if kind=='unknown':
        # What is SMD has to be soldered, whatever it is.
        if package!='yes' and solder!='SMD':
            issues.add('unknown component kind')
            options.add(EMPTY)
        kind='other'
    if solder=='SMD or THT':
        # The builder follows the other components here, so this one never adds SMD, nor to the number of THT parts.
        options.add((True,False,0,kind!='panel hardware'))
        return options
    if solder=='unknown':
        issues.add('unknown mounting')
    if solder!='THT':
        options.add((True,True,0,kind!='panel hardware'))
    if solder!='SMD':
        tht = kind
        if solder=='unknown' and kind in ('chip','transistor'):
            tht='other'
        score={'chip':6,'chip socket':6,'other':1}.get(tht,0)
        options.add((True,False,score,tht not in ('panel hardware','transistor')))
        if solder=='unknown' and chip_letter=='yes' and kind in ('chip','transistor'):
            options.add((True,False,6,True))
    return options


def overlap(occurrences,issues):
    # One part may have been described once per document. Preserve the
    # largest count in any single document, up to the sum of all counts.
    counts = Counter(doc for doc,opts in occurrences)
    minimum = max(counts.values())
    if len(counts)==1:
        state=ZERO
        for _,opts in occurrences:
            state=combine(state,opts)
        return state
    issues.add('same reference and value in several documents')
    # A retained occurrence represents the part. Any others can refer to
    # it, with at most one occurrence from each document per physical part.
    by_count = {0:ZERO}
    for _,opts in occurrences:
        nxt=by_count.copy()
        for count,before in by_count.items():
            n=min(minimum,count+1)
            nxt[n]=nxt.get(n,set()) | combine(before,opts)
        by_count=nxt
    return by_count[minimum]


def subset(options,n):
    if all(o==options[0] for o in options):
        return repeated(options[0],n)
    table = {0:ZERO}
    for opts in options:
        for i in sorted(table,reverse=True):
            if i<n:
                table[i+1]=table.get(i+1,set()) | combine(table[i],opts)
    return table[n]


def conclusions(rows,shared_docs=()):
    """One row per group of parts. No guesses about which document to use here.
    Returns the answer, the reason if there is none, and every answer that is possible."""
    issues=set()
    base = ZERO
    named = defaultdict(list)
    shorter = []
    shared=False
    by_doc = defaultdict(list)
    for row in rows:
        by_doc[row['document']].append(row)
    factory = {doc:factory_marks(group) for doc,group in by_doc.items()}
    for row in rows:
        doc = row['document']
        shared |= doc in shared_docs
        refs=json.loads(row['references'])
        n=int(row['count'])
        q=highest(row)
        if q!=n:
            issues.add('quantity and references disagree')
        variants=json.loads(row['variants']) if row['variants'] else [[row[k] for k in CLASS]]
        choices = [possibilities(v,marks_of(row),doc in shared_docs,issues,factory[doc]) for v in variants]
        if not refs:
            counts = repeated(choices[0],n)
            if q!=n:
                counts = counts | repeated(choices[0],q)
            base=combine(base,counts)
            continue
        if len(choices)==1:
            choices*=len(refs)
        records = [((refkey(ref),valkey(row['value'])),doc,opts) for ref,opts in zip(refs,choices)]
        # GAP: The smaller quantity may describe any subset. Unnamed extra
        # parts have the possible kinds of this row, with no invented labels.
        if q<n:
            shorter.append((records,q))
            continue
        if q>n:
            extra=set().union(*choices)
            base=combine(base,ZERO | repeated(extra,q-n))
        for key,source,opts in records:
            if key[0]:
                named[key].append((source,opts))
            else:
                base=combine(base,opts)

    # Only a mismatch whose names also occur in another document can
    # change how many duplicates can be merged. Isolate those cases.
    owners=defaultdict(set)
    for key,items in named.items():
        owners[key].update(d for d,_ in items)
    for records,q in shorter:
        for key,d,_ in records:
            owners[key].add(d)
    linked=[]
    affected=set()
    size=1
    for records,q in shorter:
        if not any(len(owners[k])>1 for k,_,_ in records):
            options=[o for _,_,o in records]
            base=combine(base,subset(options,q) | subset(options,len(records)))
        else:
            size*=1+comb(len(records),q)
            if size>50000:
                return '', 'incomplete · too many overlapping quantity conflicts', set()
            linked.append([records,*combinations(records,q)])
            affected.update(k for k,_,_ in records)
    for key,items in named.items():
        if key not in affected:
            base=combine(base,overlap(items,issues))
    states=set()
    for selection in product(*linked):
        groups = {key:list(named[key]) for key in affected}
        for records in selection:
            for key,doc,opts in records:
                groups[key].append((doc,opts))
        current=base
        for group in groups.values():
            if group:
                current=combine(current,overlap(group,issues))
        states.update(current)
    answers={verdict(s) for s in states if not shared or s[3]}
    if len(answers)==1 and '' not in answers:
        return next(iter(answers)),'',answers
    if not answers:
        return '', 'incomplete · no possible assignment of shared parts', answers
    return '', 'incomplete · '+(', '.join(sorted(issues)) or 'no relevant components'), answers


# spec-beta.md: What if a document is missing or unreadable?
def problems(docs):
    return {d['status']+' '+d['kind'] for d in docs
            if d['status']!='readable' and d['kind'] in ('board','schematic','BOM')}


# spec-beta.md: When do gerbers show that everything is THT?
# crutch-beta.md: Gerbers for every board
def gerbers_show_tht(docs,boards):
    """`boards` is the number of documents that the program uses for the answer."""
    layers = [d for d in docs if d['kind']=='gerbers']
    tht = [d for d in layers if d['gerbers']=='no flat pads, but holes for components']
    return (len(tht)>=max(1,boards) and not problems(docs) and
            all(d['status']=='readable' and d['gerbers'].startswith('no flat pads') for d in layers))


# spec-beta.md: When isn't a BOM enough for `THT`?
def names_chip(rows):
    return any(info[0] in ('chip','chip socket','transistor') for row in rows for info,_ in facts(row))


def bom_is_enough(bom,schematic,gerbers):
    """`schematic`: the rows of the schematics that the program can read. `gerbers`: do they show that everything is THT?
    Returns what the answer rests on, or nothing."""
    if names_chip(bom):
        return ['BOM']
    if schematic and not names_chip(schematic):
        return ['BOM','schematic']
    return ['BOM','gerbers'] if gerbers else []


# spec-beta.md: What if the documents are incomplete?
# spec-beta.md: What if the SMD components are optional?
def answer_with_optional(everything,needed):
    """`everything` and `needed`: the answers that are possible with all components, and without the optional ones.
    Returns which of the two counts, or nothing if nobody knows it."""
    if needed=={'THT'}:
        return 'needed'
    return '' if 'THT' in needed and everything!={'THT'} else 'everything'


def settled_by_gerbers(answer,possible,docs,boards):
    return not answer and 'THT' in possible and gerbers_show_tht(docs,boards)


# spec-beta.md: Which documents does the program use for the answer? (The documents of a module complete each other.)
def filled(info,same,sockets=()):
    """Take over an unknown kind or soldering from the same component elsewhere, if all that say something agree.
    `sockets`: rows elsewhere that name a chip socket with this reference.
    Returns the facts, and the rows that they come from."""
    kind,solder,package,letter,by_letters = info
    # A chip and its socket can have the same reference, but they are two components.
    same = [r for r in same if r['component_kind']!='chip socket']
    kinds = {r['component_kind'] for r in same}-{'unknown','mixed'}
    # The letters of a reference are only a habit, so a kind that the others name counts more.
    named = {r['component_kind'] for r in same if r['kind_by_letters']=='no'}-{'unknown','mixed'}
    if by_letters=='yes' and len(named)==1 and kind not in named:
        kind,by_letters = next(iter(named)),'no'
    solders = {r['soldered'] for r in same}-{'unknown','mixed',''}
    if kind=='unknown' and len(kinds)==1:
        kind = next(iter(kinds))
    if solder=='unknown' and len(solders)==1:
        solder = next(iter(solders))
    if sockets and not solders and (kind,solder)==('chip','unknown'):
        return list(socketed((kind,solder,package,letter,by_letters))),[r for r in same if kind!=info[0] and r['component_kind']==kind]+list(sockets)
    helpers = [r for r in same if (kind!=info[0] and r['component_kind']==kind) or (solder!=info[1] and r['soldered']==solder)]
    if not helpers or kind in IGNORE:
        return [kind,solder,package,letter,by_letters],helpers
    if solder=='THT' and kind in ('chip','transistor') and not any(
            r['component_kind']==kind and r['soldered']=='THT' for r in same):
        kind = 'other'
    return [kind,solder,package,letter,by_letters],helpers


def own(row):
    """The row without the kind and the soldering that come from another module"""
    return dict(row,**dict(zip(CLASS,json.loads(row['own_facts'])))) if row.get('own_facts') else row


def refilled(row,was):
    """Take them back, as far as the module's own documents have left something open."""
    if not was.get('own_facts') or 'unknown' not in (row['component_kind'],row['soldered']):
        return row
    if [row[k] for k in CLASS]==json.loads(was['own_facts']):
        return dict(row,**{k:was[k] for k in CLASS})
    kind = was['component_kind'] if row['component_kind']=='unknown' else row['component_kind']
    solder = was['soldered'] if row['soldered']=='unknown' else row['soldered']
    if solder=='THT' and row['soldered']=='unknown' and kind in ('chip','transistor') and kind!=was['component_kind']:
        kind = 'other'
    return dict(row,component_kind=kind,soldered=solder)


def completed(parts):
    """The parts of each document, with the gaps that other documents of the module fill. The parts table stays as it is.
    `filled_by`: the documents that filled a gap in a row."""
    def gap(row):
        return ('unknown' in (row['component_kind'],row['soldered']) or row['kind_by_letters']=='yes' or row['variants']) and row['references']!='[]'
    # What the module's own documents say counts more than a part number from another module.
    before,parts = parts,{source:[own(r) for r in rows] for source,rows in parts.items()}
    if len(parts)<2 or not any(gap(r) for rows in parts.values() for r in rows):
        return before
    index = {source:Matches(rows) for source,rows in parts.items()}
    def of(source,row):
        refs = json.loads(row['references'])
        infos = json.loads(row['variants']) if row['variants'] else [[row[k] for k in CLASS]]*len(refs)
        found,sources = [],[]
        for ref,info in zip(refs,infos):
            helpers = []
            if ('unknown' in info[:2] or info[4]=='yes') and not placeholder(ref):
                info,helpers = filled(info,[r for other,m in index.items() if other!=source for r in m.matches(ref,row)],
                                      [r for other,m in index.items() if other!=source for r in m.sockets(ref)])
            found.append(tuple(info))
            sources += [(r['document'],r['kind']) for r in helpers]
        if found==[tuple(i) for i in infos]:
            return [row]
        row = dict(row,filled_by=sorted(set(sources)))
        if row['quantity'] not in ('',row['count']):
            # Both numbers stay on one line.
            common = [v[0] if len(set(v))==1 else 'mixed' for v in zip(*found)]
            return [dict(row,**dict(zip(CLASS,common)),variants=json.dumps(found) if 'mixed' in common else '')]
        groups = defaultdict(list)
        for ref,info in zip(refs,found):
            groups[info].append(ref)
        return [dict(row,**dict(zip(CLASS,info)),references=json.dumps(names),count=str(len(names)),variants='',
                     quantity=row['quantity'] and str(len(names))) for info,names in groups.items()]
    result = defaultdict(list)
    for source,rows in parts.items():
        result[source] = [refilled(r,was) for row,was in zip(rows,before[source])
                          for r in (of(source,row) if gap(row) else [row])]
    return result


# crutch-beta.md: BOMs and schematics that only name THT parts
def facts(row):
    """(facts, number of components) in a row"""
    if row['variants']:
        return [(v,1) for v in json.loads(row['variants'])]
    return [([row[k] for k in CLASS],int(row['count']))]


def named_tht(documents):
    """How many THT components of the kind `other` the documents name together. One that is in two of them counts once."""
    named,loose = Counter(),[0]
    for group in documents:
        here,n = Counter(),0
        for row,i,(info,count) in group:
            if list(info[:2])==['other','THT']:
                refs = json.loads(row['references'])
                for ref in refs[i:i+1] if row['variants'] else refs:
                    here[refkey(ref),valkey(row['value'])] += 1
                n += 0 if refs else count
        named |= here
        loose.append(n)
    # Without a value, the reference is enough.
    valued = {ref for ref,value in named if value}
    return sum(n for (ref,value),n in named.items() if value or ref not in valued)+max(loose)


def rest_is_tht(rows):
    """Do all BOMs of a module together, or all schematics, name at least ten THT components of the kind `other`, and nothing that is SMD?"""
    by_doc = defaultdict(list)
    for row in rows:
        by_doc[row['document']] += [(row,i,f) for i,f in enumerate(facts(row)) if f[0][0] not in IGNORE]
    known = [f for group in by_doc.values() for _,_,f in group]
    return (named_tht(by_doc.values())>=10 and
            # If the program recognises nothing in one of them, it can contain SMD components.
            all(any(info[0]!='unknown' for _,_,(info,_) in group) for group in by_doc.values() if group) and
            # Without a chip or a transistor, the BOM probably leaves out what the factory has already soldered.
            any(info[0] in ('chip','chip socket','transistor') for info,_ in known) and
            not any(info[1] in ('SMD','SMD or THT') for info,_ in known))


def rest_as_tht(rows):
    """The rows of the BOMs or schematics, with THT for what is still open, and the names of the documents that this was used for"""
    if not rest_is_tht(rows):
        return rows,[]
    result,used = [],[]
    for row in rows:
        settled = []
        for info,_ in facts(row):
            if info[1]=='unknown' and info[0] not in IGNORE:
                # Without a typical package, it isn't a THT chip.
                info = ['other' if info[0] in ('chip','transistor') else info[0],'THT',*info[2:]]
                used.append(row['document'])
            settled.append(info)
        common = [v[0] if len(set(v))==1 else 'mixed' for v in zip(*settled)]
        result.append(dict(row,**dict(zip(CLASS,common)),variants=json.dumps(settled) if 'mixed' in common else ''))
    return result,list(dict.fromkeys(used))


# spec-beta.md: Which documents does the program use for the answer?
# spec-beta.md: What if a document is missing or unreadable?
def choose(docs,parts):
    panels = None
    bad = []
    for kind in ('board','iBOM','layout drawing','BOM','schematic'):
        group = [d for d in docs if d['kind']==kind]
        missing = [d for d in group if d['status']=='missing']
        if missing and kind in ('board','schematic'):
            return '',[],[], 'missing '+kind
        if any(d['status']=='unreadable' for d in group):
            bad.append(kind)
            continue
        sources = [d for d in group if d['status']=='readable']
        rows = [p for d in sources for p in parts[d['document'],kind]
                if p['component_kind'] not in IGNORE and int(p['count'])>0]
        if any(p['component_kind']!='panel hardware' for p in rows):
            return kind,sources,rows,''
        if rows and not panels:
            panels=(kind,sources,rows,'')
    if problems(docs):
        return '',[],[], ', '.join(sorted(problems(docs)))+' · no other usable source'
    layers = [d for d in docs if d['kind']=='gerbers']
    if gerbers_show_tht(docs,len(panels[1]) if panels else 0):
        return 'gerbers',layers,[],''
    if panels:
        return panels
    if layers:
        return '',layers,[], 'incomplete · Gerbers do not establish THT'
    return '',[],[], 'unreadable '+', '.join(bad) if bad else 'not available · no relevant components'
