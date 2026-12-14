# Base R reference checks. Run from repository root after make_reference.py.
path <- 'validation/generated'
read <- function(f) read.csv(file.path(path, f))
check <- function(a,b,tol=1e-7) {
  stopifnot(isTRUE(all.equal(unname(a),unname(b),tolerance=tol,check.attributes=FALSE)))
}
d <- read('regression.csv')
fit <- lm(y ~ x1+x2+x3, data=d)
a <- summary(fit)$coefficients
check(as.matrix(read('ols.csv')), a)
X <- as.matrix(d[,1:3]); Z <- scale(X,center=TRUE,scale=FALSE)
Z <- sweep(Z,2,sqrt(colMeans(Z^2)), '/')
check(read('pca.csv')$eigenvalue, eigen(crossprod(Z)/nrow(Z), symmetric=TRUE)$values)
t <- t.test(d$y,mu=2); expected <- read('student.csv')
check(expected$statistic,as.numeric(t$statistic)); check(expected$pvalue,t$p.value)
dn <- read('nonlinear.csv')
f <- nls(y ~ a/(1+exp(-b*(x-c))), data=dn, start=list(a=80,b=.3,c=8), control=nls.control(maxiter=200))
check(read('nonlinear_fit.csv')$parameter,coef(f),tol=1e-5)
w <- read('ward.csv'); Z <- scale(w[,1:2]); c <- cutree(hclust(dist(Z),method='ward.D2'),k=3)
stopifnot(all(outer(w$group,w$group,'==')==outer(c,c,'==')))
cat('R reference checks passed\n')
