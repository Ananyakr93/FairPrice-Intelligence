from core.breakeven import impact,minimum
from core.abplan import size
def test_arithmetic():
    revenue,profit=impact(1000,400,.2,.4)
    assert abs(profit)<1e-6 and abs(revenue+192000)<1e-6
    assert minimum(.2,.4)==1 and size(.4,.05,.05,.8)==1534
