"""Read embedded board data without a browser or JavaScript interpreter."""
import json
import re

from patterns import decode_text
from common import archive_tail
from common import Problem

# spec-beta.md: How does the program read boards, schematics and iBOMs?
def decompress(source):
    """Decode LZ-String Base64. Codes are little-endian inside a big-endian bit stream."""
    alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
    stream = iter(alphabet.index(c) for c in source if not c.isspace() and c!='=')
    pending = available = 0
    def bits(n):
        nonlocal pending, available
        value = 0
        for i in range(n):
            if not available:
                pending, available = next(stream), 6
            available -= 1
            value |= ((pending >> available) & 1) << i
        return value
    table = [None]*3
    result = []
    prev = ''
    width, total, dictionary = 2, 0, 0
    while True:
        code = bits(width)
        if code == 2:
            return ''.join(result).encode('utf-16-le','surrogatepass').decode('utf-16-le')
        if code in (0,1):
            word = chr(bits(8 if code==0 else 16))
            table.append(word)
        elif code < len(table):
            word = table[code]
        elif code == len(table) and prev:
            word = prev + prev[0]
        else:
            raise Problem('invalid compressed iBOM')
        if prev:
            dictionary += len(prev)+1
            table.append(prev+word[0])
        width = len(table).bit_length()
        total += len(word)
        if total>32_000_000 or dictionary>48_000_000 or len(table)>2_000_000:
            raise Problem("iBOM expansion limit")
        result.append(word)
        prev = word


def literal(text,key):
    m = re.search(r'\b'+key+r'\s*=\s*',text)
    if not m:
        return {}
    tail = text[m.end():]
    match = re.match(r'''JSON\.parse\(\s*LZString\.decompressFromBase64\(\s*["']([A-Za-z0-9+/=\s]+)["']''',tail)
    if match:
        return json.loads(decompress(match[1]))
    if tail.startswith('JSON.parse('):
        tail = tail[len('JSON.parse('):].lstrip()
    obj = json.JSONDecoder().raw_decode(tail)[0]
    return json.loads(obj) if isinstance(obj,str) else obj


def read(data,out):
    text,warning = decode_text(data)
    if warning:
        out.warnings.add(warning)
    pcb = literal(text,'pcbdata')
    if not isinstance(pcb,dict) or not ('footprints' in pcb or 'modules' in pcb):
        raise Problem("unsupported or missing iBOM board data")
    config = literal(text,'config')
    bom = pcb.get('bom',{})
    skipped = set(bom.get('skipped',[]))
    fields = bom.get('fields',{})
    names = config.get('fields',[])
    parts = pcb.get('footprints',pcb.get('modules'))
    grouped = {}
    for key in ('both','F','B'):
        for group in bom.get(key,[]):
            if len(group)<4 or not isinstance(group[0],int):
                continue
            for ref,number in group[3]:
                number = int(number)
                if not 0<=number<len(parts) or parts[number].get('ref',ref)!=ref:
                    out.warnings.add('unmatched grouped iBOM entry '+str(ref))
                    continue
                grouped.setdefault(number,set()).add((ref,group[1],group[2]))
    for i,f in enumerate(parts):
        raw = fields.get(str(i),[]) if isinstance(fields,dict) else fields[i] if i<len(fields) else []
        values = raw.items() if isinstance(raw,dict) else zip(names,raw)
        row = dict(references=f.get('ref',''),value=f.get('val',''),footprint=f.get('footprint',''),
                   side={'F':'top','B':'bottom'}.get(f.get('layer'),''))
        if i in grouped:
            for field,choices in zip(('references','value','footprint'),zip(*grouped[i])):
                distinct = set(filter(None,choices))
                if row[field]:
                    distinct.add(row[field])
                if len(distinct)>1:
                    out.warnings.add('conflicting '+field+' at iBOM index '+str(i))
                    row[field]=''
                elif distinct:
                    row[field]=distinct.pop()
        if 'pads' in f:
            types = [p['type'] for p in f['pads']]
            if set(types)-{'smd','th'}:
                raise Problem('unknown iBOM pad type')
            row.update(flat_pads=types.count('smd'),drilled_pads=types.count('th'))
            if any('net' in p for p in f['pads']):
                row['connected'] = 'yes' if any(p.get('net') for p in f['pads']) else 'no'
        bbox = f.get('bbox', {})
        if bbox.get('pos'):
            row.update(x=bbox['pos'][0],y=bbox['pos'][1],rotation=bbox.get('angle',''),unit='mm')
        elif f.get('center'):
            row.update(x=f['center'][0],y=f['center'][1],unit='mm')
        if 'angle' in f:
            row['rotation'] = f['angle']
        marks = ['not in BOM'] if i in skipped or str(i) in skipped else []
        out.add(row, out.custom((k,str(v)) for k,v in values if v is not None),marks)
