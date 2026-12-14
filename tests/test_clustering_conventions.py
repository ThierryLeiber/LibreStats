"""Regression tests for the R sample-SD convention and Ward heights."""
import numpy as np
import pytest
from sklearn.preprocessing import StandardScaler
from scipy.cluster.hierarchy import linkage
from librestats.core.clustering import calcul, standardize
from librestats.modules import clustering as ui

X = np.array([[0, .2], [1.3, .7], [.1, 1.8], [10, 11], [11.4, 10.1],
              [10.5, 12.2], [20.1, 1.1], [21.7, .3], [20.4, 2.4]])
METHODS = ['kmeans', 'ward', 'single', 'complete', 'average']

@pytest.mark.parametrize('method', METHODS)
def test_r_scale_and_inertias(method):
    n, p = X.shape
    r = calcul(X, 3, True, 10, 300, 42, 5, method)
    np.testing.assert_allclose(r['Z'], (X-X.mean(0))/X.std(0, ddof=1))
    np.testing.assert_allclose(r['Z'].mean(0), 0, atol=1e-14)
    np.testing.assert_allclose(r['Z'].std(0, ddof=1), 1)
    np.testing.assert_allclose(r['T'], (n-1)*p)
    np.testing.assert_allclose(r['Z'], StandardScaler().fit_transform(X)*np.sqrt((n-1)/n))
    np.testing.assert_allclose(r['W'] + (r['T']-r['W']), r['T'])
    if method == 'kmeans':
        np.testing.assert_allclose(r['curve'][0][1], r['T'])
        np.testing.assert_allclose(r['curve'][2][1], r['W'])
    else:
        np.testing.assert_allclose(r['tree'][:, 2], linkage(StandardScaler().fit_transform(X), method=method)[:, 2]*np.sqrt((n-1)/n))

@pytest.mark.parametrize('method', METHODS)
def test_unscaled_unchanged(method):
    r = calcul(X, 3, False, 10, 300, 42, 5, method)
    np.testing.assert_array_equal(r['Z'], X)
    np.testing.assert_allclose(r['T'], ((X-X.mean(0))**2).sum())

def test_ward_height_is_inertia_increment():
    r = calcul(X, 3, True, 10, 300, 42, 5, 'ward')
    z = r['Z']; n = len(z)
    clusters = {i: z[i:i+1] for i in range(n)}
    for i, (a, b, h, count) in enumerate(r['tree']):
        A, B = clusters[int(a)], clusters[int(b)]
        delta = len(A)*len(B)/(len(A)+len(B))*np.sum((A.mean(0)-B.mean(0))**2)
        np.testing.assert_allclose(h*h/2, delta)
        clusters[n+i] = np.concatenate((A,B))
    np.testing.assert_allclose(np.sum(r['tree'][:,2]**2/2), r['T'])
    np.testing.assert_allclose(np.sum(r['tree'][:n-3,2]**2/2), r['W'])

def test_constant_rejected():
    with pytest.raises(ValueError, match='constantes'):
        standardize(np.column_stack((X, np.ones(len(X)))))

def test_profiles_use_same_standardization(monkeypatch):
    calls=[]
    def spy(x):
        calls.append(x)
        return standardize(x)
    monkeypatch.setattr(ui, 'standardize', spy)
    ui._profiles(X, np.repeat(np.arange(3), 3), ['a','b'], 3)
    assert len(calls)==1 and calls[0] is X


def test_kmeans_scale_change_preserves_partition_and_ratios():
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_samples
    z_old = StandardScaler().fit_transform(X)
    old = KMeans(n_clusters=3, n_init=10, max_iter=300,
                 random_state=42, init='k-means++').fit(z_old)
    new = calcul(X, 3, True, 10, 300, 42, 5, 'kmeans')
    np.testing.assert_array_equal(old.labels_[:, None] == old.labels_[None, :],
                                  new['labels'][:, None] == new['labels'][None, :])
    factor = (len(X)-1)/len(X)
    np.testing.assert_allclose(new['W'], old.inertia_*factor)
    total_old = np.sum((z_old-z_old.mean(0))**2)
    np.testing.assert_allclose(new['T'], total_old*factor)
    np.testing.assert_allclose(1-new['W']/new['T'], 1-old.inertia_/total_old)
    np.testing.assert_allclose(new['sil'], silhouette_samples(z_old, old.labels_))
