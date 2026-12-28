"""Table recognition (find) and extraction of the selected rows (extract)."""
import io
import re
import warnings
import zipfile
from collections import Counter
from itertools import zip_longest

from patterns import decode_text, joined_rows, layout, link_words, pdf_text, pdf_words, placed_words, running_titles, text_tables, word_tokens
from patterns import boundaries, VALUE, SHAPES, passive, multiple, footprint_name, bom_name
from patterns import EAGLE_PLACEMENT, eagle_placement, known_references, numbered_references, only_unit, schematic_name, split_quantities, valkey
from common import (MAX_CELLS, MAX_ENTRIES, MAX_FILE, MAX_TOTAL, NOTHING_FOUND, NOT_KNOWN, Problem, blocked,
                    check_xml, folded, is_number, norm, tidy, xml)
from patterns import most, quantity, reference_column, reference_words, references, version


# crutch-post-beta.md: Order numbers that name their shop
SHOP_AND_NUMBER = re.compile(r'\s*(mouser|digi-?key|lcsc|tayda)(?:[\s:.#]+(?:parts?|numbers?|p/n|pn|no|nr|num|id|sku|ref|reference|code|order|optional)+)*'
                             r'[\s:.#]+(\S+)\s*',re.I)
SHOP_FORMS = dict(mouser=r'\d{2,3}-(?!.*[,;]\d{2,3}-)\S+', digikey=r'[^\s,;]+-ND', lcsc=r'C\d+', tayda=r'A-\d+')


def number_with_shop(cell):
    """(shop, order number) if the cell contains nothing else"""
    m = SHOP_AND_NUMBER.fullmatch(cell)
    shop = m and m[1].casefold().replace('-','')
    return (shop,m[2]) if m and re.fullmatch(SHOP_FORMS[shop],m[2],re.I) else None


# spec-post-beta.md: How does the program read BOMs and placement files?
def string(x):
    if x is None:
        return ''
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x)


def ods(data):
    tree = xml(data)
    for item in tree.iter():
        item.tag = item.tag.split('}')[-1]
        item.attrib = {k.split('}')[-1]: v for k,v in item.attrib.items()}
    for sheet in tree.findall('.//spreadsheet/table'):
        rows = []
        total = 0
        for tr in sheet.iter('table-row'):
            row = []
            for c in tr:
                if c.tag not in ('table-cell','covered-table-cell'):
                    continue
                count = int(c.get('number-columns-repeated','1'))
                val = '\n'.join(''.join(p.itertext()) for p in c.findall('p'))
                val = val or c.get('string-value', c.get('value',''))
                if count > 16384 or count < 1:
                    raise Problem("ODS column limit")
                row.extend([val]*count)
            while row and not row[-1]:
                row.pop()
            if row:
                count = int(tr.get('number-rows-repeated','1'))
                total += count * sum(bool(v) for v in row)
                if count < 1 or total > MAX_CELLS:
                    raise Problem("ODS repetition limit")
                rows.extend([row]*count)
        yield sheet.get('name',''), rows


def compact(rows):
    """Bound filled cells, discarding empty formatting and unused columns."""
    cells, columns, total = [],set(),0
    for row in rows:
        used = {i:string(v) for i,v in enumerate(row) if v is not None and string(v).strip()}
        if used:
            total += len(used)
            if total>MAX_CELLS:
                raise Problem('filled cell limit')
            columns.update(used)
            cells.append(used)
    cols = sorted(columns)
    return [[row.get(i,'') for i in cols] for row in cells]


def spreadsheet(data, ext, rules, notices):
    if ext == 'xls':
        import xlrd
        if data.startswith(b'PK\x03\x04'):
            raise Problem("unexpected ZIP in XLS")
        book = xlrd.open_workbook(file_contents=data, on_demand=True,ragged_rows=True)
        try:
            for name in book.sheet_names():
                sh = book.sheet_by_name(name)
                yield name, compact(sh.row_values(i) for i in range(sh.nrows))
                book.unload_sheet(name)
        finally:
            book.release_resources()
        return
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries = z.infolist()
        if len(entries)>MAX_ENTRIES or sum(a.file_size for a in entries)>MAX_TOTAL:
            raise Problem("spreadsheet archive limit")
        for a in entries:
            if blocked(a.filename, rules) or a.file_size > MAX_FILE:
                raise Problem("blocked or oversized spreadsheet member")
        if ext == 'ods':
            for name,rows in ods(z.read('content.xml')):
                yield name,compact(rows)
            return
        # Validate before handing XML to openpyxl, including relationship files.
        for a in entries:
            if a.filename.lower().endswith(('.xml','.rels','.vml')):
                content = z.read(a)
                check_xml(content)
                if a.filename.startswith('xl/worksheets/') and b'<f' in content:
                    for cell in xml(content).iterfind('.//{*}c'):
                        if cell.find('{*}f') is not None and not cell.findtext('{*}v'):
                            notices.add('formula without a stored result')
                            break
    import openpyxl
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
    try:
        for sheet in book.worksheets:
            sheet.reset_dimensions()
            yield sheet.title, compact(sheet.iter_rows(values_only=True))
    finally:
        book.close()


