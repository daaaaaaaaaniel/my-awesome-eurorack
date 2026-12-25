"""The tables of diagnose.py say what the program itself does with each column."""
import sys
sys.dont_write_bytecode = True

from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import diagnose
import tables
from common import Words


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


if __name__=='__main__':
    unittest.main()
