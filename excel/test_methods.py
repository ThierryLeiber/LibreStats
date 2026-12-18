import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from openpyxl import load_workbook
from ward import report,titles


class Methods(unittest.TestCase):
    def test_all(self):
        rng=np.random.default_rng(42)
        with TemporaryDirectory() as d:
            for method in titles:
                with self.subTest(method=method):
                    x=rng.integers(1,20,(25,2))
                    if method in ('student1','binomial','shapiro'):
                        x=x[:,:1]
                    if method in ('Logit','binomial'):
                        x[:,-1]%=2
                    if method=='friedman':
                        x=rng.normal(size=(25,3))
                    if method in ('IMR','Pareto'):
                        x=x[:,:1]
                    if method=='Likert':
                        x=x%5+1
                    if method=='Partial':
                        x=rng.normal(size=(25,3))
                    if method=='fisher':
                        x=x[:2]
                    rows=[['ID',*list('ABC')[:x.shape[1]]]]+[[str(i),*row] for i,row in enumerate(x.tolist())]
                    path=Path(d)/'result.xlsx'
                    report(rows,1 if method in ("FAMD","MFA") else 3,path,method,reference=.5)
                    wb=load_workbook(path)
                    self.assertEqual(wb.active.title,'LibreStats_'+method)
                    self.assertGreater(wb.active.max_row,5)
                    wb.close()