def package(cell, words):
    if len(cell.split()) != 1:
        return False
    tokens = word_tokens(footprint_name(cell))
    return any(' '.join(tokens[i:i+size]) in words.packages
               for i in range(len(tokens)) for size in (1,2,3) if i+size<=len(tokens))


# crutch-post-beta.md: Tables that the program leaves out (Several versions in one spreadsheet)
def newest_sheets(tables):
    named = [(*version(name),name,rows) for name,rows in tables]
    newest = {}
    for base,number,_,_ in named:
        if number:
            newest[base] = max(number,newest.get(base,number))
    return [(name,rows) for base,number,name,rows in named if not number or number==newest[base]]


def inspect_tables(data, path, ext, words, rules):
    """Read a table once. Pass the column plan and raw cells to step 2."""
    if schematic_name(path):
        return {}, 'the name says that it is a schematic'
    notices = set()
    if ext=='pdf':
        # crutch-post-beta.md: Columns in a PDF or a text file. The better of the two tables counts.
        first = read_tables([('1',layout(pdf_text(data),notices))],path,ext,words,notices)
        notices = set()
        try:
            second = read_tables([('1',placed_words(pdf_words(data),notices))],path,ext,words,notices)
        except Problem:
            return first                # its text with all positions is too long
        best = second if described(second[0],words)>described(first[0],words) else first
        return best if bom_name(path) else enough_rows(*best,words)
    warning = ''
    if ext in ('xls','xlsx','ods'):
        tables = newest_sheets(list(spreadsheet(data, ext, rules, notices)))
    else:
        text, warning = decode_text(data)
        if ext in ('html','htm') and re.search(r'\bpcbdata\b', text, re.I):
            return {'iBOM': None}, warning
        tables = ((str(i), rows) for i,rows in enumerate(text_tables(text,ext,notices),1))
    return read_tables(tables,path,ext,words,notices,warning)


def described(plans,words):
    """How many components have a value, plus those with a footprint, plus those with a description"""
    total = 0
    for kind,plan in plans.items():
        for table in plan['tables']:
            for row in table['rows']:
                cells,_ = resolve(table['names'],table['keys'],row,words)
                qty = quantity(cells.get('quantity',''))
                n = len(references(cells.get('reference',''),qty)) or (qty or 0 if kind=='BOM' else 0)
                total += n*sum(bool(cells.get(k)) for k in ('value','footprint','description'))
    return total


# crutch-post-beta.md: File names that say what a file is
def enough_rows(plans,warning,words):
    """A PDF whose name doesn't say BOM needs eight rows with a reference and something else about the component."""
    if 'BOM' not in plans:
        return plans,warning
    n = 0
    for table in plans['BOM']['tables']:
        for row in table['rows']:
            cells,_ = resolve(table['names'],table['keys'],row,words)
            n += bool(references(cells.get('reference',''),quantity(cells.get('quantity','')))) and any(
                cells.get(k) for k in ('value','footprint','description','part_number'))
    if n>=8:
        return plans,warning
    return {k:p for k,p in plans.items() if k!='BOM'},f'only {n} rows name a component'+' and say something about it'


