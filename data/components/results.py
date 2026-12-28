"""Step 4. Three independent decisions made only from the Step 3 tables."""
import sys
sys.dont_write_bytecode = True

from collections import Counter, defaultdict
from itertools import groupby
import json
import re

from answers import (COMPARED, DOES_NOT_FIT, LOOK, NUMBERS as COMPONENTS, ON_WEB_PAGE, by_hand, component_numbers, fits,
                     module_grade, tally, with_entry)
from common import (LEFT_OUT, NOT_KNOWN, NOTHING_FOUND, Problem, code_stamp, digest, message, options,
                    parallel, read_state, read_table, state_dir, tsv, write_state)
from parts_table import (DETAIL, DRAWN_TWICE, MD, OLDER, PARTS, Matches, finish_report, individuals, refkey,
                         snapshots, stage_info)
from patterns import footprint_name, placeholder, valkey
from solder import (IGNORE, answer_with_optional, bom_is_enough, builder_needs, choose, completed, conclusions, factory_marks,
                    gerbers_show_tht, marks_of, rest_is_tht, settled_by_gerbers)

REPORTING = 'missing unreadable new left_out previous out_of_date'.split()
ANSWERS = ('module answer by program_answer reason reason_by_hand compared look'.split()+COMPONENTS
           +'grade grade_reason commit source documents nothing_found'.split()+REPORTING)
INDEX = 'module generated_by_program documents reason'.split()+REPORTING
SHOPS = ['lcsc','mouser','digikey','tayda','other_order_number']
NUMBERS = ['part_number']+SHOPS
GRADES = ('module board grade reason smd unclear not_in_placement graded identified '+ ' '.join(NUMBERS)
          +' placement_files improve').split()+REPORTING
BOM = ('module document kind count references value footprint component_kind soldered '
       'missing_on_boards missing_in_schematics').split()+[k for k in DETAIL if k not in
       ('value','footprint')]+REPORTING


def join(items):
    return ' | '.join(dict.fromkeys(items))


def evidence(docs,selected,excluded):
    def paths(group,test):
        return join(d['document'] for d in group if test(d))
    return dict(missing=paths(docs,lambda d:d['status']=='missing'),
                unreadable=paths(docs,lambda d:d['status']=='unreadable'),
                new=paths(selected,lambda d:d['new']=='yes'),
                left_out=join([excluded]*bool(excluded)+[d['document']+' (over 20 MB)' for d in docs if d['status']==LEFT_OUT]),
                previous=paths(selected,lambda d:d['previous']=='yes'),
                out_of_date=paths(selected,lambda d:d['out_of_date']=='yes'))


def key(doc):
    return doc['document'],doc['kind']


def parts_of(group,parts):
    return [row for d in group for row in parts[key(d)]]


# spec-beta.md: Generated BOM
def listed(rows):
    """The rows of one document that a generated BOM lists. `last`: the builder may not need them."""
    factory=factory_marks(rows)
    result=[]
    for row in rows:
        needed=builder_needs(row['component_kind'],row['soldered'],marks_of(row),factory)
        if row['component_kind']!='not a component' and (needed or 'not in BOM' not in row['marks']):
            result.append(dict(row,last=not needed and 'not fitted' in row['marks']))
    return result


def differences(rows,other):
    return [(ref,row) for ref,row in individuals(rows) if 'board only' not in row['marks']
            and not other.matches(ref,row)]


def warning(items):
    return join((ref or '(no reference)')+' '+row['value']+' ['+row['document']+']'
                for ref,row in items)


# crutch-beta.md: BOMs that name only a few components
def usable(named,unnamed,drawn):
    """`named`: references in the maker's BOMs. `unnamed`: components without one. `drawn`: references on the boards."""
    return 2*(unnamed+sum(ref in named for ref in drawn))>=len(drawn)


