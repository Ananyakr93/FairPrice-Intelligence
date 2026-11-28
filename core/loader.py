import numpy as np
import pandas as pd
from .schema import ANCHORS,CATEGORIES,SCENARIOS

def band(x, labels):
    return pd.cut(x,[-np.inf,2.5,3.5,np.inf],labels=labels,right=False)

def load(path):
    f=pd.read_csv(path,dtype=str,keep_default_na=False)
    for i,t in ANCHORS.items():
        if i>=len(f.columns) or t not in f.columns[i].lower():
            raise ValueError(f'Invalid survey header at position {i}')
    if len(f.columns)!=46: raise ValueError('Expected 46 columns')
    header=list(f.columns)
    raw_count=len(f)
    f=f.apply(lambda x:x.str.strip())
    f=f.loc[f.iloc[:,0]!='Timestamp'].reset_index(drop=True)
    if f.empty: raise ValueError('No responses')
    f.columns=range(46)
    warnings=[]
    for i in range(4,45):
        f[i]=pd.to_numeric(f[i].str.extract(r'^\s*([1-5])',expand=False))
        if f[i].notna().mean()<.95: raise ValueError(f'Invalid ratings at position {i}')
    extra={'respondent_id':[f'R{i+1:03}' for i in range(len(f))]}
    for i,d in zip([1,2,3,45],CATEGORIES):
        extra[d]=f[i].where(f[i].isin(CATEGORIES[d]))
        if extra[d].isna().any(): warnings.append(f'{d}: {extra[d].isna().sum()} unknown')
    for s,(i,a,g) in SCENARIOS.items():
        extra['fair_item_'+s]=f[i]
        extra['fair_comp_'+s]=f[[i,i+1,i+2]].mean(axis=1,skipna=False)
        extra['accept_'+s]=f[a]
        for name,v in [('accept_top2',f[a]>=4),('reject',f[a]<=2),('undecided',f[a]==3)]:
            extra[name+'_'+s]=v.astype(float).where(f[a].notna())
        if g:
            extra['genuine_'+s]=f[g]
            extra['genuine_top2_'+s]=(f[g]>=4).astype(float).where(f[g].notna())
    extra['ps_score']=f[[37,38,39,40]].sum(axis=1,skipna=False).add(6-f[41])/5
    extra['switch_score']=f[[42,43,44]].mean(axis=1,skipna=False)
    extra['ps_band']=band(extra['ps_score'],CATEGORIES['ps_band'])
    extra['switch_band']=band(extra['switch_score'],CATEGORIES['switch_band_platform'])
    extra['attention_pass']=f[27].eq(4)
    result=pd.concat([f,pd.DataFrame(extra)],axis=1)
    result.attrs.update(raw_rows=raw_count,header=header)
    return result,warnings
