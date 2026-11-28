from html import escape
import math
import streamlit as st

def chrome():
    st.html("""<style>
    [data-testid="stMainBlockContainer"]{width:100%;max-width:none;padding:4.4rem 30px 2rem}
    .st-key-fp_navigation,.st-key-fp_navigation [data-testid="stWidgetLabel"]+div,.st-key-fp_navigation [role=radiogroup]{width:100%}
    .st-key-fp_navigation label:last-child{padding-right:0}
    .fp-brand{font:500 clamp(26px,2.4vw,36px)/1.2 Constantia,Georgia,serif;letter-spacing:-.6px;color:#fbf8f1}
    .fp-brand strong{font-weight:750}.fp-brand i{display:inline-block;width:.35em;height:.35em;margin-left:.18em;background:#d8af41}
    .st-key-fp_navigation [role=radiogroup]{justify-content:flex-end;gap:.15rem;flex-wrap:wrap}
    .st-key-fp_navigation label{padding:.45rem .6rem;border-bottom:2px solid transparent}
    .st-key-fp_navigation label:has(input:checked){border-color:#d8af41;color:#f1cc62}
    .st-key-fp_navigation label>div:first-child{position:absolute;opacity:0}
    .st-key-fp_navigation label:focus-within{outline:2px solid #d8af41}
    .fp-summary{border-top:1px solid #453c31;padding:10px 0;color:#dcc8af;font:14px/1.55 Arial,sans-serif}
    .fp-ledger{border-top:1px solid #453c31;padding:12px 0;color:#fbf8f1}
    .fp-ledger h3{font:600 22px/1.2 Arial,sans-serif;margin:0 0 12px;padding:0}
    .fp-ledger p{line-height:1.5}.fp-row{display:flex;justify-content:space-between;gap:8px;align-items:center;font-size:15px}
    .fp-track{height:3px;background:#453c31;margin:5px 0 12px}.fp-fill{height:100%}
    .fp-ci{font:14px/1.5 Arial,sans-serif;color:#dcc8af}
    @media(max-width:700px){.st-key-fp_navigation [role=radiogroup]{justify-content:flex-start}}
    </style><div class="fp-brand"><strong>FairPrice</strong> Intelligence<i aria-hidden="true"></i></div>""")

def decision(r,c):
    from core.schema import PAIRS
    cols=st.columns(3,gap="large")
    with cols[0]:
        outcome={'Balanced':'perceived fairness','Maximise acceptance':'willingness to buy','Minimise backlash':'the share who would buy despite finding the price unfair'}[r['s']['goal']]
        if r['status']=='No reliable gain':
            headline=f'The survey does not establish a meaningful improvement in {outcome}.'
        else:
            headline=r['sentence'].replace('change in fair runs','change in perceived fairness runs')
        st.html(f'<section class="fp-ledger"><h3>What the survey suggests</h3><p>{escape(headline)}</p><div class="fp-ci">{escape(r["label"])} evidence · {r["metric"]["n"]} paired responses</div></section>')
    for col,(key,title,unit) in zip(cols[1:],[('fair','Perceived fairness','points'),('accept_top2','Willingness to buy','percentage points')]):
        def fmt(x):
            return (f'{x:.2f} / 5' if key=='fair' else f'{x:.1%}') if math.isfinite(x) else 'Unavailable'
        result=r['result']
        rows=''
        for group,name,color in [('baseline','No explanation','#C4A17C'),('explained',r['s']['wording'],'#D8AF41')]:
            x=result[group][key]['mean']
            width=x*(20 if key=='fair' else 100) if math.isfinite(x) else 0
            rows+=f'<div class="fp-row"><span>{escape(name)}</span><strong>{fmt(x)}</strong></div><div class="fp-track"><div class="fp-fill" style="width:{width}%;background:{color}"></div></div>'
        d=result['change'][key]
        factor=1 if key=='fair' else 100
        ci=f"Paired change <b>{d['mean']*factor:+.2f}</b> {unit}<br>95% interval {d['lo']*factor:+.2f} to {d['hi']*factor:+.2f}"
        with col: st.html(f'<article class="fp-ledger"><h3>{title}</h3>{rows}<div class="fp-ci">{ci}</div></article>')
        if key=='fair' and r['s']['measure']=='fair_comp' and any(r['alpha'][scenario]<c['alpha_min'] for scenario in PAIRS[r['s']['pair']]):
            col.caption('The fairness questions showed low agreement. See How the verdict was reached.')
