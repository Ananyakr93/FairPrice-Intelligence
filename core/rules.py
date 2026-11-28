def gauge(x,c):
    return 'Low' if x<c['gauge']['low_below'] else 'Medium' if x<c['gauge']['medium_below'] else 'High'

def primary(goal,delta,c):
    k,e={'Balanced':('fair','fairness'),'Minimise backlash':('reluctant','backlash_reduction'),'Maximise acceptance':('accept_top2','acceptance')}[goal]
    row=delta[k].copy()
    if k=='reluctant': row.update(mean=-row['mean'],lo=-row['hi'],hi=-row['lo'])
    return k,row,c['verdict']['min_effect'][e]

def needs_protection(r,tol,c):
    return (r.get('n',c['min_cell_n'])>=c['min_cell_n'] and r['share']>=c['verdict']['segment_min_base_share']
            and (r.get('fair_mean',1)<=0 or r.get('accept_top2_mean',0)<-tol))

def verdict(goal,risk,delta,info,label,segments,c):
    k,x,min_effect=primary(goal,delta,c)
    reasons=[]
    if info['thin']>c['thin_share_cap']: reasons.append('Too much target share in small segments.')
    if min(x['effective'],x['n'])<c['min_effective_n']: reasons.append('Insufficient paired sample size.')
    if not info['converged']: reasons.append('Raking did not converge.')
    if reasons: return 'Inconclusive',reasons
    tol=c['verdict']['accept_drop_tolerance'][risk]
    guard=delta['fair']['mean']>=-c['verdict']['fairness_drop_tolerance'] if goal=='Maximise acceptance' else delta['accept_top2']['mean']>=-tol
    if x['lo']<=0 or x['mean']<min_effect: return 'No reliable gain',['The interval includes a nonpositive gain or the gain is below the goal threshold.']
    if not guard: reasons.append('The other outcome crossed its tolerance.')
    for r in segments:
        if needs_protection(r,tol,c): reasons.append('Protect '+r['segment'])
    if label=='Weak': reasons.append('Evidence is weak.')
    if label=='Inconclusive': return label,['Evidence for the primary outcome is inconclusive.']
    return ('Explain but protect' if reasons else 'Explain'),reasons or ['The gain clears the threshold and guardrails.']

def action(row,c):
    if 'fair_lo' not in row or row['n']<c['min_cell_n']: return 'Insufficient data. No action. Collect more responses.'
    if row['accept_top2_hi']<0: s='Explanation is associated with lower acceptance here. Test before using; consider a different approach.'
    elif row['fair_lo']>0: s='Show the explanation. Fairness improves.'
    elif row['fair_mean']>0: s='Explain cautiously. The fairness gain is not reliable. Include this group in the A/B test.'
    else: s='No detectable benefit from explanation. Do not rely on it for this group.'
    if row['reluctant']>=c['segment_actions']['reluctant_watch_share']: s+=' Backlash watch.'
    if row['blocker']>=c['segment_actions']['blocker_offer_share']: s+=' Investigate why customers who rated the increase fair would decline.'
    return s
