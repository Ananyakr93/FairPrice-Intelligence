import numpy as np
import pandas as pd
from .stats import paired,holm,estimate,draws
from .schema import PAIRS
from scipy.stats import binomtest


def label(r,c):
    e=c['evidence']
    if r['n']<e['min_n'] or not np.isfinite(r['p']): return 'Inconclusive'
    p=r.get('holm',np.nan)
    if not np.isfinite(p): p=r['p']
    excludes=r['lo']>0 or r['hi']<0
    if excludes and p<e['strong']['holm_p_below'] and abs(r['dz'])>=e['strong']['min_abs_dz']: return 'Strong'
    if excludes and p<e['moderate']['holm_p_below']: return 'Moderate'
    return 'Weak' if excludes or r['p']<e['weak']['raw_p_below'] else 'Inconclusive'

def evidence(f,measure,c):
    rows=[]
    w=np.ones(len(f))
    idx=draws(w,c)
    from .simulator import metrics
    for outcome in [measure,'accept','accept_top2','reluctant']:
        family=[]
        for a,b in PAIRS:
            if outcome=='reluctant':
                d=metrics(f,b,measure,c)[outcome]-metrics(f,a,measure,c)[outcome]
            else:
                d=f[outcome+'_'+b]-f[outcome+'_'+a]
            test=paired(d)
            if outcome in ('accept_top2','reluctant'):
                changes=test['higher']+test['lower']
                test['p']=binomtest(test['higher'],changes).pvalue if changes else 1.
            family.append(dict(comparison=b+' vs '+a,outcome=outcome,**test,**{k:v for k,v in estimate(d,w,idx).items() if k!='n'}))
        for row,p in zip(family,[*holm([r['p'] for r in family[:4]]),np.nan]):
            row['holm']=p
            row['label']=label(row,c)
            rows.append(row)
    return pd.DataFrame(rows)
