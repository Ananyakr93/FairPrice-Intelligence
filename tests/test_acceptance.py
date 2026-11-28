import numpy as np
import pandas as pd
import pytest
import yaml
from core.loader import load
from core.schema import PAIRS,CATEGORIES
from core.stats import draws,estimate,paired,alpha,holm
from core.evidence import label
from core.simulator import rake
from core.rules import verdict

C=yaml.safe_load(open('config/thresholds.yaml'))
def test_categories_and_pairs():
    f,_=load('data/survey.csv')
    for category in ('age_group','occupation','usage','reaction'):
        assert set(f[category])==set(CATEGORIES[category])

def test_primitives():
    assert alpha(pd.DataFrame([[1,1,1],[2,2,2],[3,3,3]]))==1
    assert np.allclose(holm([.01,np.nan,.03]),[.02,np.nan,.03],equal_nan=True)
    w=np.ones(50)
    a=draws(w,C)
    assert np.array_equal(a,draws(w,C))
    x=np.arange(50)**2
    assert estimate(x,w,a)!=estimate(x,w,draws(w,{**C,'seed':19}))

def test_rake_limits():
    f,_=load('data/survey.csv')
    t={'occupation':f.occupation.value_counts().to_dict()}
    assert np.allclose(rake(f,t,C)[0],1)
    t['occupation']['Absent']=10
    assert rake(f,t,C)[1]['uncovered']
    t['occupation']['Student']=200
    assert np.allclose(rake(f,t,{**C,'max_weight_ratio':1})[0],1)

@pytest.mark.parametrize('n,p,h,dz,lo,out',[(20,.001,.001,1,1,'Inconclusive'),(40,.001,.005,.4,1,'Strong'),(40,.01,.03,.2,1,'Moderate'),(40,.08,.2,.1,-1,'Weak'),(40,.5,.8,.1,-1,'Inconclusive')])
def test_labels(n,p,h,dz,lo,out):
    assert label(dict(n=n,p=p,holm=h,dz=dz,lo=lo,hi=2),C)==out

@pytest.mark.parametrize('thin,eff,conv,lo,badge,accept,protect,status',[
(.5,50,True,.1,'Strong',0,False,'Inconclusive'),(0,10,True,.1,'Strong',0,False,'Inconclusive'),(0,50,False,.1,'Strong',0,False,'Inconclusive'),(0,50,True,.1,'Strong',0,False,'Explain'),(0,50,True,.1,'Weak',0,False,'Explain but protect'),(0,50,True,.1,'Strong',-.1,False,'Explain but protect'),(0,50,True,.1,'Strong',0,True,'Explain but protect'),(0,50,True,-.1,'Strong',0,False,'No reliable gain')])
def test_verdict(thin,eff,conv,lo,badge,accept,protect,status):
    delta=dict(fair=dict(n=60,effective=eff,mean=.2,lo=lo,hi=.3),accept_top2=dict(mean=accept))
    segments=[dict(share=.2,segment='Student',fair_mean=-.1)] if protect else []
    code,reasons=verdict('Balanced','Balanced',delta,dict(thin=thin,converged=conv),badge,segments,C)
    assert code==status and reasons
