from core.loader import load
def test_shipped():
    f,_=load('data/survey.csv')
    assert len(f)==191 and f.attention_pass.sum()==157
    assert not f.iloc[:,4:45].isna().any().any()