def maker_supplied(docs,parts):
    def rows(*kinds):
        return [r for d in docs if d['kind'] in kinds and d['status']=='readable'
                for r in parts[key(d)] if r['component_kind'] not in (*IGNORE,'chip socket')]
    if not any_bom(docs,parts):
        return False
    bom=rows('BOM','iBOM')
    drawn=rows('board' if any(d['kind']=='board' for d in docs) else 'schematic')
    return usable({refkey(ref) for ref,_ in individuals(bom) if ref},
                  sum(int(r['count']) for r in bom if r['references']=='[]' and r['quantity']!=NOT_KNOWN),
                  [refkey(ref) for ref,_ in individuals(drawn)])


def any_bom(docs,parts):
    return any(d['kind'] in ('BOM','iBOM') and d['status']=='readable' and any(
        int(p['count'])>0 or json.loads(p['references']) for p in parts[key(d)]) for d in docs)


def generate(module,docs,parts,excluded,smaller=()):
    """`smaller`: the components of boards that are left out because most of them are on a larger one"""
    sources=[d for d in docs if d['kind'] in ('board','schematic') and d['status']=='readable']
    boards=[d for d in sources if d['kind']=='board']
    schematics=[d for d in sources if d['kind']=='schematic']
    index=dict(module=module,**evidence(docs,sources,excluded))
    made={}
    def stop(reason):
        index['reason']=reason
        return dict(index=index,files=made)
    if maker_supplied(docs,parts):
        return stop('maker supplied a usable BOM or iBOM')
    for kind in ('board','schematic'):
        if (kind=='board' or not boards) and any(d['kind']==kind and d['status']=='missing' for d in docs):
            return stop('missing '+kind)
    eligible={key(d):listed(parts[key(d)]) for d in sources}
    def comparable(group):
        return [r for r in parts_of(group,eligible) if 'board only' not in r['marks']]
    left,right=comparable(boards),comparable(schematics)
    only_sch=differences(right,Matches(left))
    only_board=differences(left,Matches(right))
    missing_on_boards = warning(only_sch) if boards and schematics else ''
    if boards:
        listed_too = Matches(left+right)
        extra = differences(listed(smaller),listed_too)
        missing_on_boards = join(filter(None,[missing_on_boards,warning(extra)]))
    missing_in_schematics = warning(only_board) if boards and schematics else ''
    selected = []
    for d in sources:
        if d['kind']=='schematic' and not any(r['document']==d['document'] for _,r in only_sch):
            continue
        rows=eligible[key(d)]
        if not rows:
            continue
        selected.append(d)
        path=d['document']
        slug=re.sub('[^A-Za-z0-9_-]+','-',path.split('/')[-1]).strip('-')[:48]
        filename='generated-'+d['kind']+'-'+slug+'-'+digest(key(d))[:12]+'.tsv'
        info=evidence(docs,sources,excluded)
        info['new']='yes' if d['new']=='yes' else 'no'
        made[filename]=[]
        for row in sorted(rows,key=lambda r:r['last']):
            item=dict(row,**info,missing_on_boards=missing_on_boards,
                      missing_in_schematics=missing_in_schematics)
            item['references']=', '.join(json.loads(row['references']))
            made[filename].append({k:re.sub(r'[\t\r\n]',' ',str(item.get(k,''))) for k in BOM})
    if not made:
        return stop('unreadable drawings' if any(d['kind'] in ('board','schematic') and
                    d['status']=='unreadable' for d in docs) else 'not available · no eligible drawing parts')
    index.update(generated_by_program=join('generated-boms/'+module+'/'+name for name in made),
                 documents=join(d['document'] for d in selected))
    return dict(index=index,files=made)


# spec-beta.md: Assembly grade
def eligible(row):
    return (row['component_kind'] not in IGNORE and
            not set(row['marks'].split(' | ')) & {'not fitted','not in BOM','not in placement file'})


def eligible_smd(row):
    return row['soldered'] in ('SMD','SMD or THT') and eligible(row)


