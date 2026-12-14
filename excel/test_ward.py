from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ward import analyse, report


class WardTests(unittest.TestCase):
    def setUp(self):
        self.rows = [['ID','x','y'],['a',1,3],['b',2,2],['c',12,14],['d',14,14]]

    def test_partition(self):
        labels = analyse(self.rows, 2)[2]['labels']
        self.assertEqual(labels[0], labels[1])
        self.assertNotEqual(labels[0], labels[2])
        self.assertEqual(labels[2], labels[3])

    def test_invalid_input(self):
        for row in (['a',5,9], ['',3,7], ['e',None,4], ['e',4,float('inf')], ['e',1], ['e',True,2]):
            with self.assertRaises(ValueError):
                analyse(self.rows+[row], 2)
        for k in (1, 4, 2.5, True):
            with self.assertRaises(ValueError):
                analyse(self.rows, k)

    def test_excel_text_and_diagram(self):
        from openpyxl import load_workbook
        self.rows[1][0] = '=1+2'
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'Ward.xlsx'
            report(self.rows, 2, path)
            book = load_workbook(path)
            self.assertEqual(book.active['A8'].data_type, 's')
            self.assertEqual(len(book.active._images), 1)
            book.close()


if __name__ == '__main__':
    unittest.main()
