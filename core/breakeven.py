def impact(q,p,m,r,u=.30,model='Fixed unit cost'):
    if q<=0 or p<=0 or not 0<m<1: raise ValueError('Enter positive orders, order value and a margin between 0 and 100 percent.')
    return q*p*(r*(1+u)-1),q*p*(r*contribution(m,u,model)-m)
def minimum(m,accept,u=.30):
    return m/(m+u)/accept if accept>0 else None
def contribution(m,u,model):
    return m*(1+u) if model=='Constant gross margin' else m+u

DAYS={'Week':7,'Month':30,'Quarter':91,'Year':365}
