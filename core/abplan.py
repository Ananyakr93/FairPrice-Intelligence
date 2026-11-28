from math import ceil,sqrt
from scipy.stats import norm
def size(p,mde,alpha,power,min_mde=.005):
    p2=p+mde
    if not (.01<=p<p2<=.99 and mde>=min_mde and 0<alpha<1 and 0<power<1): raise ValueError('Check baseline, MDE, alpha and power. Baseline plus MDE must be at most 99%.')
    avg=(p+p2)/2
    return ceil(((norm.ppf(1-alpha/2)*sqrt(2*avg*(1-avg))+norm.ppf(power)*sqrt(p*(1-p)+p2*(1-p2)))/mde)**2)