def read_tables(tables, path, ext, words, notices, warning=''):
    plans = []
    with warnings.catch_warnings(record=True) as diagnostics:
        warnings.simplefilter("always", UserWarning)
        for label, rows in tables:
            if sum(bool(v) for row in rows for v in row)>MAX_CELLS:
                raise Problem('filled cell limit')
            above = tidy(getattr(rows,'title',''))
            rows = [[tidy(v) for v in row] for row in rows]
            if ext not in ('pdf','html','htm','md','markdown','xls','xlsx','ods') and eagle_placement(rows):
                width = max(map(len,rows))
                plans.append(dict(names=[f'column {i+1}' for i in range(width)],keys=(EAGLE_PLACEMENT+[None]*width)[:width],
                                  rows=rows,omitted=[],label=label,titles=['']*len(rows)))
                continue
            rows = joined_rows(rows)
            titles = running_titles(rows,above,lambda t:ext!='pdf' or words.outright(t))
            # crutch-post-beta.md: Where a table begins and ends. Tables with the same headings share their columns.
            parts = list(boundaries(rows,words))
            if not parts:
                continue
            plan = analyse(parts[0][0],[r for _,start,end in parts for r in rows[start:end]],words)
            if ext in ('pdf','txt','pos'):
                plan = with_references(plan,words)
            plan = with_own_quantities(with_quantities(with_part_names(plan,words),words),words)
            plan = with_ordered(plan)
            begin = 0
            for n,(_,start,end) in enumerate(parts,1):
                own = plan['rows'][begin:begin+end-start]
                begin += end-start
                plans.append(dict(plan,rows=own,label=label if n==1 else f'{label} #{n}',titles=titles[start:end]))
    notices.update(str(d.message) for d in diagnostics if d.category==UserWarning)
    warning = ' | '.join(filter(None,[warning]+sorted(notices)))
    bare = [] if bom_name(path) else [p['label'] for p in plans if only_names_references(p,words)]
    plans = [p for p in plans if p['label'] not in bare]
    if bare and not plans:
        return {}, ' | '.join(filter(None,[warning,'only references: '+', '.join(bare)]))
    have_ref = any('reference' in p['keys'] for p in plans)
    result, excluded = {}, []
    for p in plans:
        if have_ref and 'reference' not in p['keys']:
            excluded.append(p['label'])
            continue
        keys = p['keys']
        coords = [keys.index(k) for k in ('x','y') if k in keys]
        positioned = len(coords)==2 and any(
            all(i<len(r) and words.clean(r[i]) for i in coords) for r in p['rows'])
        if ext=='pos' or ('reference' in keys and positioned):
            kind = 'placement file'
        elif have_ref or bom_name(path):
            kind = 'BOM'
        else:
            continue
        result.setdefault(kind,dict(tables=[],excluded=excluded,repeated=[],bare=bare))['tables'].append(p)
    if ext=='pos' and not result:
        raise Problem("no placement table")
    for plan in result.values():
        remove_repeats(plan,words)
    return result, warning


# crutch-post-beta.md: Tables that add nothing
def only_names_references(table, words):
    """Do more than half of the references stand in rows that say nothing else?"""
    alone = total = 0
    if 'reference' not in table['keys']:
        return False
    for row in table['rows']:
        cells,_ = resolve(table['names'],table['keys'],row,words)
        n = len(references(cells.pop('reference',''),quantity(cells.get('quantity',''))))
        total += n
        alone += 0 if cells else n
    return most(alone,total)


