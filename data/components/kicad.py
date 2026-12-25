"""KiCad boards and modern and legacy schematics. No external library lookup."""
from collections import defaultdict
import posixpath
import re
from patterns import decode_text
from common import archive_tail
from common import Problem, norm, pads

# spec-beta.md: How does the program read boards, schematics and iBOMs?
# A bracket without brackets or strings inside, such as (xy 1 2), is one token. Most of a board consists of these. The last
# choice is a string without an end. The corners of an area, (pts (xy 1 2) (xy 3 4) ...), are left out: nothing uses them.
CORNERS = re.compile(r'\(pts\s*+(?:\(xy [^()"]*+\)\s*+)++\)')
TOKEN = re.compile(r'\([^()"]*\)|[()]|"(?:[^"\\]|\\.)*"|[^()\s"]+|"')
QUOTED = r'"((?:[^"\\]|\\.)*)"'


def unescape(s):
    return re.sub(r'\\(["\\nrt])', lambda m: {'n':'\n','r':'\r','t':'\t'}.get(m[1],m[1]),s)


def tree(text, expected):
    root, stack = [], []
    node = root
    count = 0
    for t in map(re.Match.group, TOKEN.finditer(CORNERS.sub('(pts)',text))):
        count += 1
        if count>5_000_000 or len(stack)>192:
            raise Problem("KiCad structure limit")
        first = t[0]
        if first=='(':
            if len(t)==1:
                stack.append(node)
                node = []
                continue
            leaf = t[1:-1].split()
            count += len(leaf)+1
            if not leaf:
                raise Problem('invalid KiCad expression')
            node.append(leaf)
        elif first==')':
            parent = stack.pop()
            if not node or not isinstance(node[0],str):
                raise Problem('invalid KiCad expression')
            parent.append(node)
            node = parent
        elif first=='"':
            if len(t)==1:
                raise Problem('unclosed KiCad string')
            node.append(unescape(t[1:-1]) if '\\' in t else t[1:-1])
        else:
            node.append(t)
    if stack or len(root)!=1 or root[0][0]!=expected:
        raise Problem("incomplete or invalid "+expected)
    return root[0]


def children(node, *keys):
    return (n for n in node if isinstance(n,list) and (not keys or n[0] in keys))


def get(node,key):
    return next(children(node,key),[])


def val(node,key,default=''):
    n = get(node,key)
    return n[1] if len(n)>1 and isinstance(n[1],str) else default


def props(n):
    return {p[1]:p[2] for p in children(n,'property') if len(p)>2 and isinstance(p[2],str)}


def board(data,out):
    root = tree(data.decode('utf-8-sig'), 'kicad_pcb')
    sides = {'F.Cu':'top','B.Cu':'bottom'}
    layers = [n for n in children(get(root,'layers')) if n[2] in ('signal','power','mixed','jumper')]
    if layers:
        for entry,side in [(layers[0],'top'),(layers[-1],'bottom')]:
            sides[entry[1]] = side
            if len(entry)>3 and entry[3]!='hide':
                sides[entry[3]] = side
    origin = get(get(root,'setup'),'aux_axis_origin')
    if origin:
        out.info.update(origin_x=origin[1],origin_y=origin[2],origin_unit='mm')
    for f in children(root,'footprint','module'):
        p = props(f)
        for t in children(f,'fp_text'):
            if t[1] in ('reference','value'):
                p.setdefault(t[1].title(),t[2])
        row = dict(footprint=f[1], references=p.pop('Reference',''), value=p.pop('Value',''),
                   side=sides.get(val(f,'layer'),''))
        if val(f,'descr'):
            row['description'] = val(f,'descr')
        at = get(f,'at')
        if at:
            row.update(x=at[1],y=at[2],rotation=at[3] if len(at)>3 else '0',unit='mm')
        attrs = set(get(f,'attr'))
        if 'smd' in attrs or 'through_hole' in attrs:
            row['mounting'] = 'SMD' if 'smd' in attrs else 'THT'
        flags = {'dnp':'not fitted','exclude_from_bom':'not in BOM',
                 'exclude_from_pos_files':'not in placement file','board_only':'board only'}
        marks = [v for k,v in flags.items() if k in attrs or val(f,k)=='yes']
        flat,drilled = [],[]
        connected = False
        for pad in children(f,'pad'):
            layers_used = get(pad,'layers')[1:]
            if pad[2]=='np_thru_hole':
                continue
            if layers_used and not any(s in sides or s.endswith('.Cu') or s=='*.Cu' for s in layers_used):
                continue
            if pad[2] in ('smd','connect'):
                flat.append(pad[1])
            elif pad[2]=='thru_hole':
                drilled.append(pad[1])
            else:
                raise Problem('unsupported KiCad pad')
            # `(net 0 "")` is a pad without a connection. Newer files have only the name, or no net at all.
            net = get(pad,'net')[1:]
            connected |= bool(net) and net[-1] not in ('','0')
        row['connected'] = 'yes' if connected else 'no'
        row.update(pads(flat,drilled))
        out.add(row, out.custom(p.items()), marks)


def linked(path, file):
    prefix, sep, inner = archive_tail(path)
    relative = posixpath.normpath(posixpath.join(posixpath.dirname(inner),file.replace('\\','/')))
    if not file or relative.startswith(('../','/')) or archive_tail(relative)[1]:
        raise Problem("invalid sheet link")
    return prefix+sep+relative


