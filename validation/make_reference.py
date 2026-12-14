"""Generate deterministic fixtures and LibreStats results for comparison in base R."""
from pathlib import Path
import csv
import numpy as np
from librestats.core.regression import ols_engine, nonlinear_engine
from librestats.core.factorial import pca_engine
from librestats.core.inference import compute_test
from librestats.core.clustering import calcul

DIR=Path(__file__).resolve().parent/'generated'
DIR.mkdir(exist_ok=True)
def write(name, columns, rows):
    with (DIR/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(columns);w.writerows(rows)
rng=np.random.default_rng(42)
X=rng.normal(size=(30,3));X[:,1]+=.8*X[:,0]
y=2+X@np.array([3,-1,.5])+rng.normal(0,.3,len(X))
write('regression.csv',['x1','x2','x3','y'],np.column_stack([X,y]))
r=ols_engine(X,y)
write('ols.csv',['coefficient','se','t','p'],zip(r['b'],r['se'],r['t'],r['p']))
write('pca.csv',['eigenvalue'],[(a,) for a in pca_engine(X)[0]])
t=compute_test('student1',[y],reference=2)
write('student.csv',['statistic','pvalue'],[(t['statistic'],t['pvalue'])])
x=np.linspace(0,20,80);yn=100/(1+np.exp(-.6*(x-9)))+.3*np.sin(x)
write('nonlinear.csv',['x','y'],zip(x,yn))
r=nonlinear_engine(x[:,None],yn,'a/(1+exp(-b*(x-c)))',['a','b','c'],[80,.3,8],[0,0,-np.inf],[np.inf,np.inf,np.inf]);assert r['success']
write('nonlinear_fit.csv',['parameter'],[(a,) for a in r['b']])
C=np.array([[0,0],[1,1],[0,1],[10,10],[11,10],[10,11],[20,0],[21,0],[20,1]],float)
r=calcul(C,3,True,10,300,42,5,'ward')
write('ward.csv',['x1','x2','group'],np.column_stack([C,r['labels']]))
print(DIR)
