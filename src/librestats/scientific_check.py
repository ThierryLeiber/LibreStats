"""Small deterministic calculations shared by Calc and the staged installer."""


def validate(target=None):
    from pathlib import Path
    import numpy as np
    import scipy
    import sklearn
    import joblib
    import threadpoolctl
    from scipy.cluster.hierarchy import linkage
    from sklearn.cluster import KMeans

    if target is not None:
        for module in (np, scipy, sklearn, joblib, threadpoolctl):
            if not Path(module.__file__).resolve().is_relative_to(target):
                raise RuntimeError(f"{module.__name__} loaded outside runtime")

    x = np.array([[0., 0.], [1., 1.], [9., 9.]])
    with threadpoolctl.threadpool_limits(limits=1):
        tree = linkage(x, method="ward")
        model = KMeans(n_clusters=2, n_init=5, random_state=42).fit(x)
    if not (np.isclose(np.mean(x), 10 / 3)
            and tree.shape == (2, 4)
            and np.allclose(tree[:, 2], np.sqrt([2, 578 / 3]))
            and len(set(model.labels_)) == 2 and np.isclose(model.inertia_, 1)):
        raise RuntimeError("Unexpected result from NumPy, Ward or K-means")
    return (f"NumPy {np.__version__} · SciPy {scipy.__version__} · "
            f"scikit-learn {sklearn.__version__}\nWard OK · K-means OK")


if __name__ == "__main__":
    import sys
    from pathlib import Path

    target = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    if target is not None:
        sys.path.insert(0, str(target))
    print(validate(target))
    print("Scientific smoke test: OK")