def is_unclear(row):
    return row['soldered']=='unknown' and row['component_kind']!='panel hardware' and eligible(row)


def supplier_sources(board,docs):
    return [d for d in docs if d['status']=='readable' and (d['kind'] in ('BOM','schematic','iBOM')
            or (d['kind']=='placement file' and (board is None or d['placement_board']==board['document'])))]


# crutch-beta.md: General names of parts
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


class Numbers(Matches):
    """The rows of other documents whose numbers count for a component"""
    def of(self,ref,row):
        same=self.matches(ref,row)
        return same+[r for r in self.index.get(refkey(ref),()) if not any(r is s for s in same) and
                     same_part((ref,row['value'],row['footprint']),(ref,r['value'],r['footprint']))]


def count_numbers(result,target,sources,parts):
    numbers,count=Numbers(parts_of(sources,parts)),Counter()
    for ref,r in target:
        candidates=[r]+numbers.of(ref,r)
        fields={k for k in NUMBERS if any(other[k].strip() for other in candidates)}
        count.update(fields)
        if fields:
            count['identified']+=1
    for k in NUMBERS+['identified']:
        result[k]=count[k]


def set_grade(result,fixes=()):
    if not result['graded']:
        result['grade']='no-smd'
    elif fixes:
        result.update(grade='needs-cleanup',improve=join(fixes)+' or supply a matching placement file')
    elif result['identified']<result['graded']:
        result.update(grade='cpl-ready',improve='add a part or order number for '+
                      str(result['graded']-result['identified'])+(' parts' if result['unclear'] and not result.get('board') else ' SMD parts'))
    else:
        result['grade']='parts-identified'
    return result


def grade_placement(module,docs,parts,placed,excluded,helping=()):
    """The program can't read any board of the module. `placed`: the rows of its placement files, completed by the other documents"""
    sources=supplier_sources(None,[*docs,*helping])
    found=[(ref,r) for ref,r in individuals(placed) if eligible(r)]
    smd=[p for p in found if eligible_smd(p[1])]
    if not any(r['soldered']=='SMD' for _,r in smd):
        smd=[]
    unclear=[p for p in found if is_unclear(p[1])]
    result=dict(module=module,smd=len(smd),unclear=len(unclear),not_in_placement=0,graded=len(smd+unclear),
                placement_files=join(d['document'] for d in sources if d['kind']=='placement file'),
                **evidence(docs,sources,excluded))
    count_numbers(result,smd+unclear,sources,parts)
    return grade_from_placement(result)


def grade_from_placement(result):
    if result['unclear'] and not result['smd']:
        result.update(reason='nothing says whether the components are SMD',improve='say which components are SMD')
        return result
    return set_grade(result)


def grade(module,board,docs,parts,excluded,helping=()):
    if board is None:
        return dict(module=module,reason='not available',**evidence(docs,[],excluded))
    sources=supplier_sources(board,[*docs,*helping])
    info=evidence(docs,[board]+sources,excluded)
    info['new']=board['new']
    result=dict(module=module,board=board['document'],**info)
    if board['status']!='readable':
        result.update(reason=board['status'],improve='supply a readable board')
        return result
    placement=[d for d in sources if d['kind']=='placement file']
    smd=[(ref,r) for ref,r in individuals(parts[key(board)]) if eligible_smd(r)]
    cpl=Matches(parts_of(placement,parts))
    if not any(r['soldered']=='SMD' for _,r in smd):
        smd=[]          # the builder can use THT parts for all of them
    covered=[(ref,r) for ref,r in smd if cpl.matches(ref,r)]
    target=covered or smd
    result.update(smd=len(smd),unclear=sum(is_unclear(r) for _,r in individuals(parts[key(board)])),not_in_placement=len(smd)-len(covered),graded=len(target),
                  placement_files=join(d['document'] for d in placement))
    count_numbers(result,target,sources,parts)
    refs=[refkey(ref) for ref,_ in target]
    fixes=[]
    if not covered:
        if any(placeholder(ref) for ref in refs):
            fixes.append('give each SMD part a reference')
        if len(set(refs))!=len(refs):
            fixes.append('make SMD references unique')
        if board['document'].lower().endswith(('.kicad_pcb','.kicad_pcb-bak')) and any(
                r['mounting']!='SMD' for _,r in target):
            fixes.append('mark every SMD footprint as SMD in KiCad')
    return set_grade(result,fixes)


