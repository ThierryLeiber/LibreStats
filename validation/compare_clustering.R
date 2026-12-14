# Independent base R comparison of standardized clustering output.
# Run after PYTHONPATH=src python validation/make_clustering_reference.py.
path <- 'validation/generated'
read <- function(f) read.csv(file.path(path, f))
check <- function(a,b,tol=1e-8) {
  stopifnot(isTRUE(all.equal(unname(a),unname(b),tolerance=tol,check.attributes=FALSE)))
}
x <- read('clustering_input.csv')
Z <- scale(as.matrix(x))
check(as.matrix(read('clustering_scaled.csv')), Z)
for (m in c('ward','single','complete','average')) {
  r <- hclust(dist(Z), method=if(m=='ward') 'ward.D2' else m)
  check(read(paste0('clustering_',m,'_heights.csv'))$height, r$height)
  a <- read(paste0('clustering_',m,'_labels.csv'))$group
  b <- cutree(r, k=3)
  stopifnot(all(outer(a,a,'==')==outer(b,b,'==')))
}
# Fixed initial centers, one per well separated group. This fixture is not
# intended to equate the random initializations of R and scikit-learn.
k <- kmeans(Z, centers=Z[c(1,4,7),,drop=FALSE], algorithm='Lloyd')
a <- read('clustering_kmeans_labels.csv')$group
stopifnot(all(outer(a,a,'==')==outer(k$cluster,k$cluster,'==')))
i <- read('clustering_kmeans_inertia.csv')
check(i$total,k$totss); check(i$within,k$tot.withinss); check(i$between,k$betweenss)
cat('R clustering reference checks passed\n')
