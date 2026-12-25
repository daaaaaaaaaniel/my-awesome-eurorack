"""Invented examples only. Run with python3 -m unittest discover -s data/components/tests."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import common
import designs
import ibom
import gerbers
import kicad
import parts_table as pt
import patterns
import tables


class Readers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words = common.Words()

    def setUp(self):
        self.out = common.Reading(self.words)

    def plan(self, text, name='BOM.csv'):
        if isinstance(text,str):
            text = text.encode()
        return tables.inspect_tables(text,name,name.split('.')[-1],self.words,[])

    def read(self,text,name='BOM.csv',kind='BOM'):
        plans, warning = self.plan(text,name)
        tables.extract_tables(plans[kind],kind,self.out)
        return self.out.rows

    def test_reference_rule(self):
        self.assertEqual(patterns.references('P_ATN1 - P_ATN3; U21A* [D2] (see C9)'),
                         ['P_ATN1','P_ATN2','P_ATN3','U21A'])
        self.assertEqual(patterns.references('R1-4'),[])
        self.assertEqual(patterns.references('R1001, R01'),['R1001','R01'])
        self.assertEqual(patterns.references('R01-R03'),['R01','R02','R03'])
        self.assertEqual(patterns.references('OUT UP-DN',2),['OUT','UP-DN'])
        with self.assertRaises(common.Problem):
            patterns.references("A1-A999999999")

    def test_unclear_headings(self):
        keys=lambda *table: tables.analyse(list(table[0]),[list(r) for r in table[1:]],self.words)['keys']
        # The cells count first, then the usual meaning, but only if no other column has it. The left one counts.
        self.assertEqual(keys(('Part','Value'),('R1','10k'),('C1','10n')),['reference','value'])
        self.assertEqual(keys(('Qty','Part'),('2','red knob'),('4','screw')),['quantity','description'])
        self.assertEqual(keys(('Reference','Description','Part'),('U1','an op amp','see text'),('D1','a diode','see text')),
                         ['reference','description',None])
        self.assertEqual(keys(('Reference','Component','Type'),('U1','op amp','quad'),('D1','diode','fast one')),
                         ['reference','description',None])

    def test_rows_with_only_a_quantity(self):
        self.assertEqual(self.bom('Reference,Value,Qty\nR1,10k,1\nKnobs,,\n,,24\n,screw,4\n','csv'),[('R1','1',''),('','4','Knobs')])

    def test_words_in_cells(self):
        w=self.words
        self.assertEqual([w.left_out(v) for v in ('10k DNP','2u2 [D.N.P.]','DNP','10k','DNP1','470nF or omit','(do not fit) 1k')],
                         [True,True,True,False,False,False,True])
        self.assertEqual((w.cell('D.N.P.'),w.cell('(dnf)'),w.cell('10k DNP'),w.cell('(1)')),('not fitted','not fitted','',''))
        self.assertEqual([w.mounting(v) for v in ('SMT','Thru-hole','SMD (1608)','through hole','SMD parts','','10k')],
                         ['SMD','THT','SMD','THT','','',''])

    def test_cells_that_only_say_smd(self):
        # In an unknown column, such a cell counts for its row. Under a known heading, it doesn't.
        self.read('Reference,Value,,Manufacturer\nR1,10k,SMD,THT\nR2,22k,see the text,THT\nR3,1k,Thru-hole,x\n')
        self.assertEqual([r.get('mounting','') for r in self.out.rows],['SMD','','THT'])

    def test_kicad_expressions(self):
        tree = lambda text: kicad.tree(text,'kicad_pcb')
        self.assertEqual(tree('(kicad_pcb (at 1 2) (a "b (c) \\" d" e) (zone (pts (xy 1 2)\n (xy 3 4)) (x 1)))'),
                         ['kicad_pcb',['at','1','2'],['a','b (c) " d','e'],['zone',['pts'],['x','1']]])
        for bad in ('(kicad_pcb "a)','(kicad_pcb ())','(kicad_pcb (a)','(kicad_pcb) x','(other)'):
            with self.assertRaises(common.Problem):
                tree(bad)

    def bom(self,text,ext,pdf=False):
        """(reference, quantity, title) of each saved row."""
        words=common.Words()
        data=text.encode()
        if pdf:
            with patch.object(tables,'pdf_text',lambda data:data.decode()):
                plan=tables.inspect_tables(data,'x/BOM.pdf','pdf',words,[])[0]['BOM']
        else:
            plan=tables.inspect_tables(data,'x/BOM.'+ext,ext,words,[])[0]['BOM']
        out=common.Reading(words)
        tables.extract_tables(plan,'BOM',out)
        return [(r.get('references',''),r.get('quantity',''),r.get('title','')) for r in out.rows]

    def connected(self,read):
        out=common.Reading(self.words)
        read(out)
        return [r.get('connected') for r in out.finish()['rows']]

    def test_connected(self):
        def board(*nets):
            return ('(kicad_pcb '+' '.join('(footprint "A" (property "Reference" "R%d") (pad "1" smd rect (layers "F.Cu") %s)'
                    ' (pad "2" smd rect (layers "F.Cu")))'%(i,n) for i,n in enumerate(nets))+')').encode()
        self.assertEqual(self.connected(lambda o:kicad.board(board('(net 3 "GND")','(net 0 "")','','(net "GND")'),o)),
                         ['yes','no','no','yes'])
        self.assertEqual(self.connected(lambda o:kicad.board(board('(net 0 "")',''),o)),[None,None])
        eagle=b'''<eagle><drawing><board><libraries/><elements><element name="R1" library="l" package="P"/>
            <element name="R2" library="l" package="P"/></elements><signals><signal name="GND">
            <contactref element="R1" pad="1"/></signal></signals></board></drawing></eagle>'''
        self.assertEqual(self.connected(lambda o:designs.eagle(eagle,'board',o)),['yes','no'])
        def lib(ref,net):
            pads=['~'.join(['PAD','RECT','0','0','1','1','1',n,str(i),'0']) for i,n in enumerate((net,''))]
            return '#@$'.join(['~'.join(['LIB','0','0','package'+chr(96)+'R','0','','','1']),'~'.join(['TEXT','P']+['']*8+[ref])]+pads)
        data=json.dumps(dict(head={'docType':'3'},shape=[lib('R1','GND'),lib('R2','')])).encode()
        self.assertEqual(self.connected(lambda o:designs.easyeda(data,'board',o)),['yes','no'])
        data=dict(footprints=[dict(ref=r,layer='F',pads=[dict({'type':'smd'},**n)]) for r,n in (('R1',{'net':'GND'}),('R2',{}))],bom={})
        self.assertEqual(self.connected(lambda o:ibom.read(('var pcbdata = '+json.dumps(data)+';').encode(),o)),['yes',None])

    def test_titles(self):
        text='SMT parts,,\nRef,Qty,Value\nR1,1,10k\nResistors THT,,\nR2,1,22k\nR3,1,33k\n'
        self.assertEqual(self.bom(text,'csv'),[('R1','1','SMT parts'),('R2','1','Resistors THT'),('R3','1','Resistors THT')])
        text='# Kit\n## Resistors 0603\n\nSome text\n| Ref | Value |\n|---|---|\n| R1 | 10k |\n\n**SMT caps:**\n\n| Ref | Value |\n|---|---|\n| C1 | 1u |\n'
        self.assertEqual([r[2] for r in self.bom(text,'md')],['Resistors 0603','SMT caps'])
        # In a PDF, the rest of a long cell looks like a title. It ends the title above it, but says nothing.
        text='SMT parts\nRef    Qty    Value\nR1     1      10k\n              thick film 0805\nR2     1      22k\n'
        self.assertEqual([r[2] for r in self.bom(text,'pdf',True)],['SMT parts',''])

    def test_tables_of_pins(self):
        words=common.Words()
        pins='Ref,Text\nPB0,\nPB1,\nPC4,clock\n'
        bom='Ref,Value\nR1,10k\nR2,22k\n'
        def kinds(text,name,ext='csv'):
            return tables.inspect_tables(text.encode(),name,ext,words,[])
        found,reason=kinds(pins,'pins.csv')
        self.assertEqual(found,{})
        self.assertIn('only references: 1',reason)
        self.assertIn('BOM',kinds(pins,'x BOM.csv')[0])
        md=''.join('|'+'|\n|'.join(s.replace(',','|') for s in x.strip().split('\n'))+'|\n\n' for x in (pins,bom))
        plan=kinds(md,'README.md','md')[0]['BOM']
        self.assertEqual((len(plan['tables']),plan['bare']),(1,['1']))

    def test_quantities_beside_values(self):
        plan=tables.inspect_tables(b'Ref,Value\n"C1, C5, C7",3 100nf\n"R1, R2",2 10k\nU1,1 TL072\n','x.csv','csv',common.Words(),[])[0]['BOM']
        table=plan['tables'][0]
        self.assertEqual(table['keys'],['reference','value','quantity'])
        self.assertEqual([r[1:] for r in table['rows']],[['100nf','3'],['10k','2'],['TL072','1']])

        # A row whose reference is in another column says nothing against it.
        self.assertEqual(patterns.split_quantities([3,2,0,0],['3 100n','2 10k','1 2u2','x']),[('3','100n'),('2','10k'),('1','2u2'),('','x')])

    def test_references_behind_the_number_of_the_row(self):
        words=common.Words()
        def refs(*rows):
            table=dict(names=['Id','Designator','Part'],keys=[None,'reference','value'],rows=[list(r) for r in rows])
            return [r[:2] for r in tables.with_references(table,words)['rows']]
        self.assertEqual(refs(('7 C13','','2u2'),('2 D1, D2','','1N4148'),('8','R1','10k')),[['','C13'],['','D1, D2'],['8','R1']])
        self.assertEqual(refs(('19 AS2164','','')),[['19 AS2164','']])          # the name of a part
        self.assertEqual(refs(('7 C13','','8 C14')),[['7 C13','']])              # two cells look like it

    def test_schematic_pdf_is_no_bom(self):
        self.assertEqual(tables.inspect_tables(b'','a/My Schematic.pdf','pdf',None,[])[0],{})
        self.assertFalse(patterns.schematic_name('schematics/list.pdf'))
        self.assertFalse(patterns.schematic_name('Schematic and BOM.pdf'))

    def test_name_says_tht(self):
        self.assertTrue(pt.name_says_tht('o/r/hardware/through-hole/list.md'))
        self.assertTrue(pt.name_says_tht('o/r/BOM_THT.xlsx'))
        self.assertFalse(pt.name_says_tht('o/rtht/through/hole.csv'.replace('through/','')))
        c=pt.Classifier()
        self.assertEqual(c.identify(dict(value='10k'),'R1',True)[:2],('other','THT'))
        self.assertEqual(c.identify(dict(value='10k',footprint='R_0805'),'R1',True)[:2],('other','SMD'))

    def test_outright_words(self):
        c=pt.Classifier()
        self.assertEqual(c.outright,{'smd','smt','surface mount','tht','pth','th','through hole','thru hole'})
        # '2 54 mm' only suggests THT, so the name of the library counts more.
        self.assertEqual(c.identify(dict(footprint='Strip_SMD:Strip_P2.54mm'),'J1')[1],'SMD')

    def test_references_over_several_rows(self):
        text='Parts,Qty,Value\n"R3,5,",,\n"7,9",4,10k\n"C1,C2",2,1u\n"R1,",1,1k\nR2,1,2k\n'
        self.assertEqual([r[:2] for r in self.bom(text,'csv')],[('R3,5, 7,9','4'),('C1,C2','2'),('R1,','1'),('R2','1')])
        self.assertEqual(patterns.references('R3,5,9',3),['R3','R5','R9'])
        self.assertEqual(patterns.references('R3,5,9',4),['R3'])
        self.assertEqual(patterns.references('R3,5,9',searching=True),['R3','R5','R9'])
        self.assertEqual(pt.ref_letters('A:R8'),'R')

    def test_pdf_text_stays_out_of_the_output_folder(self):
        # A deleted file in a folder that the Mac shares can't always be read back.
        used = []
        real = patterns.tempfile.TemporaryFile
        def spy(*a,**k):
            used.append((a,k))
            return real(*a,**k)
        done = patterns.subprocess.CompletedProcess([],0)
        with patch.object(patterns.tempfile,'TemporaryFile',spy), \
             patch.object(patterns.subprocess,'run',return_value=done):
            self.assertEqual(patterns.pdf_text(b'%PDF'),'')
        self.assertEqual(used,[((),{})])

    def test_boundaries(self):
        self.assertFalse(patterns.reference_column(['R1001','R2']))
        self.assertTrue(patterns.reference_column(['R001','R2','why']))
        self.assertTrue(patterns.reference_column(['R1-R9','R1']))
        self.assertFalse(patterns.reference_column(['R1-R8','R1']))
        self.assertFalse(patterns.most(5,10))
        self.assertTrue(patterns.most(6,10))

    def test_quantity_and_unusual_names(self):
        rows = self.read('Designator,Qty,Value\nR1-R4,3,4k7\nC2,1,100 nF\n"OUT,DOWN-TRIG",2,ABC\nC3,1,10nF')
        self.assertIn('4 references',rows[0]['notes'])
        self.assertEqual(rows[2]['references'],'OUT,DOWN-TRIG')
        self.assertNotIn('notes',rows[2])

    def test_columns_without_heading(self):
        rows = self.read('R1;10k;R_0603;1;1%;50V;1/4W\nC2;47nF;C_0805;1;5%;25V;1W\nU1;TL072;DIP-8;1;;;')
        self.assertEqual(rows[2]['value'],'TL072')
        self.assertEqual(rows[0]['power'],'1/4W')
        self.assertEqual(rows[0]['quantity'],'1')
        self.assertEqual(rows[1]['footprint'],'C_0805')
        self.assertEqual(rows[1]['voltage'],'25V')
        self.assertTrue(tables.VALUE.fullmatch('10OHM'))

    def test_known_heading_keeps_chip_values(self):
        rows = self.read('Ref,Value\nU1,TL072\nU2,BC547')
        self.assertEqual(rows[0]['value'],'TL072')

    def test_ambiguous_values(self):
        rows = self.read('R1,1k,2k\nR2,4k,5k')
        self.assertNotIn('value',rows[0])
        self.assertEqual(len(self.out.omitted),2)

    def test_quantity_without_refs_and_placeholders(self):
        rows = self.read('Qty,Value,Manufacturer,MPN,Part-No.\n2,10 k,??,-,ABC-99\n1,1uF,tbd,n/a,unknown')
        self.assertNotIn('part_number',rows[0])
        self.assertNotIn('manufacturer',rows[1])
        self.assertEqual(rows[0]['other_order_number'],'Part-No.: ABC-99')

    def test_whole_cell_and_shop(self):
        rows = self.read('Ref,Value,Vendor,Supplier Part,DNP,Populate,Foo\n'
                         'R1,10k,LCSC,C23456,1,yes,\nR2,10k DNP,Tayda,A-77,0,yes,\n'
                         'R3,10k,,,maybe,,do not fit\nR4,20k,,,,no,')
        self.assertEqual(rows[0]['lcsc'],'C23456')
        self.assertEqual(rows[1]['tayda'],'A-77')
        self.assertEqual([r.get('marks','') for r in rows],['not fitted']*4)      # `10k DNP` too
        self.assertTrue(any('maybe' in s for s in self.out.warnings))

    def test_packages(self):
        for yes in ['DIP-8','SOIC8','R0805','TO-92']:
            self.assertTrue(tables.package(yes,self.words))
        for no in ['805','C120641','my LED','SMD','jack','SOIC 8']:
            self.assertFalse(tables.package(no,self.words))

    def test_utf16_and_windows(self):
        p,w = self.plan('Ref\tValue\nR1\t10k'.encode('utf-16'))
        self.assertIn('BOM',p)
        p,w = self.plan('Ref,Value\nC1,10µF'.encode('cp1252'))
        self.assertIn('1252',w)

    def test_text_layout(self):
        self.assertEqual(patterns.layout('A     B      C\nx            z\nu  y'),
                         [['A','B','C'],['x','','z'],['u y','','']])
        p = self.read('## Unit = mm\n# Ref  Val    PosX  PosY   Rot  Side\nC12    100n   9.0   -4.2   0    top',
                      'top.pos','placement file')
        self.assertEqual((p[0]['references'],p[0]['value'],p[0]['side']),('C12','100n','top'))
        self.assertFalse({'x','y','unit','rotation'} & set(p[0]))
        # A row without a position is left out, and the report says so.
        self.out=common.Reading(self.words)
        self.assertEqual(len(self.read('Ref,Val,PosX,PosY,Side\nC1,1u,1,2,top\nC2,1u,,,top\n','pos.csv','placement file')),1)
        self.assertEqual((self.out.skipped,sorted(self.out.warnings)[-1]),(1,'left out, no position: C2'))

    def test_single_space_before_a_column(self):
        text='\n'.join(['Ref   Value     Package   Rot']+[f'R{i}    {i}k        R_0805    90' for i in range(1,6)]+['C1    Electroly C_0805    0 x'])
        rows=patterns.layout(text,single_spaces=True)
        self.assertEqual(rows[-1],['C1','Electroly','C_0805','0 x'])
        self.assertEqual(patterns.layout(text)[-1],['C1','','Electroly C_0805','0 x'])       # as in a PDF
        self.assertEqual(patterns.layout('A  B  C\nx y  z',single_spaces=True)[1],['x y','','z'])      # too few lines for a column

    def test_maker_notes(self):
        self.read('Reference,Value,Notes\nR1,10k,SMD only\nR2,1k,-\n')
        self.assertEqual([r.get('maker_notes','') for r in self.out.rows],['SMD only',''])
        # Only from BOMs
        self.assertEqual([k for _,k,_ in self.out.custom([('Notes','x'),('MPN','y')])],[None,'part_number'])
        self.out=common.Reading(self.words)
        self.read('Ref,Val,PosX,PosY,Side,Notes\nC1,1u,1,2,top,SMD only\n','pos.csv','placement file')
        self.assertNotIn('maker_notes',self.out.rows[0])

    def test_diy_layout_creator(self):
        def item(name,inside):
            return f'<diylc.{name}>{inside}</diylc.{name}>'
        designs.diylc(('<project><title/><components>'+item('semiconductors.TransistorTO92','<name>Q1</name><value>BC547</value>')+
                       item('passive.Resistor','<name>R1</name><value value="5.6" unit="K"/>')+item('passive.Resistor','<name>R2</name><value value="100.0" unit="K"/>')+
                       item('passive.PotentiometerPanel','<name/><resistance value="1.0" unit="M"/>')+item('semiconductors.LEDSymbol','<name>D4</name>')+
                       item('passive.ResistorSMD','<name>R3</name>')+item('connectivity.TraceCut','<name>Cut1</name>')+item('boards.Breadboard','')+item('boards.VeroBoard','<name>B</name>')+item('tube.TubeSocket','<name>V1</name>')+
                       '</components></project>').encode(),self.out)
        self.assertEqual([(r['references'],r['value'],r['footprint'],r['mounting']) for r in self.out.rows],
                         [('Q1','BC547','Transistor TO92','THT'),('R1','5.6K','Resistor','THT'),('R2','100K','Resistor','THT'),
                          ('','1M','Potentiometer Panel','THT'),('D4','','LED Symbol','THT'),('R3','','Resistor SMD','SMD')])
        self.assertEqual((self.out.info['drawn_on'],sorted(self.out.warnings)),('stripboard',['left out, unknown class diylc.tube.TubeSocket']))
        with self.assertRaises(common.Problem):
            designs.diylc(b'<html/>',self.out)

    def test_references_in_one_line(self):
        for names in (['R1'],[''],['',''],['R1','','R2'],['A,B','R1'],['a\\','b, c',''],['a\\,','\\'],['x\\\\,y'],['',',','']):
            self.assertEqual(common.split_references(common.join_references(names)),names)
        for r in (dict(references='R1',value='10k'),dict(references='R2',value='1k'),dict(references='R1',value='10k')):
            self.out.add(r)
        self.assertEqual([(r['references'],r['quantity'],r['value']) for r in self.out.finish(True)['rows']],
                         [('R1, R1',2,'10k'),('R2',1,'1k')])

    def test_positions_of_words(self):
        def page(*lines,height=10):
            # Each line: pairs of (left end, text). Each letter is 5 points wide.
            return [(x,12*n+(1 if i%2 else 0),x+5*len(t),12*n+height,t) for n,line in enumerate(lines) for i,(x,t) in enumerate(line)]
        # `Film Cap` belongs together. The columns at 100 and 128 almost touch each other.
        rows=[[(0,'Ref'),(100,'Value'),(128,'Package'),(200,'Description')]]
        rows+=[[(0,f'R{i}'),(100,'10000' if i%2 else '10k'),(127.5,'RES40'),(200,'Film'),(222.5,'Cap')] for i in range(1,30)]
        read=patterns.placed_words([page(*rows)])
        self.assertEqual(read[0],['Ref','Value','Package','Description'])
        self.assertEqual(read[5],['R5','10000','RES40','Film Cap'])
        self.assertEqual(patterns.placed_words([]),[])
        xhtml='<page width="1" height="1">\n<word xMin="1.5" yMin="2" xMax="3" yMax="4">A&amp;B</word>\n</page><page a="b"><word xMin="-1" yMin="2" xMax="3" yMax="4">C</word>'
        with patch.object(patterns,'poppler',lambda data,how:xhtml):
            self.assertEqual(list(patterns.pdf_words(b'')),[[(1.5,2.0,3.0,4.0,'A&B')],[(-1.0,2.0,3.0,4.0,'C')]])

    def test_better_of_two_tables(self):
        def read(text,*lines):
            words=[[(x,12*n,x+5*len(t),12*n+10,t) for n,line in enumerate(lines) for x,t in line]]
            with patch.object(tables,'pdf_text',lambda data:text), patch.object(tables,'pdf_words',lambda data:words):
                plans,_=tables.inspect_tables(b'','x/BOM.pdf','pdf',self.words,[])
            out=common.Reading(self.words)
            tables.extract_tables(plans['BOM'],'BOM',out)
            return [(r['references'],r.get('value',''),r.get('footprint','')) for r in out.rows]
        lines=[[(0,'Ref'),(60,'Value'),(120,'Package')],[(0,'R1'),(60,'10k'),(120,'0805')],[(0,'R2'),(60,'1k'),(120,'0805')]]
        self.assertEqual(read('Ref   Value Package\nR1   10k 0805\nR2   1k 0805\n',*lines),[('R1','10k','0805'),('R2','1k','0805')])
        same='Ref   Value   Package\nR7   10k   0805\n'
        self.assertEqual(read(same,*lines[:2]),[('R7','10k','0805')])       # both are equally good, so the first one counts

    def test_tables_that_share_their_columns(self):
        # The second table has only one row, which doesn't show what the column without a heading contains.
        text='Ref,,Notes\nR1,10k,a\nR2,22k,b\nC1,10n,c\nRef,,Notes\nU1,TL072,d\n'
        rows=self.read(text)
        self.assertEqual([(r['references'],r.get('value')) for r in rows],[('R1','10k'),('R2','22k'),('C1','10n'),('U1','TL072')])

    def test_words_in_links(self):
        rows=self.read('Ref,Value,Qty,Link\nR1,10k,1,https://shop.com/axial-resistor_0+6-W?q=1\n,,3,https://shop.com/smd\n')
        self.assertEqual([r.get('description') for r in rows],['axial resistor 0 6 W q 1'])
        self.assertEqual(patterns.link_words(['0.20','3','https://shop.com/smd-resistor']),'')
        self.assertEqual(patterns.link_words(['[TL072](http://shop.com/a/b)']),'a b')

    def test_columns_that_are_mostly_empty(self):
        keys=lambda *rows: tables.analyse(['Ref','Comment'],[list(r) for r in rows],self.words)['keys'][1]
        self.assertEqual(keys(('R1','ten k'),('R2','see text')),'value')
        self.assertIsNone(keys(('R1',''),('R2',''),('R3','see text')))
        self.assertIsNone(keys(('C1',''),('C2',''),('U1','LQFP-64')))

    def test_html_and_markdown(self):
        self.assertIn('BOM',self.plan('|Ref|Value|\n|---|---|\n|R2|10K|','README.md')[0])
        self.assertIn('BOM',self.plan('<table><tr><th>Ref</th><th>Value</th></tr><tr><td>U1</td><td>TL072</td></tr></table>','p.htm')[0])
        self.assertEqual(self.plan('A list\n|Qty|Value|\n|---|---|\n|2|1K|','guide.md')[0],{})

    def test_mixed_workbook(self):
        from openpyxl import Workbook
        wb = Workbook()
        for i,(heading,row) in enumerate([(('Ref','Value'),('R1','10k')),
                (('Ref','Mid X','Mid Y'),('R1',2.1,3)),(('Qty','Value'),(2,'2k'))]):
            s = wb.create_sheet() if i else wb.active
            s.append(heading)
            s.append(row)
        f = io.BytesIO()
        wb.save(f)
        plans,_ = self.plan(f.getvalue(),'BOM.xlsx')
        self.assertEqual(set(plans),{'placement file','BOM'})
        self.assertEqual(len(plans['BOM']['tables']),1)
        self.assertEqual(len(plans['BOM']['excluded']),1)

    def test_ods_repeat_guard(self):
        with self.assertRaises(common.Problem):
            list(tables.ods(b'<doc><spreadsheet><table><table-row table:number-rows-repeated="99999999" '
                            b'xmlns:table="urn:table"><table-cell><p>R1</p></table-cell></table-row>'
                            b'</table></spreadsheet></doc>'))

    def test_kicad_pad_numbers_and_side(self):
        kicad.board(b'''(kicad_pcb (layers (0 "Above" signal) (31 "Below" signal))
            (footprint "Stuff" (layer "Below") (property "Reference" "J1")
            (attr through_hole exclude_from_bom exclude_from_pos_files board_only dnp)
            (pad "A" thru_hole circle (layers "*.Cu")) (pad "A" smd rect (layers "Above"))
            (pad "" thru_hole circle) (pad "" thru_hole circle) (pad "3" np_thru_hole circle)))''',self.out)
        r = self.out.rows[0]
        self.assertEqual((r['flat_pads'],r['drilled_pads'],r['side']),(1,1,'bottom'))
        self.assertEqual(r['mounting'],'THT')
        self.assertEqual(len(r['marks'].split(' | ')),4)

    def test_reused_sheet_units_and_power(self):
        data = {'r.kicad_sch':b'''(kicad_sch (uuid a)
                (sheet (uuid b) (property "Sheetfile" "s.kicad_sch"))
                (sheet (uuid c) (property "Sheetfile" "s.kicad_sch")))'''}
        sym = '''(symbol (lib_id "A") (unit NUM) (property "Reference" "U?")
          (instances (project "p" (path "/a/b" (reference "U1") (unit NUM))
                                 (path "/a/c" (reference "U2") (unit NUM)))))'''
        data['s.kicad_sch'] = ('(kicad_sch (lib_symbols (symbol "rail" (power)))'
            '(symbol (lib_id "rail") (property "Reference" "GND1"))'
            '(symbol (lib_id "connector") (property "Reference" "GND"))'+
            sym.replace('NUM','1')+sym.replace('NUM','2')+')').encode()
        kicad.schematic('r.kicad_sch',data.__getitem__,self.out)
        self.assertEqual([r['references'] for r in self.out.rows],['GND','U1','GND','U2'])

    def test_eagle_package_and_entity(self):
        designs.eagle(b'''<!DOCTYPE eagle SYSTEM "eagle.dtd"><eagle><drawing><schematic>
          <libraries><library name="lib"><packages><package name="P"><smd name="1"/>
          <pad name="1"/><pad name="2"/></package></packages><devicesets>
          <deviceset name="D"><devices><device name="" package="P"/></devices></deviceset>
          </devicesets></library></libraries><parts><part name="X" deviceset="D" library="lib"
          populate="no"/></parts></schematic></drawing></eagle>''','schematic',self.out)
        r = self.out.rows[0]
        self.assertEqual((r['flat_pads'],r['drilled_pads'],r['marks']),(1,1,'not fitted'))
        with self.assertRaises(common.Problem):
            common.xml(b'<!DOCTYPE root [<!ENTITY x "NO">]><root>&x;</root>')

    def test_ibom_skipped_and_all_pads(self):
        data = dict(footprints=[dict(ref='J1',pads=[{'type':'th'}]*3,layer='B')],
                    bom=dict(skipped=[0],fields={'0':['jack']}))
        ibom.read(('var config = {"fields":["Value"]}; var pcbdata = '+json.dumps(data)+';').encode(),self.out)
        r = self.out.rows[0]
        self.assertEqual((r['value'],r['drilled_pads'],r['marks']),('jack',3,'not in BOM'))

    def test_gerber_distance_and_layer(self):
        self.assertTrue(patterns.on_hole(0,0,.1999,0))
        self.assertFalse(patterns.on_hole(1,1,1.2,1))
        self.assertTrue(patterns.component_hole(0.6))
        self.assertTrue(patterns.component_hole(1.6))
        self.assertEqual(patterns.layer('foo.gbs',b'%TF.FileFunction,Paste,Top*%'),'Fpaste')
        self.assertEqual(patterns.layer('vca-F_Mask.gbr'),'Fmask')

    def test_openings_and_drill(self):
        blank = b'%FSLAX33Y33*%%MOMM*%M02*'
        data = dict(front=blank,back=blank,top=blank,bottom=blank,
                    drill=b'M48\nMETRIC,TZ,000.000\nT01C0.8\n%\nT01\nX1000Y2000\nM30')
        group = [dict(path=n,layer=l) for n,l in zip(data,['Fpaste','Bpaste','Fmask','Bmask','drill'])]
        data['top'] = blank.replace(b'M02',b'X1000Y2000D03*M02')
        self.assertIn('no flat pads',gerbers.inspect(group,data.get)[0])
        data['bottom'] = blank.replace(b'M02',b'X1200Y2000D03*M02')
        self.assertEqual(gerbers.inspect(group,data.get)[0],'at least one flat pad')
        self.assertEqual(gerbers.inspect(group+[group[1]],data.get)[0],'unknown')
        self.assertEqual(gerbers.inspect(group[:-1],data.get)[0],'unknown')

    def test_gerber_subfolders(self):
        group = [{'path':'a.zip!layers/top.gts','layer':'Fmask'},
                 {'path':'a.zip!drill/holes.drl','layer':'drill'}]
        self.assertEqual(len(list(patterns.gerber_groups(group))),1)
        group.append({'path':'a.zip!other/top.gts','layer':'Fmask'})
        self.assertEqual(len(list(patterns.gerber_groups(group))),3)

    def test_uncached_formula(self):
        from openpyxl import Workbook
        wb = Workbook()
        wb.active.append(('Ref','Value'))
        wb.active.append(('R1','=1+1'))
        f = io.BytesIO()
        wb.save(f)
        p,w = self.plan(f.getvalue(),'BOM.xlsx')
        self.assertIn('formula without a stored result',w)
        self.assertEqual(p['BOM']['tables'][0]['rows'][0][1],'')

    def test_units_only_with_metadata(self):
        def unit(ref,meta):
            name = ['LIB','0','0',meta,'0','','','lib1']
            data = ['T','P']+['']*10+[ref]
            return '~'.join(name)+'#@$'+'~'.join(data)
        meta = 'subpart_no'+chr(96)+'2'
        obj = dict(head={'docType':'1'},shape=[unit('U1.1',meta),unit('U1.2',meta),
                unit('U2.1',''),unit('U2.2','')])
        designs.easyeda(json.dumps(obj).encode(),'schematic',self.out)
        self.assertEqual(sorted(r['references'] for r in self.out.rows),['U1','U2.1','U2.2'])

    def test_reject_unfinished_text(self):
        with self.assertRaises(common.Problem):
            kicad.board(b'(kicad_pcb (footprint "unclosed))',self.out)

    def test_older_ibom_groups(self):
        data = dict(modules=[dict(ref='C1',pads=[],layer='B')],
                    bom=dict(both=[[1,'22u','C_0603',[['C1',0]],[]]]))
        ibom.read(('pcbdata = '+json.dumps(data)).encode(),self.out)
        self.assertEqual(self.out.rows[0]['footprint'],'C_0603')
        self.assertEqual(self.out.rows[0]['value'],'22u')

    def test_columns_compared_per_row(self):
        rows = self.read('Ref,LCSC,JLC,Value\nR1,,C1,4k7\nC1,C3,C2,"0,1uF"\nR2,C3,C3,10k')
        self.assertEqual([r.get('lcsc') for r in rows],['C1','', 'C3'])
        self.assertTrue(any('row 2' in s for s in self.out.warnings))
        self.assertTrue(patterns.VALUE.fullmatch('0,1uF'))

    def test_repeated_components(self):
        rows = self.read('Ref;Value\nR1;10k\nR2;10k\nRef;Value\nR1-R2;10k')
        self.assertEqual(len(rows),2)
        self.assertIn('repeated table',' '.join(self.out.warnings))

    def test_sparse_formatted_xlsx(self):
        from openpyxl import Workbook
        wb = Workbook()
        wb.active.append(['Ref','Qty'])
        wb.active.append(['J1',1])
        wb.active['XFD2000'].number_format='0.0'
        f = io.BytesIO()
        wb.save(f)
        self.assertEqual(self.read(f.getvalue(),'BOM.xlsx')[0]['references'],'J1')

    def test_legacy_board_reason(self):
        with self.assertRaisesRegex(common.Problem,'PCBNEW-BOARD'):
            designs.eagle(b'PCBNEW-BOARD Version 1','board',self.out)

    def test_lone_column_and_numbers(self):
        self.assertEqual(self.plan('Ref\nR1\nR2','data.csv')[0],{})
        self.assertTrue(patterns.reference_column(['R1','R1'],named=True))
        self.assertFalse(patterns.reference_column(['see R1','see Q2']))
        rows = self.read('Description;Qty\nknob;2\npot;7')
        self.assertEqual(len(rows),2)
