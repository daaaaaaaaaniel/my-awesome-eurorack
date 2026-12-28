"""Eagle XML, EasyEDA Standard and DIY Layout Creator."""
import json
import re

from common import Problem, pads, xml

# spec-post-beta.md: How does the program read boards, schematics and iBOMs?
def eagle(data,kind,out):
    if data.lstrip().startswith(b'PCBNEW-BOARD'):
        raise Problem('legacy PCBNEW-BOARD KiCad format is unsupported')
    if data[:2]==b'\x10\x80':
        raise Problem('binary Eagle format is unsupported')
    root = xml(data).find('./drawing/'+kind)
    if root is None:
        raise Problem('missing Eagle '+kind)
    packages, devices = {},{}
    for library in root.findall('libraries/library'):
        lib = library.get('name')
        for pkg in library.findall('packages/package'):
            packages[lib,pkg.get('name')] = pads(
                [p.get('name','') for p in pkg.findall('smd')],
                [p.get('name','') for p in pkg.findall('pad')])
        supplies = {s.get('name') for s in library.findall('symbols/symbol')
                    if s.find('pin[@direction="sup"]') is not None}
        for group in library.findall('devicesets/deviceset'):
            gates = {g.get('symbol') for g in group.findall('gates/gate')}
            for dev in group.findall('devices/device'):
                devices[lib,group.get('name'),dev.get('name','')] = (
                    dev.get('package',''),bool(gates) and gates <= supplies,dev)
    if root.find('modules/module') is not None:
        raise Problem('Eagle hierarchical module instances are unsupported')
    connected = {c.get('element') for c in root.findall('signals/signal/contactref')}
    path = 'elements/element' if kind=='board' else 'parts/part'
    if root.find(path.split('/')[0]) is None:
        raise Problem('incomplete Eagle '+kind)
    for item in root.findall(path):
        lib = item.get('library')
        pkg = item.get('package','')
        attrs = {}
        row = dict(references=item.get('name',''),value=item.get('value',''))
        if kind=='schematic':
            key = lib,item.get('deviceset'),item.get('device','')
            if key not in devices:
                out.warnings.add('device definition missing for '+row['references'])
            else:
                pkg,supply,dev = devices[key]
                if supply and not pkg:
                    continue
                for tech in dev.findall('technologies/technology'):
                    if tech.get('name','')==item.get('technology',''):
                        attrs.update({a.get('name'):a.get('value','') for a in tech.findall('attribute')})
        else:
            rot = item.get('rot','R0')
            row.update(side='bottom' if 'M' in rot else 'top',
                       connected='yes' if row['references'] in connected else 'no')
        row['footprint'] = pkg
        if (lib,pkg) in packages:
            row.update(packages[lib,pkg])
        elif pkg:
            out.warnings.add('package definition missing for '+row['references'])
        elif kind=='schematic' and key in devices:
            row.update(pads([],[]))
        attrs.update({a.get('name'):a.get('value') for a in item.findall('attribute')
                      if a.get('value') is not None})
        marks = ['not fitted'] if item.get('populate')=='no' else []
        out.add(row,out.custom(attrs.items()),marks)


# spec-post-beta.md: How does the program read boards, schematics and iBOMs? (Files of DIY Layout Creator)
DRAWN_ON = {'VeroBoard':'stripboard','PerfBoard':'perfboard','Breadboard':'breadboard'}


def diylc(data,out):
    components = xml(data).find('components')
    if components is None:
        raise Problem('no components of DIY Layout Creator')
    boards = set()
    for item in components:
        *_,group,name = ['',*item.tag.split('.')]
        if group not in ('passive','semiconductors','electromechanical'):
            # wires, cuts, labels and the board itself
            if group=='boards':
                boards.add(DRAWN_ON.get(name,''))
            elif group not in ('connectivity','misc','shapes'):
                out.warnings.add('left out, unknown class '+item.tag)
            continue
        value = next((v for tag in ('value','resistance','capacitance') if (v:=item.find(tag)) is not None),None)
        amount = '' if value is None else value.text or value.get('value','').removesuffix('.0')+value.get('unit','')
        out.add(dict(references=(item.findtext('name') or '').strip(),value=' '.join(amount.split()),
                     footprint=re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])',' ',name),
                     mounting='SMD' if re.search('SMD|SOIC',name) else 'THT'))
    out.info['drawn_on'] = next((b for b in DRAWN_ON.values() if b in boards),'')


def json_kind(obj):
    if not isinstance(obj,dict):
        return ''
    if 'schematics' in obj and isinstance(obj['schematics'],list):
        return 'schematic'
    dt = str(obj.get('head',{}).get('docType',obj.get('docType','')))
    if 'shape' in obj:
        return {'3':'board','1':'schematic'}.get(dt,'')
    if 'dataStr' in obj:
        return json_kind(unpack(obj))
    return ''


def unpack(sh):
    obj = sh.get('dataStr',sh)
    return json.loads(obj) if isinstance(obj,str) else obj


def easyeda(data, kind, out):
    doc = json.loads(data.decode('utf-8-sig'))
    units = {}
    for sheet in doc.get('schematics',[doc]):
        sh = unpack(sheet)
        for entry in sh['shape']:
            if not isinstance(entry,str):
                raise Problem('unsupported EasyEDA shape')
            if not entry.startswith('LIB~'):
                continue
            name,*items = entry.split('#@$')
            header = name.split('~')
            props = header[3].split(chr(96))
            attrs = {k.removeprefix('BOM_'):v for k,v in zip(props[::2],props[1::2])}
            pkg = attrs.pop('package','')
            row = dict(footprint=pkg)
            drill, flat = [], []
            connected = False
            for item in items:
                fields = item.split('~')
                if fields[0] in ('TEXT','T') and fields[1] in ('P','N'):
                    k = 'references' if fields[1]=='P' else 'value'
                    row[k] = fields[10 if fields[0]=='TEXT' else 12]
                elif fields[0]=='PAD':
                    if float(fields[9] or '0')>0:
                        if len(fields)<=15 or fields[15]!='N':
                            drill.append(fields[8])
                    else:
                        flat.append(fields[8])
                    connected |= bool(fields[7])
            if kind=='board':
                row.update(pads(flat,drill))
                row.update(side={'1':'top','2':'bottom'}.get(header[7],''),connected='yes' if connected else 'no')
            elif 'frame_lib' in header[6] or attrs.get('spicePre')=='.':
                row.update(pads([],[]))
            unit = re.fullmatch(r'(.+\d)\.(\d+)',row.get('references',''))
            if kind=='schematic' and unit and attrs.get('subpart_no') and header[7]:
                # GAP: Merge EasyEDA dotted units only when subpart metadata
                # and the library identifier also agree.
                key = (unit[1],header[7])
                units.setdefault(key,[]).append((unit[2],row,attrs))
            else:
                out.add(row,out.custom(attrs.items()))
    for (ref,lib),group in units.items():
        if len(group)==1 or len({u for u,_,_ in group})!=len(group):
            for _,row,attrs in group:
                out.add(row,out.custom(attrs.items()))
            continue
        row = dict(references=ref)
        for k in ('footprint','value'):
            choices = {r[k] for _,r,_ in group if r.get(k)}
            if len(choices)>1:
                out.warnings.add('conflicting '+k+' for '+ref)
            elif choices:
                row[k] = choices.pop()
        out.add(row,out.custom((k,v) for _,_,a in group for k,v in a.items()))
