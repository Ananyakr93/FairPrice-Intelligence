import numpy as np
from core.stats import holm,alpha
from core.schema import SCENARIOS
from core.loader import load
def test_holm():
    assert np.allclose(holm([.01,.04,.03,.02]),[.04,.06,.06,.06])
def test_scenarios():
    f,_=load('data/survey.csv')
    for key,(i,_,_) in SCENARIOS.items():
        assert np.allclose(f['fair_comp_'+key],f[[i,i+1,i+2]].mean(axis=1))
