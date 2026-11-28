from core.rules import gauge
def test_boundaries():
    c={'gauge':{'low_below':.08,'medium_below':.15}}
    assert [gauge(x,c) for x in [.0799,.08,.1499,.15]]==['Low','Medium','Medium','High']