def sheet_names(data, path):
    # spec-beta.md: How does the program notice that a document is missing or unreadable?
    if data.startswith(b'EESchema'):
        text,_ = decode_text(data)
        return [linked(path,unescape(m[1])) for m in re.finditer(r'^F1\s+'+QUOTED, text,re.M)]
    if b'(kicad_sch' in data[:200]:
        text = data.decode('utf-8-sig')
        return [linked(path,unescape(m[1])) for m in re.finditer(
            r'\(property\s+"sheet[ _]?file"\s+'+QUOTED, text,re.I)]
    return []


def modern(data):
    root = tree(data.decode('utf-8-sig'), 'kicad_sch')
    power = {s[1] for s in children(get(root,'lib_symbols'),'symbol') if get(s,'power')}
    sheets, symbols = [], []
    for n in children(root,'sheet'):
        path = next(v for k,v in props(n).items() if norm(k)=='sheetfile')
        sheets.append((val(n,'uuid'),path))
    old = {n[1]: {k:val(n,k) for k in ('reference','unit','value','footprint') if get(n,k)}
           for n in children(get(root,'symbol_instances'),'path')}
    for s in children(root,'symbol'):
        lib = val(s,'lib_id')
        if lib in power or lib.startswith('power:'):
            continue
        propset = props(s)
        ref = propset.pop('Reference','')
        row = dict(references=ref, value=propset.pop('Value',''),footprint=propset.pop('Footprint',''))
        variants = {}
        for project in children(get(s,'instances'),'project'):
            for n in children(project,'path'):
                variants[n[1]] = dict(reference=val(n,'reference'),unit=val(n,'unit'))
        marks = []
        if val(s,'dnp')=='yes':
            marks.append('not fitted')
        if val(s,'in_bom')=='no':
            marks.append('not in BOM')
        symbols.append((val(s,'uuid'),lib,val(s,'unit'),row,propset,marks,variants))
    return val(root,'uuid'),sheets,symbols,old


def legacy(data):
    text,warning = decode_text(data)
    if '$EndSCHEMATC' not in text or text.count('$Comp')!=text.count('$EndComp'):
        raise Problem('incomplete legacy schematic')
    sheets,symbols = [],[]
    for block in text.split('$Sheet')[1:]:
        block = block.split('$EndSheet')[0]
        sheets.append((re.search(r'^U\s+(\S+)',block,re.M)[1],
                       unescape(re.search(r'^F1\s+'+QUOTED,block,re.M)[1])))
    for block in text.split('$Comp')[1:]:
        block = block.split('$EndComp')[0]
        lib = re.search(r'^L\s+(\S+)',block,re.M)[1]
        if lib.startswith('power:'):
            continue
        u = re.search(r'^U\s+(\S+)\s+\S+\s+(\S+)',block,re.M)
        fields,extras,variants = {},{},{}
        for line in block.splitlines():
            m = re.match(r'^F\s+(\d+)\s+'+QUOTED,line)
            if m:
                idx = int(m[1])
                v = unescape(m[2])
                if idx<4:
                    fields[idx] = v
                else:
                    label = re.findall(QUOTED,line)
                    extras[label[-1] if len(label)>1 else 'F'+str(idx)] = v
            if line.startswith('AR '):
                a = dict(re.findall(r'(\w+)="([^"]*)"',line))
                variants[a['Path'].rsplit('/',1)[0]] = dict(reference=a['Ref'],unit=a.get('Part',''))
        row = dict(references=fields.get(0,''),value=fields.get(1,''),footprint=fields.get(2,''))
        if fields.get(3) not in (None,'','~'):
            extras['Datasheet'] = fields[3]
        symbols.append((u[2],lib,u[1],row,extras,[],variants))
    return ('',sheets,symbols,{}),warning


def schematic(main, load, out):
    # Each sheet is parsed once. Instance IDs, not filenames or reference suffixes,
    # resolve both modern project paths and older root symbol_instances records.
    cache, parts = {}, defaultdict(list)
    instances = 0
    def visit(path, ids, parents):
        nonlocal instances
        instances += 1
        if path in parents or len(parents)>64 or instances>10000:
            raise Problem('cyclic or oversized sheet hierarchy')
        if path not in cache:
            data = load(path)
            if data.startswith(b'EESchema'):
                cache[path], warn = legacy(data)
                if warn:
                    out.warnings.add(warn)
            else:
                cache[path] = modern(data)
        root, sheets, symbols, old = cache[path]
        short = ''.join('/'+id for id in ids)
        long = '/'+cache[main][0]+short
        for uid,lib,unit,fields,extra,marks,versions in symbols:
            row = fields.copy()
            inst = versions.get(long) or versions.get(short) or cache[main][3].get(short+'/'+uid,{})
            for k in ('reference','value','footprint'):
                if k in inst:
                    row['references' if k=='reference' else k] = inst[k]
            ref = row['references']
            if ref.startswith('#PWR') or ref.startswith('#FLG'):
                continue
            key = (ids,ref,lib)
            parts[key].append((inst.get('unit') or unit,row,extra,marks))
        for uid,child in sheets:
            visit(linked(path,child), ids+(uid,), parents+(path,))
    visit(main,(),())
    for (_,ref,lib), items in parts.items():
        units = {i[0] for i in items}
        if len(items)==1 or not ref or '?' in ref or '' in units or len(units)!=len(items):
            for _,row,extra,marks in items:
                out.add(row,out.custom(extra.items()),marks)
            continue
        fields = [(k,v) for _,_,e,_ in items for k,v in e.items()]
        row = dict(references=ref)
        for k in ('value','footprint'):
            values = {p[k] for _,p,_,_ in items if p[k]}
            if len(values)>1:
                out.warnings.add('conflicting '+k+' for '+ref)
            elif values:
                row[k] = values.pop()
        out.add(row,out.custom(fields),{m for _,_,_,marks in items for m in marks})