def extract_tables(plan, kind, out):
    out.info['tables'] = ' | '.join(t['label'] for t in plan['tables'])
    left_out = []
    for label in plan['repeated']:
        out.warnings.add('left out repeated table: '+label)
    for label in plan['bare']:
        out.warnings.add('left out table that only names references: '+label)
    for label in plan['excluded']:
        out.warnings.add('left out table without references: '+label)
    for table in plan['tables']:
        label = table['label']
        out.omitted.update(label+': '+s for s in table['omitted'])
        for n,original in enumerate(table['rows'],1):
            conflicts = []
            found = [number_with_shop(out.words.clean(c)) if kind=='BOM' else None for c in original]
            rest = ['' if f else c for f,c in zip(found,original)]
            cells,fields = resolve(table['names'],table['keys'],rest,out.words,conflicts)
            own = {k for _,k,v in fields if k in SHOP_FORMS and is_number(v)}
            fields += [(shop,shop,number) for shop,number in filter(None,found) if shop not in own]
            out.warnings.update(f'{label}, data row {n}: '+c for c in conflicts)
            ref, raw = cells.get('reference',''), cells.get('quantity','')
            qty = quantity(raw)
            ordered = table['names'][table['keys'].index('ordered')] if 'ordered' in table['keys'] else ''
            if ordered:
                fields = [f for f in fields if f[1]!='ordered']
            if raw and qty is None:
                out.warnings.add('invalid quantity '+raw)
            refs = references(ref,qty) if kind=='BOM' else ([ref] if ref else [])
            only_ordered = bool(ordered) and not refs and (quantity(cells.get('ordered','').removesuffix('.0')) or 0)>0
            if only_ordered:
                qty = 1
            # spec-post-beta.md: How many components does a row of a BOM stand for? (A quantity alone doesn't say what it is.)
            if not refs and (qty is None or kind!='BOM' or not any(v and k not in ('ignore','quantity') for _,k,v in fields)):
                out.skipped += 1
                if kind=='BOM' and len({k for _,k,v in fields if v and k!='ignore'})>=2:
                    # spec-post-beta.md: How does the program notice that it missed a component?
                    left_out.append(f'{label}, data row {n}: '+'; '.join(c.strip() for c in original if c.strip())[:300])
                continue
            row = {}
            if kind=='BOM':
                row['title'] = table['titles'][n-1]
            if only_ordered:
                row.update(quantity=NOT_KNOWN,notes=f"the quantity isn't known, only '{ordered}'")
            if qty is not None and refs and qty!=len(refs):
                row['notes'] = f'the quantity is {qty}, but there are {len(refs)} references'
            if kind=='placement file':
                if not cells.get('x') or not cells.get('y'):
                    out.skipped += 1
                    out.warnings.add('left out, no position: '+ref)
                    continue
                fields = [f for f in fields if f[1] not in ('quantity','maker_notes')]
            out.add(row, [(h,k if k else 'ignore',v) for h,k,v in fields])
            # crutch-post-beta.md: Words in links
            words = link_words(rest) if kind=='BOM' else ''
            if words:
                out.rows[-1]['description'] = ' '.join(filter(None,[out.rows[-1].get('description',''),words]))
    out.info['left_out_rows'] = ' | '.join(left_out[:10])
    if not out.rows and any(c.strip() for t in plan['tables'] for row in t['rows'] for c in row):
        out.warnings.add(NOTHING_FOUND)


# spec-post-beta.md: How does the program read BOMs and placement files?
def resolve(names, keys, row, words, conflicts=None):
    by_key = {}
    fields = []
    for name,key,raw in zip(names,keys,row):
        value = words.clean(raw)
        # A cell that only says SMD or THT counts for its row in every column that isn't known.
        if not key and words.mounting(value) and not words.heading(name):
            key = 'mounting'
        fields.append((name,key or 'ignore',value))
        if key and value and key not in ('ignore','other_order_number'):
            by_key.setdefault(key,{}).setdefault(folded(value),value)
    cells = {}
    for k,values in by_key.items():
        if len(values)==1:
            cells[k]=next(iter(values.values()))
        elif conflicts is not None:
            labels = [n for n,key in zip(names,keys) if key==k]
            conflicts.append('conflicting '+k+' in '+' / '.join(labels))
    return cells,fields


