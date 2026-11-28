import yaml,numpy as np
from core.simulator import rake
from core.loader import load
def test_rake():
    f,_=load('data/survey.csv')
    c=yaml.safe_load(open('config/thresholds.yaml'))
    t={'occupation':dict(Student=70,Other=10,**{'Working Professional':10,'Self employed':10})}
    w,info=rake(f,t,c)
    assert info['converged'] and np.isclose(w.mean(),1)
    assert abs(w[f.occupation=='Student'].sum()/w.sum()-.7)<1e-4