# spec-beta.md: When the program runs again
def calculate(module,all_docs,all_parts,old,stamps):
    docs=[d for d in all_docs if d['used']=='yes']
    # A smaller BOM isn't counted, but it completes the larger one, and its order numbers count.
    helping=[d for d in all_docs if d['used']=='completes']
    excluded=join(d['document'] for d in all_docs if d['why'].startswith(('solder stencil','front panel')))
    empty=join(d['document'] for d in all_docs if d['why']==NOTHING_FOUND)
    halves={key(d) for d in all_docs if d['kind']=='board' and d['why'].startswith(DRAWN_TWICE[0]) and not d['why'].endswith(OLDER)}
    smaller=[row for row in all_parts if key(row) in halves]
    parts=defaultdict(list)
    for row in all_parts:
        if row['used'] in ('yes','completes'):
            parts[key(row)].append(row)
    cache={}
    def reuse(label,inputs,compute):
        stamp=digest(inputs)
        last=old.get(label,{})
        cache[label]=last if last.get('key')==stamp else dict(key=stamp,value=compute())
        return cache[label]['value']

    full=completed(parts)
    kind,selected,named,reason=choose(docs,full)
    optional=[r for r in named if 'optional' in marks_of(r)]
    chosen={key(d) for d in selected}
    fillers={tuple(s) for d in selected for r in full.get(key(d),()) for s in r.get('filled_by',())}-chosen
    selected_too=selected+[d for d in docs+helping if key(d) in fillers]
    details=evidence(docs,selected_too,excluded)
    shared=[d['document'] for d in selected if ' | ' in d['modules'] and d['same_hardware']!='yes']
    names=join(d['document'] for d in selected_too)
    layers=[d for d in docs if d['kind']=='gerbers']
    settled=evidence(docs,selected_too+layers,excluded)
    def answer():
        result,possible=decided(named)
        counted=named
        if optional and result['answer']!='THT' and kind!='gerbers' and not reason:
            other,needed=decided([r for r in named if 'optional' not in marks_of(r)])
            counts=answer_with_optional({result['answer']} if result['answer'] else possible,{other['answer']} if other['answer'] else needed)
            if counts=='needed':
                result,counted=other,[r for r in named if 'optional' not in marks_of(r)]
            elif not counts:
                result=dict(result,answer='',reason='incomplete · nobody knows whether all SMD components are optional')
        result=dict(result,nothing_found=empty)
        if counted and not reason:
            numbers=tally(counted,result['answer'])
            result.update(component_numbers(numbers),fits=fits(result['answer'],numbers))
        if empty and not result['answer']:
            nothing=result['reason'].startswith('not available')
            result['reason']=NOTHING_FOUND+' in a BOM' if nothing else result['reason']+' · '+NOTHING_FOUND+' in a BOM'
        return result
    def decided(named):
        """The answer from these components, and every answer that is possible"""
        possible=set()
        if reason:
            value,why='',reason
        elif kind=='gerbers':
            value,why='THT',''
        else:
            value,why,possible=conclusions(named,shared)
            if kind=='BOM' and value=='THT':
                enough=bom_is_enough(named,schematics,gerbers_show_tht(docs,len(selected)))
                if not enough:
                    value,why='','incomplete · the BOM names no chip and no transistor, so it can leave out SMD components'
                elif len(enough)>1:
                    more=[d for d in docs+helping if d['kind']==enough[1] and d['status']=='readable']
                    return dict(module=module,answer=value,reason='',source=join(enough),
                                documents=join(d['document'] for d in selected_too+more),
                                **evidence(docs,selected_too+more,excluded)),possible
            if settled_by_gerbers(value,possible,docs,len(selected)):
                return dict(module=module,answer='THT',reason='',source=join([kind,'gerbers']),
                            documents=join(d['document'] for d in selected_too+layers),**settled),possible
            if not value and 'THT' in possible and kind in ('BOM','schematic') and rest_is_tht(named):
                why=f"probably THT: the {kind} names only THT parts, but doesn't say it for all, and nothing confirms it"
        return dict(module=module,answer=value,reason=why,source=kind,documents=names,**details),possible
    needed=['document','references','quantity','count','value','marks','component_kind','soldered',
            'known_package','chip_reference','kind_by_letters','variants','own_facts']
    schematics=[r for d in docs+helping if d['kind']=='schematic' and d['status']=='readable' for r in full.get(key(d),())] if kind=='BOM' else []
    reuse('answer',[stamps['answer'],empty,[[r[k] for k in ('component_kind','variants')] for r in schematics],kind,names,shared,details,reason,settled,
                    [[d[k] for k in ('document','status','gerbers')] for d in layers],
                    [[p[k] for k in needed] for p in named]],answer)
    supplied=maker_supplied(docs,parts)
    drawings=[d for d in docs if d['kind'] in ('board','schematic')]
    reuse('boms',[stamps['boms'],supplied,evidence(docs,drawings,excluded),drawings,
                  [] if supplied else parts_of(drawings,parts),[] if supplied else smaller],lambda:generate(module,docs,parts,excluded,smaller))
    boards=[d for d in docs if d['kind']=='board']
    placement=[d for d in docs if d['kind']=='placement file' and d['status']=='readable']
    if placement and not any(d['status']=='readable' for d in boards):
        placed,sources=parts_of(placement,full),supplier_sources(None,docs+helping)
        reuse('grade/',[stamps['grade'],placed,sources,evidence(docs,[],excluded),parts_of(sources,parts)],
              lambda:grade_placement(module,docs,parts,placed,excluded,helping))
        return cache
    for d in boards or [None]:
        label='grade/'+d['document'] if d else 'grade/'
        sources=supplier_sources(d,docs+helping) if d else []
        fields=['document','kind','references','value','footprint']+NUMBERS
        reused=[ [p[k] for k in fields] for p in parts_of(sources,parts)
                if p['kind']=='placement file' or any(p[k] for k in NUMBERS)]
        reuse(label,[stamps['grade'],d,parts[key(d)] if d else [],sources,
                     evidence(docs,[],excluded),reused],lambda:grade(module,d,docs,parts,excluded,helping))
    return cache


