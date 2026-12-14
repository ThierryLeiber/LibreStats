"""Generate clustering outputs for an independent base R comparison."""
from pathlib import Path
import numpy as np
from librestats.core.clustering import calcul

DIR=Path(__file__).resolve().parent/'generated'
DIR.mkdir(exist_ok=True)
X=np.array([[0,.2],[1.3,.7],[.1,1.8],[10,11],[11.4,10.1],[10.5,12.2],
            [20.1,1.1],[21.7,.3],[20.4,2.4]])

def write(name, header, values):
    np.savetxt(DIR/name, values, delimiter=',', header=header, comments='')

write('clustering_input.csv','x1,x2',X)
for method in ('kmeans','ward','single','complete','average'):
    r=calcul(X,3,True,10,300,42,5,method)
    write(f'clustering_{method}_labels.csv','group',r['labels'])
    if method=='kmeans':
        write('clustering_scaled.csv','x1,x2',r['Z'])
        write('clustering_kmeans_inertia.csv','total,within,between',[[r['T'],r['W'],r['T']-r['W']]])
    else:
        write(f'clustering_{method}_heights.csv','height',r['tree'][:,2])
