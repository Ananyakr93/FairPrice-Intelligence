import numpy as np
from scipy.stats import wilcoxon

def alpha(items):
    x=items.dropna()
    total=x.sum(axis=1).var()
    return 1.5*(1-x.var().sum()/total) if total>0 else np.nan

def holm(values):
    p=np.asarray(values)
    out=np.full(len(p),np.nan)
    idx=np.flatnonzero(np.isfinite(p))
    idx=idx[np.argsort(p[idx])]
    out[idx]=np.minimum(1,np.maximum.accumulate(p[idx]*np.arange(len(idx),0,-1)))
    return out

def paired(d):
    d=np.asarray(d.dropna())
    nz=d[d!=0]
    return dict(n=len(d),zero=sum(d==0),higher=sum(d>0),lower=sum(d<0),dz=d.mean()/d.std(ddof=1) if len(d)>1 and d.std(ddof=1)>0 else 0,p=wilcoxon(nz).pvalue if len(nz)>=10 else np.nan)

def draws(w,c):
    return np.random.default_rng(c['seed']).choice(len(w),(c['bootstrap_resamples'],len(w)),p=w/w.sum())

def estimate(x,w,idx):
    a=np.asarray(x,dtype=float)
    ok=np.isfinite(a)&(w>0)
    if not ok.any(): return dict(mean=np.nan,lo=np.nan,hi=np.nan,n=0,effective=0)
    sample=a[idx]
    count=np.isfinite(sample).sum(axis=1)
    means=np.nansum(sample,axis=1)[count>0]/count[count>0]
    lo,hi=np.quantile(means,[.025,.975]) if len(means) else (np.nan,np.nan)
    return dict(mean=np.average(a[ok],weights=w[ok]),lo=lo,hi=hi,n=int(ok.sum()),effective=w[ok].sum()**2/(w[ok]@w[ok]))
