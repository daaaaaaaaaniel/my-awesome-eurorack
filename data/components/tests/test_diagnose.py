"""The tables of diagnose.py say what the program itself does with each column."""
import sys
sys.dont_write_bytecode = True

from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import diagnose
import tables
from common import Words
from parts_table import PARTS


class Diagnose(unittest.TestCase):
    def test_columns(self):
        text = 'Reference,Value,Price,,Reference\nR1,10k,1 €,red,x\nR2,22k,2 €,,y\n'
        plain = tables.analyse
        columns,_ = diagnose.of_table(text.encode(),'x/BOM.csv',Words(),[])
        self.assertIs(tables.analyse,plain)
        self.assertEqual([(c['heading'],c['taken_for'],c['why'],c['filled'],c['sample']) for c in columns],
                         [('Reference','reference','',2,'R1 ¦ R2'),('Value','value','',2,'10k ¦ 22k'),('Price','nothing','unrecognised',2,'1 € ¦ 2 €'),
                          ('','nothing','unrecognised',1,'red'),('Reference','nothing','too few reference cells',2,'x ¦ y')])
        self.assertEqual({c['table_used'] for c in columns},{'BOM'})
        for c in columns:
            c.update(modules='p1',repo='o/r',document='BOM.csv')
        rows = {r['heading']:r for r in diagnose.collate(columns,{'p1'},Words())}
        self.assertEqual(rows['reference']['taken_for'],'reference: 1 ¦ nothing: 1')
        self.assertEqual((rows['price']['modules_without_answer'],rows['price']['in_list'],rows['reference']['in_list']),(1,'','field-names'))
        self.assertIn('(no heading)',rows)

    def test_boards_disagree(self):
        def row(repo,kind,footprint,soldered,flat='',drilled='',refs='["R1"]',**more):
            return dict(dict.fromkeys(PARTS,''),module='p1',local_repo=repo,document='x',kind=kind,used='yes',references=refs,count=str(refs.count('"')//2),
                        component_kind='other',soldered=soldered,footprint=footprint,flat_pads=flat,drilled_pads=drilled,**more)
        boards = [row('a/x','board','Lib:SOT23-3','SMD','3','0'),row('b/x','iBOM','sot_23 3','SMD','3','0'),row('b/y','board','SOT23-3','SMD','3','0')]
        bom = [row('c/x','BOM','SOT-23-3','THT',refs='["Q1","Q2"]'),row('c/x','BOM','SOT-23-3','THT',refs='["Q5"]')]
        def found(rows):
            return [(r['references'],r['count'],r['program_says'],r['boards_show'],r['makers']) for r in diagnose.boards_disagree(rows)]
        expected = [('Q1 Q2 Q5',3,'THT','SMD',2)]
        self.assertEqual(found(boards+bom),expected)
        self.assertEqual(found(bom+boards),expected)
        self.assertEqual(found(boards[1:]+bom),[])                                     # only one maker
        self.assertEqual(found(boards+[dict(bom[0],local_repo='A/z')]),[])             # its own boards don't count
        self.assertEqual(found(boards+[row('d/x','board','SOT23-3','THT','0','3')]+bom),[])      # the boards don't agree
        for change in (dict(used='no'),dict(component_kind='panel hardware'),dict(component_kind='accessory'),dict(soldered='unknown'),
                       dict(soldered='SMD'),dict(kind='placement file')):
            self.assertEqual(found(boards+[dict(bom[0],**change)]),[],change)
        self.assertEqual(found([dict(r,footprint='Resistor') for r in boards+bom]),[])  # no number in the name


if __name__=='__main__':
    unittest.main()
