import numpy as np
import pandas as pd
from .stats import estimate,draws,paired
from .evidence import label

def rake(f,targets,c):
    t={}
    uncovered={}
    thin=0
    for d,values in targets.items():
        positive={k:v for k,v in values.items() if v>0}
        if not positive: continue
        total=sum(positive.values())
        thin=max(thin,sum(v for k,v in positive.items() if (f[d]==k).sum()<c['min_cell_n'])/total)
        for k in list(positive):
            if not (f[d]==k).any(): uncovered[d+' / '+k]=positive.pop(k)/total
        if positive: t[d]={k:v/sum(positive.values()) for k,v in positive.items()}
    w=np.ones(len(f))
    masks=[[(np.asarray(f[d]==k),v) for k,v in targets_d.items()] for d,targets_d in t.items()]
    for group in masks: w[~np.logical_or.reduce([m for m,_ in group])]=0
    if not w.sum(): raise ValueError('Customer mix has no covered responses')
    def error():
        return max((abs(w[m].sum()/w.sum()-v) for group in masks for m,v in group),default=0)
    for iteration in range(1,c['rake_max_iter']+1):
        for group in masks:
            total=w.sum()
            for mask,v in group:
                mass=w[mask].sum()
                if mass: w[mask]*=v*total/mass
        if error()<c['rake_tolerance']: break
    converged=error()<c['rake_tolerance']
    cap=c['max_weight_ratio']*w.mean()
    trimmed=int(sum(w>cap))
    w=np.ones_like(w) if c['max_weight_ratio']==1 else np.minimum(w,cap)
    w/=w.mean()
    return w,dict(converged=converged,iterations=iteration,residual=error(),trimmed=trimmed,thin=thin,uncovered=uncovered,effective=w.sum()**2/(w@w))

def metrics(f,s,m,c):
    fair=f[m+'_'+s]
    a=f['accept_'+s]
    q=c['quadrant']
    low=fair<q['unfair_below']
    high=fair>=q['fair_from']
    yes=a>=q['accept_from']
    no=a<=q['reject_to']
    values=dict(fair=fair,accept_top2=f['accept_top2_'+s],undecided=f['undecided_'+s],reject=f['reject_'+s])
    groups=dict(reluctant=low&yes,blocker=high&no,fair_accept=high&yes,unfair_reject=low&no)
    groups['mixed']=~np.logical_or.reduce(list(groups.values()))
    for k,v in groups.items(): values[k]=pd.Series(v,index=f.index).astype(float).where(a.notna()&fair.notna())
    if 'genuine_top2_'+s in f: values['genuine_top2']=f['genuine_top2_'+s]
    return values

def compare(f,a,b,m,c,w):
    idx=draws(w,c)
    base=metrics(f,a,m,c)
    exp=metrics(f,b,m,c)
    raw={k:exp[k]-base[k] for k in ('fair','accept_top2','reluctant','blocker')}
    return {name:{k:estimate(v,w,idx) for k,v in group.items()} for name,group in [('baseline',base),('explained',exp),('change',raw)]}

def segments(f,targets,a,b,m,c,dimensions):
    rows=[]
    for d in dimensions:
        for key,sub in f.groupby(d,observed=True):
            n=len(sub)
            share=targets[d].get(key,0)/sum(targets[d].values()) if d in targets else n/len(f)
            row=dict(dimension=d,segment=key,n=n,share=share)
            if n>=c['min_cell_n']:
                result=compare(sub,a,b,m,c,np.ones(n))
                delta=result['change']
                row.update({k+'_'+field:v[field] for k,v in delta.items() for field in ('mean','lo','hi')})
                row.update(reluctant=result['explained']['reluctant']['mean'],blocker=result['explained']['blocker']['mean'])
                row['label']=label({**paired(sub[m+'_'+b]-sub[m+'_'+a]),**delta['fair']},c)
            rows.append(row)
    return pd.DataFrame(rows)