def analyse(headings,rows,words):
    width = max([len(headings)]+[len(r) for r in rows])
    names = headings+['']*(width-len(headings))
    heads = [words.heading(c) for c in names]
    keys = heads.copy()
    valid = [[words.clean(v) for v in r] for r in rows]
    valid = [r for r in valid if sum(bool(v) for v in r)>=2]
    cols = list(zip_longest(*valid,fillvalue=''))
    cols.extend([('',)*len(valid)]*(width-len(cols)))
    forms = [set() for _ in cols]
    issues = {}
    for i,col in enumerate(cols):
        filled = [v.strip() for v in col if v]
        if heads[i]=='reference':
            if not reference_column(filled,True):
                keys[i]=None
                issues[i]='too few reference cells'
        elif not heads[i]:
            if reference_column(filled):
                forms[i].add('reference')
            if most(sum(package(v,words) for v in filled),len(filled)):
                forms[i].add('footprint')
            for k,pattern in SHAPES.items():
                if most(sum(bool(pattern.fullmatch(''.join(v.split()))) for v in filled),len(filled)):
                    forms[i].add(k)

    def inferred():
        occupied = set(filter(None,keys))
        options = [f-occupied for f in forms]
        counts = Counter(k for choices in options for k in choices)
        return [next(iter(f)) if len(f)==1 and counts[next(iter(f))]==1 else None for f in options]

    provisional = [k or x for k,x in zip(keys,inferred())]
    refs = [references(resolve(names,provisional,r,words)[0].get('reference',''),searching=True) for r in valid]
    use = {i for i,group in enumerate(refs) if passive(group)}
    shaped = set()
    for i,col in enumerate(cols):
        values = [v for j,v in enumerate(col) if v and (not use or j in use)]
        if heads[i]=='reference':       # `1 R12` is a quantity and a reference here, although `1R12` is a value
            values = ['' if re.match(r'\s*\d+\s',v) and numbered_references(v,words.letters) else v for v in values]
        if most(sum(bool(VALUE.fullmatch(''.join(v.split()))) for v in values),len(values)):
            shaped.add(i)
        matches = [(quantity(v),len(group)) for v,group in zip(col,refs) if v and group]
        agrees = most(sum(q==n for q,n in matches),len(matches))
        if heads[i]=='quantity' and 'reference' in provisional and not agrees:
            keys[i]=None
            issues[i]='quantities do not match most references'
        if not heads[i]:
            filled = [v for v in col if v]
            if not ordered_quantity(names[i]) and (agrees or most(sum(map(multiple,filled)),len(filled))):
                forms[i].add('quantity')
    if shaped:
        for i,key in enumerate(keys):
            if i in shaped:
                if heads[i]:
                    keys[i]='value'
                    issues.pop(i,None)
                else:
                    forms[i].add('value')
            elif key=='value':
                keys[i]=None
                issues[i]='another column has the form of values'
    for i,k in enumerate(inferred()):
        if not heads[i]:
            keys[i]=k
    # An unclear heading only counts if the cells don't show what the column contains.
    def mostly_filled(i):
        """Every component has a value, so a column that is mostly empty contains notes."""
        if 'reference' not in keys:
            return True
        column = keys.index('reference')
        filled = [bool(i<len(r) and words.clean(r[i])) for r in rows if column<len(r) and references(words.clean(r[column]),searching=True)]
        return sum(filled)*2>=len(filled)
    for i,name in enumerate(names):
        meaning = words.unclear.get(norm(name))
        if meaning=='value' and not mostly_filled(i):
            keys[i]=None                # notes, whatever single cells look like
            continue
        if meaning and not heads[i] and keys[i] is None and meaning not in keys and any(cols[i]):
            keys[i]=meaning
    # crutch-post-beta.md: Limits for the columns of a table ('Part' above references)
    if 'reference' not in keys:
        for i,name in enumerate(names):
            filled = [v for v in cols[i] if v]
            found = sum(known_references(v,words.letters) for v in filled)
            if norm(name) in ('part','parts','name') and found>=3 and found*2>=len(filled):
                keys[i] = 'part name'
                issues.pop(i,None)
                break
    for i in range(len(keys)):
        if keys[i] is None and (names[i] or any(cols[i])):
            issues.setdefault(i,'ambiguous or already named' if forms[i] else 'unrecognised')
    names = [n or f'column {i+1}' for i,n in enumerate(names)]
    omitted = [names[i]+' ('+why+')' for i,why in sorted(issues.items())]
    return dict(names=names,keys=keys,rows=rows,omitted=omitted)


# crutch-post-beta.md: Columns in a PDF or a text file (Two narrow columns can run into each other)
def with_references(table,words):
    keys = table['keys']
    if keys.count('reference')!=1:
        return table
    column,rows = keys.index('reference'),[]
    for row in table['rows']:
        row = row+['']*(len(keys)-len(row))
        if not words.clean(row[column]):
            found = [(i,refs) for i,c in enumerate(row) if (refs:=numbered_references(c,words.letters))]
            if len(found)==1:
                i,refs = found[0]
                row = [refs if k==column else '' if k==i else c for k,c in enumerate(row)]
        rows.append(row)
    return dict(table,rows=rows)


def mostly_references(cell):
    """The words that look like references, if most of them do. `HEX NUT M3` contains none."""
    refs = references(cell)
    return refs if most(len(refs),len(reference_words(cell))) else []


def with_part_names(table,words):
    """Only the words that look like references count in such a column. A cell without any is a description."""
    names,keys = table['names'],table['keys'].copy()
    if 'part name' not in keys:
        return table
    column,rows = keys.index('part name'),[]
    keys[column] = 'reference'
    known = keys.index('description') if keys.count('description')==1 else len(keys)
    for row in table['rows']:
        row = row+['']*(len(keys)+1-len(row))
        text = words.clean(row[column])
        refs = mostly_references(text)
        row[column] = ', '.join(refs)
        if not refs:
            row[known] = ' '.join(filter(None,[text,words.clean(row[known])]))
        rows.append(row)
    return dict(table,names=names+['description in '+names[column]],keys=keys+['description' if known==len(keys) else None],rows=rows)