def make_repo(repo,out,modules,docs,parts,commits):
    """`commits`: the commits that the documents of each module come from"""
    path=state_dir(out,repo)/'results.json'
    previous=read_state(path,{})
    by_module=defaultdict(list)
    for p in parts:
        by_module[p['module']].append(p)
    current={}
    base=code_stamp('results','parts_table','patterns')
    stamps=dict(answer=[base,code_stamp('solder','part_numbers','answers')],grade=[base,code_stamp('patterns/3')],boms=[base,code_stamp('solder')])
    for module in modules:
        current[module]=calculate(module,[d for d in docs if d['module']==module],by_module[module],
                                  previous.get(module,{}),stamps)
        current[module]['commit']=commits[module]
    write_state(path,current)
    return len(current)


def jobs(out,assignments,failed,commits):
    def groups(name,fields):
        data=read_table(out/name,fields,output=True)
        for repo,rows in groupby(data,key=lambda r:r['local_repo']):
            yield repo,list(rows)
    docs=groups('module-documents.tsv',MD)
    parts=groups('parts-table.tsv',PARTS)
    d,p=next(docs,None),next(parts,None)
    for repo in sorted(assignments):
        a,b=[],[]
        if d and d[0]==repo:
            a,d=d[1],next(docs,None)
        if p and p[0]==repo:
            b,p=p[1],next(parts,None)
        if repo not in failed:
            yield repo,out,assignments[repo],a,b,{m:commits[m] for m in assignments[repo]}


