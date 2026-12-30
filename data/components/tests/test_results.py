"""Invented modules and components for Steps 3 and 4."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import answers
import common
from common import encode
import grades
import part_numbers
import parts_table as pt
import patterns
import results
import solder


def doc(path='main.kicad_pcb',kind='board',**extra):
    row=dict(module='p1',local_repo='maker/synth',document=path,kind=kind,modules='p1',
             status='readable',used='yes',new='no',why='',reason='',previous='no',
             out_of_date='no',placement_board='',gerbers='',has_parts=True,
             fingerprint=path,files=[],points=[],same_hardware='no')
    row.update(extra)
    return row


def part(source,refs='R1',**changes):
    record = dict.fromkeys(pt.PARTS,'')
    record.update({k:source[k] for k in pt.PARTS[:5]})
    names=refs.split() or ([''] if source['kind']=='board' else [])
    record.update(references=encode(names),component_kind='other',soldered='SMD',
                  mounting='SMD',known_package='yes',chip_reference='no',kind_by_letters='no',
                  count=str(len(names) or 1),value='10k',footprint='R_0805')
    record.update(changes)
    return record


def decide(docs,rows,cache=None):
    return results.calculate('p1',docs,rows,cache or {},dict(answer='a',grade='b',boms='c'))


class Choice(unittest.TestCase):
    def test_documents_complete_each_other(self):
        def row(document,refs,value,kind,solder,**more):
            return dict(dict(document=document,kind='BOM',references=json.dumps(refs),value=value,component_kind=kind,soldered=solder,
                             known_package='no',chip_reference='no',kind_by_letters='no',variants='',count=str(len(refs)),quantity='',marks=''),**more)
        def after(a,*others):
            parts={('a','BOM'):[a]}
            parts.update({(str(i),'schematic'):[o] for i,o in enumerate(others)})
            return [(json.loads(r['references']),r['component_kind'],r['soldered']) for r in solder.completed(parts)['a','BOM']]
        a=row('a',['C1','C2','C?'],'100n','other','unknown',quantity='3')
        b=row('b',['C1'],'0.1uF','other','SMD')
        self.assertEqual(after(a,b),[(['C1'],'other','SMD'),(['C2','C?'],'other','unknown')])
        # A contradiction leaves it open, and another value is another component.
        self.assertEqual(after(a,b,row('c',['C1'],'100n','other','THT')),[(['C1','C2','C?'],'other','unknown')])
        self.assertEqual(after(a,row('b',['C1'],'10u','other','SMD')),[(['C1','C2','C?'],'other','unknown')])
        # Known facts never change.
        self.assertEqual(after(row('a',['C1'],'','other','THT'),b),[(['C1'],'other','THT')])
        # THT without a typical package makes a chip `other`.
        u=row('a',['U1'],'','chip','unknown')
        self.assertEqual(after(u,row('b',['U1'],'','other','THT')),[(['U1'],'other','THT')])
        self.assertEqual(after(u,row('b',['U1'],'','chip','THT')),[(['U1'],'chip','THT')])
        # The letters of a reference give way to a kind that others name, but not to other letters.
        r=row('a',['R5'],'','other','unknown',kind_by_letters='yes')
        pot=row('b',['R5'],'','panel hardware','THT')
        self.assertEqual(after(r,pot),[(['R5'],'panel hardware','THT')])
        self.assertEqual(after(r,dict(pot,kind_by_letters='yes')),[(['R5'],'other','THT')])
        self.assertEqual(after(dict(r,kind_by_letters='no'),pot),[(['R5'],'other','THT')])
        self.assertEqual(after(r,pot,row('c',['R5'],'','accessory','THT')),[(['R5'],'other','THT')])
        # Two numbers that disagree stay on one line.
        self.assertEqual(after(dict(a,quantity='5'),b),[(['C1','C2','C?'],'other','mixed')])

    def test_rest_of_a_bom(self):
        def row(name,n,kind,solder,variants=''):
            return dict(document=name,references='[]',count=str(n),component_kind=kind,soldered=solder,known_package='no',
                        chip_reference='no',kind_by_letters='no',variants=variants)
        rows=[row('a',10,'other','THT'),row('a',2,'chip','unknown'),row('a',1,'accessory','unknown'),row('b',3,'other','unknown')]
        self.assertFalse(solder.rest_is_tht([rows[0],row('a',2,'other','unknown')]))        # no chip and no transistor
        self.assertTrue(solder.rest_is_tht(rows))       # all BOMs together
        # SMD in a row whose references say different things counts too.
        mixed=row('a',2,'mixed','mixed',json.dumps([['other','SMD','no','no','no'],['other','unknown','no','no','no']]))
        self.assertFalse(solder.rest_is_tht(rows+[mixed]))
        self.assertFalse(solder.rest_is_tht(rows+[dict(mixed,document='b')]))     # one BOM with SMD is enough

    def test_rest_of_several_boms(self):
        def row(name,refs,kind='other',solder='THT',value='10k',**more):
            return dict(dict(document=name,references=json.dumps(refs),count=str(len(refs)),component_kind=kind,soldered=solder,value=value,known_package='no',
                             chip_reference='no',kind_by_letters='no',variants=''),**more)
        names=lambda a,b: [f'R{i}' for i in range(a,b)]
        chip=row('a',['U1'],'chip','unknown')
        for second,enough in (((3,9),False),((3,10),True)):
            self.assertEqual(solder.rest_is_tht([chip,row('a',names(0,6)),row('b',names(*second),value='10 K')]),enough)
        # Another value is another component, and without a value the reference is enough.
        self.assertTrue(solder.rest_is_tht([chip,row('a',names(0,6)),row('b',names(0,4),value='1k')]))
        self.assertFalse(solder.rest_is_tht([chip,row('a',names(0,9)),row('b',names(0,9),value='')]))
        # Without references, only the BOM with the most of them counts.
        loose=lambda name,n: row(name,[],count=str(n))
        self.assertFalse(solder.rest_is_tht([chip,loose('a',9),loose('b',9)]))
        self.assertTrue(solder.rest_is_tht([chip,loose('a',9),row('b',['R1'])]))
        # The program recognises nothing in the second BOM.
        enough=[chip,row('a',names(0,20))]
        self.assertTrue(solder.rest_is_tht(enough))
        self.assertFalse(solder.rest_is_tht(enough+[row('b',['X1'],'unknown','unknown')]))
        self.assertTrue(solder.rest_is_tht(enough+[row('b',['X1'],'unknown','unknown'),row('b',['J1'],'panel hardware','unknown')]))

    def test_layout_drawings(self):
        def used(*docs):
            pt.select_documents(docs)
            return [d['document'] for d in docs if d['used']=='yes']
        def drawing(name,on,n=5,**more):
            return doc(name,'layout drawing',**dict(dict(drawn_on=on,components=n),**more))
        drawings=lambda: [drawing('a.diy','breadboard',9),drawing('b.diy','perfboard'),drawing('d.diy','stripboard'),drawing('c.diy','stripboard'),drawing('e.diy','stripboard',4)]
        self.assertEqual(used(*drawings()),['c.diy'])
        self.assertEqual(used(*drawings()[:2]),['b.diy'])
        self.assertEqual(used(doc('ibom.html','iBOM'),*drawings()),['ibom.html'])
        self.assertEqual(used(doc(points=[('r1','f','1')]),*drawings()),['main.kicad_pcb'])
        # A board that nobody can read, or one without components, isn't enough.
        self.assertEqual(used(doc(status='unreadable'),*drawings()[:1]),['main.kicad_pcb','a.diy'])
        self.assertEqual(used(doc(has_parts=False),*drawings()[:1]),['a.diy'])
        self.assertEqual(used(drawing('a.diy','',status='unreadable'),drawing('b.diy','breadboard')),['b.diy'])
        # It counts before the BOMs, but has no BOM and no grade of its own.
        one=drawing('a b.diy','stripboard')
        bom=doc('bom.csv','BOM')
        made=decide([bom,one],[part(one,soldered='THT'),part(bom)])
        self.assertEqual((made['answer']['value']['answer'],made['answer']['value']['source']),('THT','layout drawing'))
        self.assertFalse(decide([one],[part(one,soldered='THT')])['boms']['value']['files'])
        self.assertEqual(made['grade/']['value']['grade']['reason'],'not available')

    def test_kind_by_letters(self):
        c=pt.Classifier()
        by=lambda ref,**row: c.identify(row,ref)[-1]
        self.assertEqual((by('R5'),by('R5',value='pot'),by('R5',description='linear pot'),by('X?'),by('R5',value='B100K')),
                         ('yes','no','no','no','no'))

    def test_part_numbers_of_other_modules(self):
        def row(module,doc,kind='BOM',**facts):
            return dict(dict.fromkeys(pt.PARTS,''),module=module,local_repo='o/'+module,document=doc,kind=kind,used='yes',references='["U1"]',
                        count='1',**dict(dict(component_kind='unknown',soldered='unknown',known_package='no',chip_reference='no',kind_by_letters='no'),**facts))
        def fill(target,*others):
            return part_numbers.Known([target,*others]).fill(target,pt.CLASS)
        mine=row('p1','a.csv',lcsc='C123')
        board=row('p2','b.brd','board',component_kind='other',soldered='SMD',flat_pads='2',drilled_pads='0',lcsc='c123',manufacturer='TI')
        r=fill(mine,board)
        # One maker is enough for the kind and SMD, but everything else needs two.
        self.assertEqual((r['component_kind'],r['soldered'],r['manufacturer']),('other','SMD',''))
        self.assertEqual(r['from_other_modules'],'component_kind: p2 b.brd | soldered: p2 b.brd')
        self.assertEqual(fill(mine,board,dict(board,module='p3',document='c.brd'))['manufacturer'],'')       # the same maker again
        self.assertEqual(fill(mine,board,dict(board,module='p3',local_repo='o2/p3'))['manufacturer'],'TI')
        # SMD only comes from pads. A contradiction leaves the field blank. The own facts always count more.
        self.assertEqual(fill(mine,dict(board,kind='BOM',flat_pads=''))['soldered'],'unknown')
        r=fill(mine,board,dict(board,module='p3',local_repo='o/p3',soldered='THT'))
        self.assertEqual((r['component_kind'],r['soldered']),('other','unknown'))
        self.assertEqual(fill(dict(mine,manufacturer='ST'),board)['manufacturer'],'ST')
        # A document that belongs to both modules isn't another one, and a short part number doesn't count.
        self.assertEqual(fill(mine,dict(board,module='p1'))['from_other_modules'],'')
        self.assertEqual(fill(row('p1','a.csv',part_number='TL072'),dict(board,part_number='TL072',lcsc=''))['soldered'],'unknown')
        self.assertEqual(fill(row('p1','a.csv',part_number='tl072 cdr'),dict(board,part_number='TL072CDR',lcsc=''))['soldered'],'SMD')
        # A THT chip needs a typical package, as everywhere.
        chip=dict(mine,component_kind='chip')
        self.assertEqual(fill(chip,dict(board,soldered='THT'))['component_kind'],'other')
        self.assertEqual(fill(chip,dict(board,soldered='THT',component_kind='chip'))['component_kind'],'chip')
        # The other documents of the module come first. What they leave open comes from the other module.
        filled=fill(mine,board)
        after=lambda *own: [(r['component_kind'],r['soldered']) for r in solder.completed(
            {('a.csv','BOM'):[filled],**{(o['document'],o['kind']):[o] for o in own}})['a.csv','BOM']]
        self.assertEqual(after(),[('other','SMD')])
        self.assertEqual(after(row('p1','c.sch','schematic',component_kind='panel hardware',soldered='THT')),[('panel hardware','THT')])
        self.assertEqual(after(row('p1','c.sch','schematic',component_kind='panel hardware')),[('panel hardware','SMD')])
        table=list(part_numbers.Known([mine,board,dict(board,module='p3',local_repo='o/p3',soldered='THT')]).table())
        self.assertEqual([(t['number_in'],t['number'],t['manufacturer'],t['modules'],t['contradictions']) for t in table],
                         [('lcsc','c123','TI','p1 p2 p3','soldered: SMD / THT')])

    def test_footprints_and_chips_of_other_modules(self):
        def row(module,owner,kind='board',**facts):
            return dict(dict.fromkeys(pt.PARTS,''),module=module,local_repo=owner+'/r',document=module+kind,kind=kind,used='yes',references='[]',
                        **dict(dict(count='1',component_kind='other',soldered='SMD',flat_pads='2',drilled_pads='0',known_package='no',chip_reference='no',kind_by_letters='no'),**facts))
        def fill(boms,*boards):
            known=part_numbers.Known([*boms,*boards])
            return [(r['component_kind'],r['soldered'],r['from_other_modules']) for r in known.completed(boms,pt.CLASS)]
        bom=lambda **facts: row('p1','me','BOM',**dict(dict(soldered='unknown',flat_pads='',drilled_pads=''),**facts))
        mine=bom(footprint='CAP_6.3x7')
        a,b=row('p2','anna',footprint='lib:cap-6.3X7'),row('p3','ben',footprint='CAP6.3x7')
        shown='soldered: boards of other modules'
        self.assertEqual(fill([mine],a,b),[('other','SMD',shown)])
        for boards in ((a,),(a,dict(b,local_repo='Anna/two')),(a,b,row('p4','carl',footprint='CAP_6.3x7',flat_pads='0',drilled_pads='2')),(a,dict(b,footprint='CAP_63x7'))):
            self.assertEqual(fill([mine],*boards),[('other','unknown','')])
        # Not for panel hardware, and never against what the document says.
        self.assertEqual(fill([dict(mine,component_kind='panel hardware')],a,b),[('panel hardware','unknown','')])
        self.assertEqual(fill([dict(mine,soldered='THT')],a,b),[('other','THT','')])
        tht=[dict(r,flat_pads='0',drilled_pads='8') for r in (a,b)]
        self.assertEqual(fill([dict(mine,component_kind='chip')],*tht),[('other','THT',shown)])
        # The boards know how many pins a chip has, and the BOM lists the sockets.
        chip=row('p2','anna',component_kind='chip',soldered='THT',value='TL072CP',flat_pads='0',drilled_pads='8')
        ics=bom(component_kind='chip',value='TL072',count='2')
        socket=bom(component_kind='chip socket',soldered='THT',value='8 pin DIL socket',count='2')
        self.assertEqual(fill([ics,socket],chip),[('chip','THT',shown),('chip socket','THT','')])
        self.assertEqual(fill([ics,dict(socket,count='1')],chip)[0][1],'unknown')
        self.assertEqual(fill([ics,socket],chip,dict(chip,value='TL072',drilled_pads='14'))[0][1],'unknown')
        self.assertEqual(fill([ics,dict(socket,document='second BOM')],chip)[0][1],'unknown')
        # A socket can also be for a chip whose number of pins nobody knows.
        other=bom(component_kind='chip',value='XYZ1')
        self.assertEqual(fill([ics,socket,other],chip)[0][1],'unknown')
        self.assertEqual([r[1] for r in fill([ics,dict(socket,count='3'),other],chip)],['THT','THT','unknown'])
        self.assertEqual([part_numbers.chip_name(v) for v in ('TL072CP 8 pins','SN74HC14N','4051BE','LM13700N/NOPB','quad','555')],['TL072','SN74HC14','4051','LM13700','',''])
        # Some BOMs only have the name in the description.
        self.assertEqual(fill([dict(ics,value='',description='TL072 op amp'),socket],chip)[0][1],'THT')
        # A component of unknown kind counts as a chip if the boards know it.
        some=dict(other,component_kind='unknown')
        self.assertEqual([r[1] for r in fill([ics,socket,some],chip)],['THT','THT','unknown'])
        self.assertEqual(fill([ics,socket,dict(some,value='TL072')],chip)[0][1],'unknown')

    def test_maker_notes(self):
        c=pt.Classifier()
        def row(what,solder,notes,**more):
            return dict(dict.fromkeys(pt.PARTS,''),references='["Q1"]',count='1',component_kind=what,soldered=solder,known_package='no',
                        chip_reference='no',kind_by_letters='no',maker_notes=notes)|more
        read=lambda *args,**more: ' '.join(c.with_notes(row(*args,**more))[k] for k in pt.CLASS[:2])
        self.assertEqual(read('transistor','unknown','SMD, pre-soldered'),'transistor SMD')
        self.assertEqual(read('transistor','unknown','through hole'),'other THT')
        self.assertEqual(read('transistor','unknown','TO-92'),'transistor THT')
        # They only count if nothing else shows it, and never for the kind.
        self.assertEqual(read('other','SMD','through hole'),'other SMD')
        self.assertEqual(read('unknown','unknown','potentiometer'),'unknown THT')
        self.assertEqual(c.identify(dict(value='see note',maker_notes='SMD potentiometer'),'')[:2],('unknown','unknown'))
        # What another document of the module says counts more.
        noted=c.with_notes(row('other','unknown','SMD',document='a',kind='BOM'))
        self.assertEqual(json.loads(noted['own_facts'])[:2],['other','unknown'])
        after=solder.completed({('a','BOM'):[noted],('b','schematic'):[row('other','THT','',document='b',kind='schematic')]})
        self.assertEqual(after['a','BOM'][0]['soldered'],'THT')
        after=solder.completed({('a','BOM'):[noted],('b','schematic'):[row('other','unknown','',document='b',kind='schematic')]})
        self.assertEqual(after['a','BOM'][0]['soldered'],'SMD')

    def test_higher_version_of_the_same_board_stays(self):
        def used(*boards):
            docs=[doc(name+'.brd',points=[(f'r{i}','f','1') for i in range(n)]) for name,n in boards]
            pt.select_documents(docs)
            return [d['document'][:-4] for d in docs if d['used']=='yes'],docs
        self.assertEqual(used(('adsr2_v2',12),('adsr_v3',10))[0],['adsr_v3'])
        self.assertEqual(used(('old/adsr2_v2',12),('v9/adsr',10))[0],['old/adsr2_v2'])       # only the names of the files count
        self.assertEqual(used(('a_v3',12),('b_v2',10))[0],['a_v3'])
        # A much smaller board can be another one with its own version numbers.
        self.assertEqual([used(('main_v1',12),('control_v3',n))[0] for n in (9,8)],[['control_v3'],['main_v1']])
        # What was only on the old one is compared again.
        names,docs=used(('a_v2',12),('b_v3',10),('c',4),('d',11))
        self.assertEqual(names,['d'])
        self.assertTrue(docs[0]['why'].endswith(pt.OLDER))

    def test_components_of_a_smaller_board(self):
        big,half=doc('big.kicad_pcb'),doc('half.kicad_pcb',used='no',why='same board as big.kicad_pcb')
        rows=[part(big,'R1 R2'),dict(part(half,'R1'),used='no'),dict(part(half,'R9'),used='no')]
        made=lambda half: next(iter(decide([big,half],rows)['boms']['value']['files'].values()))[0]['missing_on_boards']
        self.assertEqual(made(half),'R9 10k [half.kicad_pcb]')
        self.assertEqual(made(dict(half,why=half['why']+pt.OLDER)),'')

    def test_unknown_quantity(self):
        bom=doc('bom.csv','BOM')
        def open_row(**more):
            return part(bom,'',**dict(dict(count='1',quantity='?',soldered='THT'),**more))
        smd=part(bom,'R1')
        # One THT part or more than five: both answers are possible.
        self.assertEqual(solder.conclusions([smd,open_row()])[2],{'SMD','both'})
        self.assertEqual(solder.conclusions([open_row()])[0],'THT')
        saved=dict(dict.fromkeys(common.SAVED,''),description='resistor',quantity='?')
        group,=pt.group_parts('BOM',[saved],pt.Classifier())
        self.assertEqual((group['count'],group['quantity'],group['references']),(1,'?','[]'))
        # A list of what somebody has ordered doesn't replace a BOM.
        board=doc()
        self.assertEqual(len(decide([board,bom],[part(board,'R1 R2'),open_row(),open_row(value='x')])['boms']['value']['files']),1)
        self.assertFalse(decide([board,bom],[part(board,'R1 R2'),open_row(quantity='2',count='2')])['boms']['value']['files'])

    def test_optional_components(self):
        board=doc()
        def answer(*rows):
            a=decide([board],list(rows))['answer']['value']
            return a['answer'],a['reason']
        smd,tht=part(board,'C1',marks='optional'),part(board,'R1',soldered='THT',mounting='THT')
        self.assertEqual(answer(smd,tht),('THT',''))
        self.assertEqual(answer(smd,part(board,'R2'),tht),('SMD',''))
        value,why=answer(smd,tht,part(board,'R3',soldered='unknown',mounting=''))
        self.assertEqual((value,'optional' in why),('',True))
        self.assertEqual(answer(smd),('SMD',''))            # without it, nothing is left
        # The grade and the generated BOM treat it like all others.
        made=decide([board],[smd,tht])
        self.assertEqual(made['grade/main.kicad_pcb']['value']['grade']['smd'],1)

    def test_bom_without_components(self):
        info=dict(doc('bom.csv','BOM'),has_parts=False,nothing_found=True)
        pt.select_documents([info])
        self.assertEqual((info['used'],info['why']),('no',common.NOTHING_FOUND))
        def answer(docs,rows=()):
            a=decide(docs,list(rows))['answer']['value']
            return a['answer'],a['reason'],a['nothing_found']
        self.assertEqual(answer([info]),('',common.NOTHING_FOUND+' in a BOM','bom.csv'))
        board=doc()
        self.assertEqual(answer([board,info],[part(board)]),('SMD','','bom.csv'))
        self.assertTrue(answer([board,info],[part(board,soldered='unknown')])[1].endswith('· '+common.NOTHING_FOUND+' in a BOM'))

    def test_numbers_that_do_not_fit(self):
        def row(maker,value,**more):
            return dict(dict.fromkeys(pt.PARTS,''),module=maker,local_repo=maker+'/x',document='a.csv',kind='BOM',used='yes',references='["R1"]',count='1',
                        component_kind='other',soldered='unknown',known_package='no',chip_reference='no',kind_by_letters='no',value=value,lcsc='C5',**more)
        others=[row(m,'100k',mouser='71-1',manufacturer='TI') for m in ('m1','m2')]
        def fill(value,*rows):
            target=row('own',value)
            r=part_numbers.Known([target,*rows]).fill(target,pt.CLASS)
            return r['mouser'],r['manufacturer'],r['notes']
        self.assertEqual(fill('0.1M_0603',*others),('71-1','TI',''))
        got=fill('47k',*others)
        self.assertEqual(got[:2],('',''))
        self.assertIn("C5 doesn't fit the value",got[2])
        self.assertIn('100k',got[2])
        self.assertEqual(fill('47k',*others,row('m3','47k'),row('m4','47k'))[2],'')      # equally many makers
        self.assertEqual(fill('see text',*others)[2],'')

    def test_letters_behind_the_part_of_the_circuit(self):
        self.assertEqual([pt.ref_letters(r) for r in ('S_R20','C_FB_A1','S_XY20','A:R8','R_LED')],['R','C','S','R','R'])

    def test_smd_components_of_copies_and_of_other_boards(self):
        def row(doc,kind,refs,value='',solder='SMD',count=None,**more):
            return dict(dict.fromkeys(pt.PARTS,''),document=doc,kind=kind,used='yes',references=json.dumps(refs),count=str(count or len(refs)),quantity=str(count or ''),value=value,
                        component_kind='other',soldered=solder,known_package='no',chip_reference='no',kind_by_letters='no',**more)
        def many(letter,n):
            return [letter+str(i) for i in range(1,n+1)]
        def both(*rows):
            found=grades.grade_documents('p1',list(rows),[])[0]
            return answers.component_numbers(answers.tally(rows,'SMD'))['smd'],found['smd']
        # Two boards: some components have the same reference and value by chance (p175)
        self.assertEqual(both(row('front','BOM',many('R',4),'10k'),row('front','BOM',many('C',6),'1u'),row('back','BOM',many('R',4),'10k'),row('back','BOM',many('C',6),'10n')),(20,20))
        # One list repeats the other, but spells the values differently (p730)
        self.assertEqual(both(row('a','iBOM',many('C',10),'100nF'),row('b','iBOM',many('C',10),'100nF Unpolarized capacitor')),(10,10))
        # A row without references stands for as many components as its quantity says (p286)
        self.assertEqual(both(row('a','BOM',[],'10k',count=5),row('a','BOM',['R1'],'1k')),(6,6))
        def placed(rows,others):
            result,lines=grades.grade_placement('p1',rows,others)
            return result['smd'],[(l['reference'],l['counts'],grades.written(l['contradictions'])) for l in lines if not l['counts']]
        # The factory doesn't get what every other document leaves out (p718, p726)
        files=[row('pos','placement file',['R1','R2'],'')]
        self.assertEqual(placed(files,[row('bom','BOM',['R1'],'1k'),row('bom','BOM',['R2'],'1k',marks='not fitted')]),(1,[('R2',False,'another mark: not fitted [bom]')]))
        self.assertEqual(placed(files,[row('bom','BOM',['R1','R2'],'1k'),row('ibom','iBOM',['R2'],'1k',marks='not in BOM')])[0],2)
        # The BOM of the other board says nothing about this placement file (p728)
        rows={('main pos','placement file'):[row('main pos','placement file',many('R',10),solder='unknown')],('main','BOM'):[row('main','BOM',many('R',10),'1k')],
              ('voice','BOM'):[row('voice','BOM',many('R',8),'2k',solder='THT'),row('voice','BOM',many('C',9),'1u')]}
        self.assertEqual({r['soldered'] for r in solder.completed(rows)['main pos','placement file']},{'SMD'})

    def test_placement_file_that_repeats_another(self):
        def select(first,second,board=()):
            docs=[dict(document=name,kind='placement file',status='readable',fingerprint=name,new='no',points=[],has_parts=True,bom={r:set() for r in refs},known=0,components=1)
                  for name,refs in (('a.csv',first),('b.csv',second))]
            pt.select_documents(docs)
            return [d['used'] for d in docs]
        front,back=[f'r{i}' for i in range(10)],[f'c{i}' for i in range(10)]
        self.assertEqual(select(front,front),['yes','completes'])
        self.assertEqual(select(front,back),['yes','yes'])
        self.assertEqual(select(front+back,front),['yes','yes'])       # it can also be a second board

    def test_unexplained_difference(self):
        def why(answer,graded,rows=(),placed=()):
            return answers.unexplained(Counter(answer),Counter(graded),rows,set(placed))
        marked=dict(references='["S1"]',marks='not in placement file')
        self.assertEqual(why(['r1','r1'],['r1']),'only in answers.tsv: R1')
        self.assertEqual(why([],['u1','']),'only in grades.tsv: (no reference), U1')
        self.assertEqual(why(['r1','s1'],['r1'],[marked]),'')
        self.assertEqual(why(['r1','j1'],['r1'],placed=['r1']),'')      # only the BOM names J1

    def test_numbers_of_components(self):
        def row(doc,refs,what,solder,**more):
            return dict(dict(document=doc,kind='BOM',references=json.dumps(refs),count=str(max(1,len(refs))),quantity='',variants='',marks='',value='',component_kind=what,
                        soldered=solder,known_package='no',chip_reference='no',kind_by_letters='no'),**more)
        def numbers(answer,*rows):
            total=answers.tally(rows,answer)
            return {k:n for k,n in answers.component_numbers(total).items() if n},answers.fits(answer,total)
        # The number of references counts, and a row without a known quantity is one component.
        self.assertEqual(numbers('THT',row('a',['R1','R2'],'other','THT',quantity='5'),row('a',[],'other','THT',quantity='?')),({'tht':3},True))
        # A component in two documents counts once. If they contradict each other, nobody knows what it is.
        self.assertEqual(numbers('SMD',row('a',['R1','R2'],'other','SMD',value='1k'),row('b',['R1'],'other','SMD',value='1k')),({'smd':2},True))
        self.assertEqual(numbers('',row('a',['R1'],'other','SMD'),row('b',['R1'],'other','THT')),({'unclear':1},True))
        self.assertEqual(numbers('SMD',row('a',['R1'],'other','SMD'),row('b',['R1'],'other','unknown')),({'smd':1},True))
        self.assertEqual(numbers('SMD',row('a',['R1'],'other','SMD',value='1k'),row('b',['R1'],'other','SMD',value='2k')),({'smd':2},True))
        # Each board has its own R1.
        self.assertEqual(numbers('both',row('a',['R1'],'other','SMD',kind='board'),row('b',['R1'],'other','THT',kind='board')),({'smd':1,'tht':1},True))
        # Nobody knows whether the builder needs a component that isn't fitted.
        self.assertEqual(numbers('THT',row('a',['R1'],'other','THT'),row('a',['R2'],'other','SMD',marks='not fitted')),({'tht':1,'unclear':1},True))
        panel=row('a',['P1'],'panel hardware','unknown'),row('a',['X'],'accessory','THT'),row('a',['U1'],'chip','unknown')
        self.assertEqual(numbers('SMD',row('a',['R1'],'other','SMD'),*panel),({'smd':1,'unclear':2},True))
        # Only gerbers can have shown `THT` then, and they show it for the whole board.
        self.assertEqual(numbers('THT',*panel),({'panel_hardware':1,'tht':1,'tht_chips':1},True))
        # Each component of a row can have facts of its own.
        self.assertEqual(numbers('',row('a',['U1','R1'],'mixed','mixed',variants=json.dumps([['chip','THT','no','no','no'],['other','SMD','no','no','no']]))),
                         ({'smd':1,'tht':1,'tht_chips':1},True))
        # What can't be right
        smd=row('a',['R1'],'other','SMD')
        self.assertFalse(numbers('THT',smd)[1])
        self.assertFalse(numbers('both',smd)[1])
        self.assertFalse(numbers('SMD',smd,row('a',['U1'],'chip','THT'))[1])
        self.assertFalse(numbers('SMD',smd,row('a',[f'C{i}' for i in range(6)],'other','THT'))[1])
        self.assertTrue(numbers('SMD',smd,row('a',[f'Q{i}' for i in range(6)],'transistor','THT'))[1])

    def test_grade_of_a_module(self):
        self.assertEqual(answers.module_grade([dict(reason='not available')]),('','not available'))
        self.assertEqual(answers.module_grade([dict(board='a',grade='cpl-ready'),dict(board='b',reason='missing')]),('','b: missing'))
        self.assertEqual(answers.module_grade([dict(grade='parts-identified'),dict(grade='no-smd')]),('parts-identified',''))
        self.assertEqual(answers.module_grade([dict(grade='parts-identified'),dict(grade='cpl-ready')]),('parts-identified',''))
        self.assertEqual(answers.module_grade([dict(grade='parts-identified'),dict(grade='needs-cleanup')]),('needs-cleanup',''))

    def test_bare_boards(self):
        c=pt.Classifier()
        kind=lambda ref='',**row: c.identify(row,ref)[0]
        self.assertEqual([kind(value=v) for v in ('Main PCB','Aluminium front panel','a b c d e f g h PCB','PCB holder')],
                         ['not a component','not a component','unknown','unknown'])
        self.assertEqual((kind(description='Faceplate.'),kind(value='x',description='Main PCB'),kind('X1',value='Main PCB')),
                         ('not a component','unknown','unknown'))

    def test_schematics_of_left_out_boards(self):
        def used(*docs):
            pt.select_documents(docs)
            return [d['document'] for d in docs if d['used']=='yes']
        main=doc(points=[('r1','f','1')])
        self.assertEqual(used(main,doc('panel.kicad_pcb',has_parts=False),doc('panel.kicad_sch','schematic'),doc('main.kicad_sch','schematic')),
                         ['main.kicad_pcb','main.kicad_sch'])
        # Without another board, the maker may only have drawn the schematic so far.
        self.assertEqual(used(doc('panel.kicad_pcb',has_parts=False),doc('panel.kicad_sch','schematic')),['panel.kicad_sch'])
        self.assertEqual(used(doc('a.sch','schematic'),doc('A.kicad_sch','schematic'),doc('b.sch','schematic')),['A.kicad_sch','b.sch'])
        self.assertEqual(used(doc('a.sch','schematic'),doc('a.kicad_sch','schematic',has_parts=False)),['a.sch'])
        self.assertEqual(used(doc('a.sch','schematic'),doc('a.kicad_sch','schematic',status='missing')),['a.sch','a.kicad_sch'])

    def test_schematic_of_a_smaller_board_completes(self):
        big=doc('all.kicad_pcb',points=[('r1','f','1'),('r2','f','2')])
        docs=[big,doc('half.kicad_pcb',points=[('r1','f','1')]),doc('half.sch','schematic'),doc('empty.kicad_pcb',has_parts=False),doc('empty.sch','schematic')]
        pt.select_documents(docs)
        self.assertEqual([d['used'] for d in docs],['yes','no','completes','no','no'])
        # Its part numbers count for the grade, but it gets no BOM.
        half=dict(docs[2],used='completes')
        made=decide([big,half],[part(big),dict(part(half,part_number='RC0805'),used='completes')])
        self.assertEqual(made['grade/all.kicad_pcb']['value']['grade']['identified'],1)
        self.assertEqual(len(made['boms']['value']['files']),1)

    def test_automatic_copies_of_kicad(self):
        def used(*docs):
            pt.select_documents(list(docs))
            return [d['document'] for d in docs if d['used']=='yes']
        copy=lambda **more:doc('x-backups/a.zip!_autosave-old.kicad_pcb',**more)
        self.assertEqual(used(doc('main.kicad_pcb'),copy()),['main.kicad_pcb'])
        self.assertEqual(used(copy(),doc('main.sch','schematic')),['x-backups/a.zip!_autosave-old.kicad_pcb','main.sch'])
        # A board that the program can't use doesn't replace it.
        for other in (doc('main.kicad_pcb',status='unreadable'),doc('main.kicad_pcb',has_parts=False),doc('stencil.kicad_pcb')):
            self.assertIn('x-backups/a.zip!_autosave-old.kicad_pcb',used(other,copy()))
        # Other backups without an original still count.
        self.assertEqual(used(doc('main.kicad_pcb'),doc('old-backup.kicad_pcb')),['main.kicad_pcb','old-backup.kicad_pcb'])

    def test_bom_without_a_chip(self):
        bom,sch,fab=doc('bom.csv','BOM'),doc('main.sch','schematic'),doc('fab.zip','gerbers',gerbers='no flat pads, but holes for components')
        rows=[part(bom,'R1 R2 R3',soldered='THT'),part(bom,'J1',component_kind='panel hardware',soldered='THT')]
        def answer(docs,*more):
            a=decide(docs,rows+list(more))['answer']['value']
            return a['answer'],a['source']
        self.assertEqual(answer([bom]),('','BOM'))
        self.assertEqual(answer([bom],part(bom,'U1',component_kind='chip',soldered='THT')),('THT','BOM'))
        self.assertEqual(answer([bom,sch],part(sch,'R1 R2',soldered='THT')),('THT','BOM | schematic'))
        self.assertEqual(answer([bom,sch],part(sch,'U1',component_kind='chip',soldered='unknown')),('','BOM'))
        self.assertEqual(answer([bom,fab]),('THT','BOM | gerbers'))
        self.assertEqual(answer([bom],part(bom,'C1')),('SMD','BOM'))            # only for THT

    def test_sockets_of_chips(self):
        c=pt.Classifier()
        def kind(value,footprint='',description='',ref='U1',**more):
            return ' '.join(c.identify(dict(value=value,footprint=footprint,description=description,**more),ref)[:2])
        for args,expected in ((('TL074','','with 14 pin ic sockets'),'chip THT'),(('4051','DIP-16 socket'),'chip THT'),(('DIP14','','IC Socket'),'chip socket THT'),
                              (('8 pin DIP socket',),'chip socket THT'),(('28-pin DIL socket',),'chip socket THT'),(('','','IC socket'),'chip socket THT'),
                              (('TL072','IC socket','','SKT1'),'chip socket THT'),(('TL072','','SMD version, not for an IC socket'),'chip SMD'),
                              (('Mono socket',),'panel hardware unknown')):
            self.assertEqual(kind(*args),expected,args)
        self.assertEqual(kind('TL072','8 pin socket','','U1',flat_pads='8',drilled_pads='0'),'chip SMD')
        self.assertEqual(kind('8 pin socket','','','J1').split()[0],'panel')
        self.assertEqual([kind(v,'','DIP IC socket') for v in ('2.54mm, 14 pins','8 pin, 2.54mm pitch','IC Header, 2x7','4051')],['chip socket THT']*3+['chip THT'])
        self.assertNotIn('socket',kind('3 pin, socket-socket','','cable, 3 pin socket'))
        def saved(ref,value,footprint=''):
            return dict(dict.fromkeys(common.SAVED,''),references=ref,value=value,footprint=footprint)
        # The socket has a row of its own, with the reference of its chip.
        rows=pt.group_parts('BOM',[saved('IC1','TL084'),saved('IC1, IC2','DIL socket'),saved('IC3','TL084')],c)
        self.assertEqual([(r['references'],r['component_kind'],r['soldered'],r['count']) for r in rows],
                         [('["IC1"]','chip','THT',1),('["IC1","IC2"]','chip socket','THT',2),('["IC3"]','chip','unknown',1)])
        def row(doc,kind,soldered,value):
            return dict(dict.fromkeys(pt.PARTS,''),document=doc,kind='BOM',references='["IC3"]',count='1',value=value,
                        component_kind=kind,soldered=soldered,known_package='no',chip_reference='yes',kind_by_letters='no')
        done=solder.completed({('a','BOM'):[row('a','chip','unknown','TL084')],('b','BOM'):[row('b','chip socket','THT','DIP14')]})
        self.assertEqual([(r['component_kind'],r['soldered']) for r in done['a','BOM']+done['b','BOM']],[('chip','THT'),('chip socket','THT')])
        self.assertEqual(solder.possibilities(['chip socket','THT','yes','yes','no'],set(),False,set()),{(True,False,6,True)})

    def test_sizes(self):
        tokens=patterns.word_tokens
        for name,xs in (('3.2x2.5mm',0),('3225-4Pin_3.2x2.5mm',0),('2x05x2.54mm',1),('7x7mm',0),('Header_2x05_P2.54mm',1),('2 X 5',1),('10x2,5',0),('1x02 5.08mm',1),('6.3 x 5',0)):
            self.assertEqual(tokens(name).count('x'),xs,name)
        self.assertEqual(tokens('7.2x2.54mm'),['7','2','×','2','54','mm'])

    def test_package_names_of_proteus(self):
        c=pt.Classifier()
        self.assertEqual(c.identify(dict(footprint='RES40'),'X1')[:2],('other','THT'))
        self.assertEqual(c.identify(dict(footprint='CAP-10N'),'C1')[:2],('other','unknown'))

    def test_front_panel_drawn_again(self):
        c=pt.Classifier()
        def board(name,rows):
            base=dict.fromkeys(pt.DETAIL+['references','quantity'],'')
            rows=[dict(base,references=r,value=v,footprint=f,flat_pads='0',drilled_pads='2',connected=n) for r,v,f,n in rows]
            return dict(document=name,kind='board',status='readable',fingerprint=name,new='no',files=[]),rows
        main=board('main.brd',[('J1','','PJ301M','yes'),('J2','','PJ301M','yes'),('SW1','','SPDT','yes'),('R1','10k','R_Axial','yes')])
        def left(jacks):
            docs=pt.build_module('p1','o/r',[main,board('top.brd',jacks)],c)['docs']
            return {d['document']:d['why'] for d in docs if d['used']=='no'}
        panel=[('J1','','S_JACK','no'),('J2','','S_JACK','no'),('SW1','x','S_SW','yes')]
        self.assertEqual(left(panel),{'top.brd':'front panel drawn a second time'})
        self.assertEqual(left([(r,v,f,'yes') for r,v,f,_ in panel]),{})                 # an expander with jacks of its own
        self.assertEqual(left(panel+[('J9','','S_JACK','no')]),{})                       # a jack that no other board has
        self.assertEqual(left(panel+[('R1','22k','R_Axial','no')]),{})                   # not only panel hardware

    def test_same_bom_in_two_files(self):
        c=pt.Classifier()
        def bom(name,rows):
            base=dict.fromkeys(pt.DETAIL+['references','quantity'],'')
            return (dict(document=name,kind='BOM',status='readable',fingerprint=name,new='no',files=[]),
                    [dict(base,references=r,value=v,footprint=f,quantity=q) for r,v,f,q in rows])
        def used(*boms):
            return {d['document']:d['used'] for d in pt.build_module('p1','o/r',boms,c)['docs']}
        full=[(f'R{i}','10k','','') for i in range(1,21)]+[('C1','100n','','')]
        self.assertEqual(used(bom('all.csv',full),bom('factory.csv',[('R1','10K','0603',''),('R2','10k','0603','')])),
                         {'all.csv':'yes','factory.csv':'completes'})
        self.assertEqual(used(bom('all.csv',full),bom('b.csv',[('R1','22k','','')])),{'all.csv':'yes','b.csv':'yes'})
        # Without references, a BOM is never a copy. Equally many: not a PDF, then the one that says more about soldering.
        self.assertEqual(used(bom('all.csv',full),bom('b.csv',[('','10k','','20')])),{'all.csv':'yes','b.csv':'yes'})
        self.assertEqual(used(bom('a.pdf',full),bom('b.csv',full)),{'a.pdf':'completes','b.csv':'yes'})
        self.assertEqual(used(bom('a.csv',full),bom('b.csv',[(r,v,'0603',q) for r,v,_,q in full])),{'a.csv':'completes','b.csv':'yes'})
        # A copy of a copy doesn't count as larger; it is compared with the BOMs that were kept.
        self.assertEqual(set(used(bom('a.csv',full),bom('b.csv',full[:10]),bom('c.csv',full[:3])).values()),{'yes','completes'})

    def test_version_comparison(self):
        first=patterns.version('A/REV 2.0/main-v1b.kicad_pcb')
        second=patterns.version('a/rev2/main_v1a.kicad_pcb')
        self.assertEqual(first[0],second[0])
        self.assertGreater(first[1],second[1])
        self.assertEqual(patterns.version('board_v1.0.brd'),patterns.version('board_v1.brd'))
        self.assertEqual(patterns.version('board_v1.0.brd')[0],patterns.version('board.brd')[0])
        self.assertEqual(patterns.backup_key('X/_autosave-main_v3.kicad_pcb-bak'),'main.kicad_pcb')

    def test_earlier_decision_and_currency(self):
        group=[doc('b',fingerprint='same'),doc('a',fingerprint='same',new='yes'),
               doc('z',fingerprint='same',status='missing')]
        pt.select_documents(group)
        self.assertEqual([d['document'] for d in group if d['used']=='yes'],['b'])
        group[0]['out_of_date']='yes'
        pt.select_documents(group)
        self.assertEqual([d['document'] for d in group if d['used']=='yes'],['a'])

    def test_obsolete_across_folders(self):
        group=[doc('v1/a',fingerprint='x'),doc('v2/a',fingerprint='y'),
               doc('release/b',fingerprint='x')]
        pt.select_documents(group)
        self.assertEqual(group[2]['why'],'copy of old version')

    def test_gerber_names(self):
        self.assertEqual(patterns.name_reason('PANEL/GERBERS/','gerbers'),'front panel')
        self.assertFalse(patterns.name_reason('board-panelised.zip','gerbers'))
        self.assertFalse(patterns.name_reason('panel/board/gerbers/','gerbers'))
        self.assertTrue(patterns.name_reason('x.zip','gerbers',['x.zip!face-plate.gts','x.zip!face_plate.drl']))
        self.assertFalse(patterns.name_reason('stencil.sch','schematic'))

    def test_board_threshold_and_multiplicity(self):
        a=[('r'+str(i),'A:R','') for i in range(10)]
        b=[(r,'B:R','' if i<5 else '1k') for i,(r,*_) in enumerate(a[:-1])]
        self.assertTrue(patterns.contained(patterns.board_signature(a),patterns.board_signature(b)))
        b[-1]=b[0]
        self.assertFalse(patterns.contained(patterns.board_signature(a),patterns.board_signature(b)))

    def test_assignment_tie_and_half(self):
        self.assertFalse(patterns.placement_choice({'a':2,'b':2},3)[0])
        self.assertFalse(patterns.placement_choice({'a':2},4)[0])
        self.assertEqual(patterns.placement_choice({'a':3},4)[0],'a')
        self.assertEqual(pt.placement_matches([('r1','','10k'),('r1','','')],
                                             [('r1','',''),('r1','','10k'),('r1','','10k')]),2)

    def test_smd_flag_and_mounting(self):
        c=pt.Classifier()
        self.assertEqual(c.identify(dict(footprint='SMD:unknown',mounting='THT'),'U14R')[:2],('other','THT'))
        self.assertEqual(c.identify(dict(footprint='C120641'),'R1')[:2],('other','unknown'))
        self.assertEqual(c.identify(dict(footprint='x:207'),'R1')[:2],('other','THT'))
        self.assertEqual(c.identify(dict(footprint='DIP-8',flat_pads='1',drilled_pads='2'),'U1')[:2],
                         ('chip','SMD'))

    def test_grouping_keeps_mismatches(self):
        base=dict.fromkeys(pt.DETAIL,'')
        groups=pt.group_parts('BOM',[dict(base,references=x,quantity=q) for x,q in
                               [('R1-R2','3'),('R3-R4','1'),('R5','1'),('R5','1')]],pt.Classifier())
        self.assertEqual(len(groups),3)
        self.assertEqual(json.loads(groups[2]['references']),['R5','R5'])
        self.assertEqual([r['quantity'] for r in groups[:2]],['3','1'])


class Decisions(unittest.TestCase):
    def setUp(self):
        self.b=doc()
        self.s=doc('main.sch','schematic')
        self.p=doc('top.pos','placement file',placement_board=self.b['document'])
        self.t=doc('list.csv','BOM')
        self.layer=doc('fab.zip','gerbers',gerbers='no flat pads, but holes for components')

    def answer(self,docs,rows):
        return decide(docs,rows)['answer']['value']['answer']

    def test_missing_and_unreadable(self):
        rows=[part(self.b),part(self.t,soldered='THT'),part(self.t,'Q1',component_kind='transistor',soldered='THT')]
        self.assertEqual(self.answer([self.b,self.t,doc('bad',status='unreadable')],rows),'THT')
        self.assertEqual(self.answer([self.b,self.t,doc('bad',status='missing')],rows),'')
        self.assertEqual(self.answer([self.b,self.t,doc('bad','unknown',status='missing')],rows),'SMD')
        self.assertEqual(self.answer([self.b,doc('bad','schematic',status='missing')],rows),'SMD')
        self.assertEqual(self.answer([self.b,self.s],[part(self.b,soldered='unknown'),part(self.s)]),'SMD')
        self.assertEqual(self.answer([self.b,self.s],[part(self.b,soldered='unknown'),part(self.s,value='22k')]),'')

    def test_documents_that_filled_a_gap(self):
        rows=[part(self.t,soldered='unknown'),part(self.s)]
        value=decide([self.t,self.s],rows)['answer']['value']
        self.assertEqual((value['answer'],value['source'],value['documents']),('SMD','BOM','list.csv | main.sch'))
        value=decide([self.t,self.s],[part(self.t),part(self.s)])['answer']['value']
        self.assertEqual(value['documents'],'list.csv')

    def test_gerber_before_panels(self):
        rows=[part(self.b,component_kind='panel hardware')]
        self.assertEqual(self.answer([self.b,self.layer],rows),'THT')
        other=doc('other.zip','gerbers',gerbers='unknown')
        self.assertEqual(self.answer([self.b,self.layer,other],rows),'SMD')
        self.assertEqual(self.answer([self.b,self.layer,doc('x.sch','schematic',status='missing')],rows),'')

    def test_probably_tht(self):
        names=lambda *n:' '.join(f'R{i}' for i in range(*n))
        for kind in ('BOM','schematic'):
            source=doc('list',kind)
            rows=[part(source,names(1,11),soldered='THT'),part(source,'U1',component_kind='chip',soldered='unknown')]
            def result(docs,rows):
                return decide(docs,rows)['answer']['value']
            got=result([source],rows)
            self.assertEqual((got['answer'],got['reason']),('',f"probably THT: the {kind} names only THT parts, but doesn't say it for all, and nothing confirms it"))
            self.assertEqual((got['tht'],got['unclear']),(10,1))
            # Gerbers are a proof. With too few THT parts, or with an SMD part, the reason stays as it was.
            got=result([source,self.layer],rows)
            self.assertEqual((got['answer'],got['source'],got['tht'],got['unclear']),('THT',kind+' | gerbers',11,0))
            for others in ([part(source,names(1,10),soldered='THT')],[rows[0],part(source,'C1')]):
                self.assertNotIn('probably',result([source],others+rows[1:])['reason'])

    def test_gerbers_settle_open_answers(self):
        rows=[part(self.t,soldered='THT'),part(self.t,'C9',soldered='unknown')]
        self.assertEqual(self.answer([self.t],rows),'')
        result=decide([self.t,self.layer],rows)['answer']['value']
        self.assertEqual((result['answer'],result['source'],result['reason']),('THT','BOM | gerbers',''))
        self.assertIn(self.layer['document'],result['documents'])
        # The gerbers have to cover every board, and nothing may be missing or unreadable.
        second=doc('list2.csv','BOM')
        two=rows+[part(second,'R7',soldered='THT')]
        self.assertEqual(self.answer([self.t,second,self.layer],two),'')
        more=doc('fab2.zip','gerbers',gerbers='no flat pads, but holes for components')
        self.assertEqual(self.answer([self.t,second,self.layer,more],two),'THT')
        for other in (doc('x.zip','gerbers',gerbers='at least one flat pad'),doc('x.zip','gerbers',gerbers='unknown'),
                      doc('x.sch','schematic',status='missing'),doc('x.sch','schematic',status='unreadable')):
            self.assertEqual(self.answer([self.t,self.layer,other],rows),'')
        self.assertEqual(self.answer([self.t,self.layer],[part(self.t),part(self.t,'C9',soldered='unknown')]),'SMD')

    def test_marks_meant_for_the_factory(self):
        jack=part(self.b,'J1',component_kind='panel hardware',soldered='THT',marks='not in BOM')
        smd=part(self.b)
        chip=part(self.b,'U1',component_kind='chip',soldered='THT',marks='not in BOM')
        self.assertEqual(self.answer([self.b],[smd,jack]),'SMD')
        self.assertEqual(self.answer([self.b],[smd,chip]),'')
        self.assertEqual(self.answer([self.b],[smd,jack,chip]),'both')
        # Another mark, or a mark in another document, says nothing.
        self.assertEqual(self.answer([self.b],[smd,jack,dict(chip,marks='not fitted')]),'')
        other=doc('second.kicad_pcb')
        self.assertEqual(self.answer([self.b,other],[smd,chip,dict(jack,document=other['document'])]),'')
        listed=[(r['references'],r['last']) for r in results.listed([smd,jack,chip,dict(smd,marks='not in BOM'),dict(smd,marks='not fitted')])]
        self.assertEqual(listed,[('["R1"]',False),('["J1"]',False),('["U1"]',False),('["R1"]',True)])

    def test_connector_with_the_letter_of_a_chip(self):
        smd=part(self.b)
        unknown=dict(soldered='unknown',chip_reference='yes')
        self.assertEqual(self.answer([self.b],[smd,part(self.b,'U2',component_kind='panel hardware',**unknown)]),'SMD')
        self.assertEqual(self.answer([self.b],[smd,part(self.b,'U2',component_kind='chip',**unknown)]),'')

    def test_unknown_and_optional(self):
        a=part(self.b,component_kind='unknown')
        self.assertEqual(solder.conclusions([a])[0],'SMD')
        a['known_package']='no'
        self.assertEqual(solder.conclusions([a])[0],'SMD')          # what is SMD has to be soldered
        self.assertEqual(solder.conclusions([dict(a,soldered='THT')])[0],'')
        self.assertEqual(solder.conclusions([part(self.b,marks='board only')])[0],'')
        self.assertEqual(solder.conclusions([part(self.b,marks='not in placement file')])[0],'SMD')

    def test_shared_minimum(self):
        self.b['modules']='p1 | p2'
        self.assertEqual(self.answer([self.b],[part(self.b),part(self.b,'J1',soldered='THT',
                         component_kind='panel hardware')]),'SMD')
        self.assertEqual(self.answer([self.b],[part(self.b),part(self.b,'R2',soldered='THT')]),'')

    def test_same_hardware_leaves_nothing_open(self):
        self.b['modules']='p1 | p2'
        rows=[part(self.b),part(self.b,'U1',soldered='THT',component_kind='chip')]
        self.assertEqual(self.answer([self.b],rows),'')
        self.b['same_hardware']='yes'
        self.assertEqual(self.answer([self.b],rows),'both')

    def test_repeated_names(self):
        one=part(self.t,'R1 R2 R3 R4 R5',soldered='THT')
        two=part(doc('more.csv','BOM'),'R1',soldered='THT')
        smd=part(self.t,'L1')
        self.assertEqual(solder.conclusions([smd,one,two])[0],'')
        two['document']=one['document']
        self.assertEqual(solder.conclusions([smd,one,two])[0],'both')
        two['document']='other'
        two['value']='5K'
        self.assertEqual(solder.conclusions([smd,one,two])[0],'both')

    def test_quantity_and_duplicate_interact(self):
        rows=[part(self.t,'R1 R2 R3 R4 R5 R6',quantity='5',soldered='THT'),
              part(doc('x','BOM'),'R1',soldered='THT'),part(self.t,'C1')]
        self.assertEqual(solder.conclusions(rows)[0],'')
        rows[0]['quantity']='7'
        self.assertEqual(solder.conclusions(rows)[0],'both')

    def test_all_parts_of_the_board_count(self):
        rows=[part(self.b,'R1 R2 R3'),part(self.p,'R1'),part(self.t,'r1',value='10 K',lcsc='C1')]
        d=decide([self.b,self.t,self.p],rows)['grade/main.kicad_pcb']['value']
        g=d['grade']
        self.assertEqual((g['smd'],g['identified'],g['lcsc'],g['grade']),(3,1,1,'cpl-ready'))
        self.assertEqual((g['lacking'],g['remarks']),('','R2, R3: no number'))
        self.assertEqual(g['contradictions'],'R2, R3: not in the placement file')
        self.assertEqual([(l['references'],l['position'],l['numbers'],l['contradictions']) for l in d['lines']],
                         [('["R1"]','board','lcsc C1 [list.csv]',''),('["R2","R3"]','board','','not in the placement file')])
        # A placement file of another board says nothing about this one.
        self.p['placement_board']='other'
        g=decide([self.b,self.t,self.p],rows)['grade/main.kicad_pcb']['value']['grade']
        self.assertEqual((g['grade'],g['contradictions']),('cpl-ready',''))

    def test_what_each_document_says(self):
        back=doc('back.pos','placement file',placement_board=self.b['document'])
        rows=[part(self.b,'R1 R2',side='top',value='1R'),part(self.b,'C4',side='bottom',value='100n',marks='not fitted'),
              part(self.p,'R1',side='T',value='10R'),part(back,'R1',value='10R'),part(self.p,'R2',side='Top',value='1R'),
              part(self.p,'C4',side='B',value='100n'),part(self.p,'C9',value='1u'),part(self.p,'F1',component_kind='not a component',soldered=''),part(self.p,'Designator',component_kind='unknown'),
              part(self.t,'R1',value='10R'),part(self.t,'R2',value='1R',lcsc='C2'),part(self.s,'R2',value='1R',lcsc='C2'),part(self.t,'R7 R8',value='1k'),part(self.t,'K1',component_kind='accessory')]
        made=decide([self.b,self.p,back,self.t,self.s],rows)
        self.assertEqual(made['grade/main.kicad_pcb']['value']['grade']['contradictions'],
                         'R1: another value · 1R on the board · 10R in top.pos | back.pos; C4: another mark · not fitted on the board · none in top.pos; C9: not on the board · top.pos')
        lines={l['references']:l for l in made['grade/main.kicad_pcb']['value']['lines']}
        self.assertEqual(lines['["R2"]']['numbers'],'lcsc C2 [list.csv | main.sch]')
        self.assertEqual((lines['["C4"]']['counts'],lines['["C9"]']['counts']),('no','no'))
        only=made['only in BOM']['value']
        self.assertEqual([(l['references'],l['board'],l['counts'],l['contradictions']) for l in only],[('["R7","R8"]','','no','not on the board [list.csv]')])
        # Nobody knows this if a board can't be read, or if the BOM is for other modules too.
        self.assertEqual(decide([self.b,self.t,doc('x.brd',status='unreadable')],rows)['only in BOM']['value'],[])
        self.t['modules']='p1 | p2'
        self.assertEqual(decide([self.b,self.t],rows)['only in BOM']['value'],[])

    def test_position_from_a_placement_file(self):
        def result(*placed):
            d=decide([self.b,self.p],[part(self.b,'Q1 Q1',value='J112',side='top',lcsc='C1'),*placed])['grade/main.kicad_pcb']['value']
            return d['grade']['grade'],d['lines'][0]['position']
        self.assertEqual(result(),('needs-cleanup','same reference twice'))
        self.assertEqual(result(part(self.p,'Q1',value='J112')),('needs-cleanup','same reference twice'))
        self.assertEqual(result(part(self.p,'Q1 Q1',value='J112')),('cpl-ready','top.pos'))
        self.assertEqual(result(part(self.p,'Q1 Q1',value='J112',side='bottom')),('needs-cleanup','same reference twice'))

    def test_a_missing_mark_or_number_never_lowers_the_grade(self):
        def result(board,*placed):
            d=decide([board,self.p],[part(board,'Q1',value='J112',mounting=''),*placed])['grade/'+board['document']]['value']
            return d['grade']['grade'],d['grade']['lacking'],d['grade']['remarks'],d['lines'][0]['position']
        said=('cpl-ready','','Q1: not marked as SMD; Q1: no number','board')
        self.assertEqual(result(self.b),said)
        self.assertEqual(result(self.b,part(self.p,'Q1',value='J112')),said)
        # Only KiCad has this mark.
        self.assertEqual(result(doc('main.brd'))[2],'Q1: no number')

    def test_cleanup_and_exclusions(self):
        for bad in (part(self.b,'R*'),part(self.b,'?'),part(self.b,''),part(self.b,'R1 R1')):
            d=decide([self.b],[bad])['grade/main.kicad_pcb']['value']['grade']
            self.assertEqual(d['grade'],'needs-cleanup')
        for flag in ('not in BOM','not fitted','not in placement file'):
            d=decide([self.b],[part(self.b,marks=flag)])['grade/main.kicad_pcb']['value']['grade']
            self.assertEqual(d['grade'],'no-smd')

    def test_jacks_only_and_cross_board_numbers(self):
        second=doc('b.kicad_pcb')
        rows=[part(self.b),part(self.p,'J1'),part(self.b,'J1',soldered='THT'),part(second,lcsc='C9')]
        result=decide([self.b,self.p,second],rows)
        self.assertEqual(result['grade/main.kicad_pcb']['value']['grade']['grade'],'cpl-ready')
        self.assertEqual([result['grade/'+b]['value']['grade']['identified'] for b in ('main.kicad_pcb','b.kicad_pcb')],[0,1])

    def test_generated_warnings_and_order(self):
        rows=[part(self.b,'C2',marks='not fitted'),part(self.b,'C3',marks='not in BOM'),
              part(self.b,'C1',marks='board only'),part(self.s,'C4')]
        made=decide([self.b,self.s],rows)['boms']['value']['files']
        self.assertEqual(len(made),2)
        board=next(v for k,v in made.items() if 'board-' in k)
        self.assertEqual([r['references'] for r in board],['C1','C2'])
        self.assertIn('C2',board[0]['missing_in_schematics'])
        self.assertNotIn('C1',board[0]['missing_in_schematics'])
        self.assertIn('C4',board[0]['missing_on_boards'])
        # A maker's BOM only replaces it if it names at least half of the components.
        self.assertFalse(decide([self.b,self.t],rows+[part(self.t,'C1 C2')])['boms']['value']['files'])
        self.assertFalse(decide([self.b,self.t],rows+[part(self.t,'',count='2',quantity='2')])['boms']['value']['files'])
        self.assertTrue(decide([self.b,self.t],rows+[part(self.t,'C1')])['boms']['value']['files'])
        self.assertTrue(decide([self.b,self.t],rows+[part(self.t,'C1 C2',component_kind='accessory')])['boms']['value']['files'])

    def test_grade_of_footprints_for_both_types(self):
        both=part(self.b,'R1',soldered='SMD or THT')
        def grade(*rows):
            r=decide([self.b],list(rows))['grade/'+self.b['document']]['value']['grade']
            return r['grade'],r['smd']
        self.assertEqual(grade(both),('no-smd',0))
        self.assertEqual(grade(both,part(self.b,'C1'))[1],2)

    def test_numbers_under_general_names(self):
        def identified(row,**other):
            rows=[part(self.b,'U1',value='TL072',footprint='lib:SOIC-8'),part(row,'U1',lcsc='C7',**other)]
            return decide([self.b,row],rows)['grade/main.kicad_pcb']['value']['grade']['identified']
        self.assertEqual(identified(self.t,value='TL072CDT',footprint='SOIC8'),1)
        self.assertEqual(identified(self.t,value='TL072CDT',footprint='TSSOP-8'),0)
        self.assertEqual(identified(self.t,value='LM358',footprint='SOIC-8'),0)
        same=lambda a,b: grades.same_part(('C1',a,'C_0805'),('C1',b,'C_0805'))
        self.assertEqual([same(*v) for v in (('220pF','220pF NP0'),('220pF','ceramic'),('10k','10k5 1%'),('4001','CD4001'),('0','10'),('D','1N4148'),('LM393','LM3930'),('','TL072'))],
                         [True,False,False,True,False,True,False,True])

    def test_grade_without_a_board(self):
        rows=[part(self.p,'R1',soldered='unknown'),part(self.p,'C1',value='1u'),part(self.p,'J1',component_kind='panel hardware',soldered='unknown'),
              part(self.p,'D1',value='1N4148',soldered='unknown'),part(self.t,'D1',value='1N4148',soldered='THT'),part(self.t,'R1',lcsc='C1',soldered='unknown')]
        def grade(*docs,used=rows):
            made=decide(list(docs),used)
            return [tuple(v['value']['grade'].get(f) for f in ('grade','smd','unclear','identified','reason')) for k,v in made.items() if k.startswith('grade/')]
        self.assertEqual(grade(self.p,self.t),[('cpl-ready',1,1,1,None)])
        self.b['status']='unreadable'
        self.assertEqual(grade(self.b,self.p,self.t),[('cpl-ready',1,1,1,None)])
        self.assertEqual(grade(self.p,used=rows[2:3]),[('no-smd',0,0,0,None)])
        self.assertEqual(grade(self.p,self.t,used=[rows[0],rows[5]]),[(None,0,1,1,'nothing says whether the components are SMD')])
        self.assertEqual(grade(self.p,self.t,used=[rows[0],dict(rows[1],lcsc='C2'),rows[5]]),[('cpl-ready',1,1,2,None)])
        # The same reference in two files stands for two components.
        back=doc('bottom.pos','placement file')
        self.assertEqual(grade(self.p,back,used=[part(self.p,'R1'),part(back,'R1')]),[('cpl-ready',2,0,0,None)])
        # Without a placement file either, the lists of parts have to say which SMD components there are.
        self.assertEqual(grade(self.b,self.t),[(None,None,None,None,'unreadable')])
        self.assertEqual(grade(self.t,used=[part(self.t,'R1',soldered='THT')]),[(None,None,None,None,'not available')])
        self.assertEqual(grade(self.t,used=[part(self.t,'R1',soldered='unknown')]),[(None,0,1,None,'nothing says whether the components are SMD')])
        self.assertEqual(grade(self.t,used=[part(self.t,'R1'),part(self.t,'R2',soldered='unknown')]),[('',1,1,0,grades.NOT_ENOUGH)])
        self.assertEqual(grade(self.t,used=[part(self.t,'R1',lcsc='C1'),part(self.t,'J1',soldered='THT')]),[('parts-identified',1,0,1,None)])

    def test_grade_from_lists_of_parts(self):
        def grade(*rows,docs=None):
            made=decide(docs or [self.t,self.s],list(rows))
            return [(v['value']['grade'].get('board',''),v['value']['grade'].get('grade',''),v['value']['grade'].get('lacking','')) for k,v in made.items() if k.startswith('grade/')]
        self.b['status']='unreadable'
        # An unreadable board doesn't matter if the BOM says everything. Otherwise, the board keeps its line.
        self.assertEqual(grade(part(self.t),docs=[self.b,self.t]),[('','parts-identified','')])
        self.assertEqual(grade(part(self.t,value='',footprint='R_0805'),docs=[self.b,self.t]),[(self.b['document'],'','R1: no value')])
        # A missing board can have parts that no list names.
        self.b['status']='missing'
        self.assertEqual(grade(part(self.t),docs=[self.b,self.t]),[(self.b['document'],'','')])
        # The schematic completes the BOM.
        self.assertEqual(grade(part(self.t,'U1',value=''),part(self.s,'U1',value='TL072')),[('','parts-identified','')])
        # A list for several modules can name the parts of another one.
        shared=dict(self.t,modules='p1 | p2')
        self.assertEqual(grade(part(shared),docs=[shared]),[('','','')])
        self.assertEqual(grade(part(shared),docs=[dict(shared,same_hardware='yes')]),[('','parts-identified','')])

    def test_generated_missing_rules(self):
        self.s['status']='missing'
        self.assertTrue(decide([self.b,self.s],[part(self.b)])['boms']['value']['files'])
        self.b['status']='missing'
        self.s['status']='readable'
        self.assertFalse(decide([self.b,self.s],[part(self.s)])['boms']['value']['files'])

    def test_stale_and_reuse(self):
        self.b.update(previous='yes',out_of_date='yes')
        docs=[self.b,self.t]
        initial=decide(docs,[part(self.b),part(self.t)])
        changed=decide(docs,[part(self.b),part(self.t,part_number='xyz')],initial)
        self.assertIs(initial['answer'],changed['answer'])
        self.assertIs(initial['boms'],changed['boms'])
        self.assertEqual(initial['answer']['value']['out_of_date'],'main.kicad_pcb')
        self.assertEqual(changed['grade/main.kicad_pcb']['value']['grade']['identified'],1)
