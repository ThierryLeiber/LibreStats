# Independent base R checks; no package installation or internet required.
root <- file.path('validation','generated','advanced')
read <- function(name, header=TRUE) read.csv(file.path(root,paste0(name,'.csv')),header=header,check.names=FALSE)
check <- function(x,y,label,tol=1e-6) {
  if (!isTRUE(all.equal(as.numeric(x),as.numeric(y),tolerance=tol,check.attributes=FALSE))) stop(paste('Mismatch:',label))
  cat('OK:',label,'\n')
}
D <- read('models')
for (family in c('logit','poisson')) {
  m <- if (family=='logit') glm(bin~x1+x2+x3,data=D,family=binomial(),control=glm.control(epsilon=1e-12,maxit=100)) else glm(pois~x1+x2+x3,data=D,family=poisson(),control=glm.control(epsilon=1e-12,maxit=100))
  expected <- read(family); fit <- read(paste0(family,'_fit'))
  check(coef(m),expected$beta,paste(family,'coefficients'))
  check(sqrt(diag(vcov(m))),expected$se,paste(family,'standard errors'))
  check(c(deviance(m),as.numeric(logLik(m))),c(fit$deviance,fit$loglik),paste(family,'deviance and log likelihood'))
}
m <- lm(y~x1+x2+x3,data=D); X <- model.matrix(m); A <- solve(crossprod(X)); w <- (resid(m)/(1-hatvalues(m)))^2
check(A %*% crossprod(X,X*w) %*% A,as.matrix(read('hc3',FALSE)),'HC3 covariance')
x <- resid(lm(x1~x3,data=D)); y <- resid(lm(x2~x3,data=D)); r <- cor(x,y); df <- nrow(D)-3; p <- 2*pt(-abs(r)*sqrt(df/(1-r*r)),df); q <- read('partial')
check(c(r,p),c(q$r,q$p),'partial correlation and p-value')
# FAMD: explicit MCA coding for indicators, uniform row weights.
S <- read('mixed'); popscale <- function(X) scale(X)*sqrt(nrow(X)/(nrow(X)-1))
code <- function(v) {G<-model.matrix(~factor(v)-1);p<-colMeans(G);sweep(sweep(G,2,p,'-'),2,sqrt(p),'/')}
Z <- cbind(popscale(as.matrix(S[,1:2])),code(S$c1),code(S$c2)); eig <- svd(Z)$d^2/nrow(Z); eig <- eig[eig>1e-10]
check(eig,read('famd_eig')$eig,'FAMD eigenspectrum (explicit coding)')
# MFA: first axial inertia of each quantitative group normalized to 1.
G1 <- popscale(as.matrix(D[,c('x1','x2')])); G2 <- popscale(as.matrix(D[,c('x3'),drop=FALSE])); normalize <- function(G) G/sqrt(svd(G)$d[1]^2/nrow(G)); Z <- cbind(normalize(G1),normalize(G2)); eig <- svd(Z)$d^2/nrow(Z)
check(eig,read('mfa_eig')$eig,'quantitative MFA eigenspectrum')
C <- read('clusters'); md <- cmdscale(dist(C),k=2,eig=TRUE); eig <- md$eig[md$eig>1e-10]
check(eig,read('mds_eig')$eig,'classical MDS eigenvalues')
if (requireNamespace('cluster',quietly=TRUE)) {
  S <- read('gower_data'); S$category <- factor(S$category)
  check(as.matrix(cluster::daisy(S,metric='gower')),as.matrix(read('gower',FALSE)),'Gower (cluster::daisy)')
  p <- cluster::pam(dist(C),3,diss=TRUE)
  check(unname(p$objective[2])*nrow(C),read('pam_cost')$cost,'PAM objective (sum, not average)')
} else cat('SKIP: optional R package cluster not installed\n')
F <- read('factorial'); F$A <- factor(F$A); F$B <- factor(F$B); F$C <- factor(F$C)
m <- summary(aov(y~A*B*C,data=F))[[1]]; expected <- read('anova')
check(m[['Sum Sq']],expected$ss,'balanced factorial ANOVA sums of squares')
check(m[['Df']],expected$df,'balanced factorial ANOVA degrees of freedom')
cat('Independent advanced R checks completed.\n')