def run(root,out):
    assignments,issues,failed=stage_info(out,'results')
    issues=[i for i in issues if i['issue'] not in (LOOK,DOES_NOT_FIT)]
    entries=by_hand(root)
    commits=read_state(out/'.state'/'commits.json',{})
    for repo,_,error in parallel(make_repo,jobs(out,assignments,failed,commits)):
        if error:
            issues.append(dict(local_repo=repo,issue='repo failed',path='results',detail=error))
    answers,grades,index=[],[],[]
    made={}
    def add(own,boards,repos):
        """`own`: what the program itself says"""
        module=own['module']
        grade,why=module_grade(boards)
        line=dict(own,**with_entry(own['answer'],own.get('documents',''),entries.get(module)),grade=grade,grade_reason=why,commit=join(repos))
        answers.append(line)
        grades.extend(boards)
        repo=repos[0].partition('@')[0] if repos else ''
        if line.get('look'):
            issues.append(dict(local_repo=repo,issue=LOOK,path=module,detail=line['look']))
        if not own.get('fits',True):
            issues.append(dict(local_repo=repo,issue=DOES_NOT_FIT,path=module,detail=' '.join(f'{k}: {own[k]}' for k in COMPONENTS)+' · '+(own['answer'] or 'blank')))
    for cache in snapshots(out,assignments,'results'):
        add(cache['answer']['value'],[cache[k]['value'] for k in sorted(cache) if k.startswith('grade/')],cache.get('commit',[]))
        product=cache['boms']['value']
        index.append(product['index'])
        module=product['index']['module']
        folder=out/'generated-boms'/module
        folder.mkdir(parents=True,exist_ok=True)
        made[module]=sorted(product['files'])
        for name,rows in product['files'].items():
            tsv(folder/name,BOM,rows,quoted=True)
    for module in sorted(m for m,repos in commits.items() if not repos):
        nothing=dict(module=module,reason=ON_WEB_PAGE)
        add(dict(nothing,answer=''),[nothing],[])
        index.append(nothing)
    for module in sorted(entries.keys()-{a['module'] for a in answers}):
        issues.append(dict(local_repo='',issue=LOOK,path=module,detail='the module has no line in the results'))
    manifest=out/'.state'/'generated.json'
    for module,names in read_state(manifest,{}).items():
        if not re.fullmatch(r'[\w.-]+',module) or module in ('.','..'):
            continue
        folder=out/'generated-boms'/module
        for name in set(names)-set(made.get(module,[])):
            if re.fullmatch(r'generated-[\w.-]+\.tsv',name):
                (folder/name).unlink(missing_ok=True)
        if module not in made and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    write_state(manifest,made)
    tsv(out/'answers.tsv',ANSWERS,answers)
    tsv(out/'grades.tsv',GRADES,grades)
    tsv(out/'generated-boms.tsv',INDEX,index)
    finish_report(out,issues)
    print(f'{len(answers)} modules, {sum(map(len,made.values()))} generated BOMs, '
          f'{len(grades)} board or module grade entries')
    if entries:
        compared=Counter(a.get('compared') for a in answers)
        print('answers by hand, compared with the program: '+', '.join(f'{compared[c]} {c}' for c in COMPARED))
    for issue in (LOOK,DOES_NOT_FIT):
        if named:=sorted((i['path'],i['detail']) for i in issues if i['issue']==issue):
            print(f"{issue}: {'; '.join(': '.join(n) for n in named)}")


if __name__=='__main__':
    try:
        run(*options())
    except (OSError,ValueError) as e:
        sys.exit(message(e))