# crutch-post-beta.md: Quantities in the column with the values (Rows in which the column for the quantity is empty)
def with_own_quantities(table,words):
    names,keys = table['names'],table['keys'].copy()
    own = [i for i,n in enumerate(names) if words.heading(n)=='quantity']
    if len(own)>1:          # the one directly in front of the references
        own = [i for i in own if i+1<len(keys) and keys[i+1]=='reference']
    if len(own)!=1 or keys.count('reference')!=1 or 'quantity' in keys and keys[own[0]]!='quantity':
        return table
    amount,ref = own[0],keys.index('reference')
    value = keys.index('value') if keys.count('value')==1 else None
    rows,filled,found = [],False,False
    for row in table['rows']:
        row = row+['']*(len(keys)-len(row))
        if words.clean(row[amount]):
            filled = True
        elif m := re.fullmatch(r'\s*(\d+)\s+(\D.*|\d+[A-Z]\w*,.*)',row[ref],re.S):
            if int(m[1]) and len(refs := references(m[2],int(m[1])))==int(m[1]) and all(w==w.upper() or re.search(r'\d',w) for w in refs):
                row[amount],row[ref],found = m[1],m[2],True
        elif value is not None and (m := re.fullmatch(r'\s*(\d+)\s+(\S.*)',row[value],re.S)):
            if len(references(words.clean(row[ref])))==int(m[1]) and not only_unit(m[2]):
                row[amount],row[value],found = m[1],m[2],True
        rows.append(row)
    if not found or keys[amount]!='quantity' and filled:
        return table
    keys[amount] = 'quantity'
    return dict(table,keys=keys,rows=rows,omitted=[o for o in table['omitted'] if not o.startswith(names[amount]+' (')])


# spec-post-beta.md: How many components does a row of a BOM stand for? (What somebody has ordered)
def ordered_quantity(name):
    return bool(re.fullmatch('order(?:ed)?(?:qty|quantity)|(?:qty|quantity)order(?:ed)?',norm(name)))


def with_ordered(table):
    keys = table['keys']
    if 'quantity' in keys:
        return table
    found = [i for i,n in enumerate(table['names']) if keys[i] is None and ordered_quantity(n)]
    return dict(table,keys=[k if i not in found[:1] else 'ordered' for i,k in enumerate(keys)]) if found else table


# crutch-post-beta.md: Quantities in the column with the values
def with_quantities(table,words):
    names,keys = table['names'],table['keys']
    if keys.count('value')!=1 or 'reference' not in keys:
        return table
    column = keys.index('value')
    rows = [r+['']*(len(keys)-len(r)) for r in table['rows']]
    groups = [len(references(resolve(names,keys,r,words)[0].get('reference',''))) for r in rows]
    pairs = split_quantities(groups,[words.clean(r[column]) for r in rows])
    if not any(q for q,_ in pairs):
        return table
    rows = [r[:column]+[v]+r[column+1:]+[q] for r,(q,v) in zip(rows,pairs)]
    if keys.count('quantity')==1:
        own = keys.index('quantity')
        return dict(table,rows=[[r[-1] if i==own and not words.clean(c) else c for i,c in enumerate(r[:-1])] for r in rows])
    return dict(table,names=names+['quantity in '+names[column]],keys=keys+['quantity'],rows=rows)


def signature(table,words):
    result = Counter()
    for row in table['rows']:
        cells,_ = resolve(table['names'],table['keys'],row,words)
        qty = quantity(cells.get('quantity',''))
        refs = references(cells.get('reference',''),qty)
        val = valkey(cells.get('value',''))
        for ref in refs:
            result[ref.casefold(),val]+=1
        if not refs and qty:
            result['',val]+=qty
    return result


def remove_repeats(plan,words):
    # GAP: Compare tables of the same document kind. A placement sheet must
    # not remove a BOM that supplies the same references and values.
    tables = plan['tables']
    if len(tables)<2:
        return
    stamps = [signature(t,words) for t in tables]
    keep = []
    for i,current in enumerate(stamps):
        if current and any(current<other or (current==other and j<i)
                           for j,other in enumerate(stamps)):
            plan['repeated'].append(tables[i]['label'])
        else:
            keep.append(tables[i])
    plan['tables']=keep
