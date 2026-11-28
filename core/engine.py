import numpy as np
from .schema import PAIRS,CATEGORIES,SCENARIOS
from .loader import band
from .simulator import rake,compare,segments
from .stats import alpha,draws,estimate
from .evidence import evidence,label
from .rules import primary,verdict,action,gauge,needs_protection
from . import narrative as text

def analyse(full,s,c):
    f=full[full.attention_pass].copy() if s['passes'] else full.copy()
    if f.empty: raise ValueError('No eligible respondents')
    f['switch_band_platform']=band(f[{'Food delivery':42,'Quick commerce':44,'Travel booking':43}[s['platform']]],CATEGORIES['switch_band_platform'])
    a,b=PAIRS[s['pair']]
    m=s['measure']
    t=s['targets']
    valid=f[list(t)].notna().all(axis=1) if t else np.ones(len(f),bool)
    e=evidence(f,m,c)
    f=f.loc[valid]
    if f.empty: raise ValueError('No respondents with complete mix dimensions')
    w,info=rake(f,t,c)
    result=compare(f,a,b,m,c,w)
    strategy={y+' vs '+x:compare(f,x,y,m,c,w) for x,y in PAIRS if x[:4]==a[:4]}
    seg=segments(f,t,a,b,m,c,t or CATEGORIES)
    seg['action']=[action(r,c) for r in seg.to_dict('records')]
    tol=c['verdict']['accept_drop_tolerance'][s['risk']]
    seg['protect']=[bool(t) and needs_protection(rec,tol,c) for rec in seg.to_dict('records')]
    k,metric,threshold=primary(s['goal'],result['change'],c)
    row=e[(e.comparison==b+' vs '+a)&(e.outcome==(m if k=='fair' else k))].iloc[0].to_dict()
    badge=label({**row,**metric},c)
    status,reasons=verdict(s['goal'],s['risk'],result['change'],info,badge,seg.to_dict('records') if t else [],c)
    outcome,unit,scale={
        'fair':('fairness gain','rating points',1),
        'accept_top2':('increase in stated willingness','percentage points',100),
        'reluctant':('reduction in reluctant buyers','percentage points',100),
    }[k]
    sentence=(f"{status}. Estimated {outcome}: {metric['mean']*scale:+.2f} {unit} "
              f"(95% interval {metric['lo']*scale:+.2f} to {metric['hi']*scale:+.2f}). "
              f"Minimum gain for this goal: {threshold*scale:g} {unit}. Evidence: {badge}.")
    from .simulator import metrics
    reluctant=metrics(f,b,m,c)['reluctant']
    idx=draws(w,c)
    switch={}
    for d in ('reaction','switch_band_platform'):
        for cat in CATEGORIES[d]: switch[cat]=estimate((f[d]==cat).astype(float).where(f[d].notna()),w,idx)
    for i,name in [(37,'Compare prices'),(38,'Switch for a small saving'),(39,'Look for discounts')]: switch[name]=estimate((f[i]>=4).astype(float).where(f[i].notna()),w,idx)
    switch['At-risk accepters']=estimate((reluctant*(f.switch_band_platform=='Easy')).where(f.switch_band_platform.notna()),w,idx)
    influence={}
    if t:
        orig=primary(s['goal'],compare(f,a,b,m,c,np.ones(len(f)))['change'],c)[1]['mean']
        for dim in t:
            weights,_=rake(f,{dim:t[dim]},c)
            influence[dim]=primary(s['goal'],compare(f,a,b,m,c,weights)['change'],c)[1]['mean']-orig
    raw_counts={key:int(metrics(f,scenario,m,c)["reluctant"][w>0].sum()) for key,scenario in [("baseline",a),("explained",b)]}
    return dict(raw_counts=raw_counts,s=s,result=result,status=status,sentence=sentence,reasons=reasons,label=badge,metric=metric,row=row,segments=seg,evidence=e,strategy=strategy,info=info,switch=switch,influence=influence,gauge=gauge(result['explained']['reluctant']['mean'],c),alpha={key:alpha(f[[i,i+1,i+2]]) for key,(i,_,_) in SCENARIOS.items()},dropped=int((~valid).sum()),frame=f)
