import math
import streamlit as st

def chrome():
    st.html("""<style>
    [data-testid="stHeader"]{display:none!important}
    [data-testid="stMainBlockContainer"]{width:100%;max-width:none;padding:30px 60px 2rem}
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
    @media(max-width:700px){.st-key-fp_navigation [role=radiogroup]{justify-content:flex-start}}
    </style><div class="fp-brand"><strong>FairPrice</strong> Intelligence<i aria-hidden="true"></i></div>""")


def decision(r):
    scenario = r['s']
    message = f"the {scenario['wording'].lower()} message for {scenario['platform'].lower()}"
    headlines = {
        'Explain': f'The survey supports using {message}.',
        'Explain but protect': f'Test {message} before a wider rollout.',
        'Inconclusive': f'More evidence is needed to judge {message}.',
        'No reliable gain': f'The survey gives little reason to use {message}.',
    }
    st.subheader(headlines[r['status']])
    result = r['result']
    rows = []
    for key, name in [('fair', 'Perceived fairness'), ('accept_top2', 'Willingness to buy')]:
        fairness = key == 'fair'
        def level(group):
            value = result[group][key]['mean']
            if not math.isfinite(value):
                return 'Unavailable'
            return f'{value:.2f} / 5' if fairness else f'{value:.1%}'

        scale, unit = (1, 'points') if fairness else (100, 'percentage points')
        delta = result['change'][key]
        mean, lo, hi = (delta[field] * scale for field in ('mean','lo','hi'))
        rows.append({
            'Measure': name,
            'No explanation': level('baseline'),
            scenario['wording']: level('explained'),
            'Change': f'{mean:+.2f} {unit}' if math.isfinite(mean) else 'Unavailable',
            '95% interval for change': f'{lo:+.2f} to {hi:+.2f} {unit}' if math.isfinite(lo) and math.isfinite(hi) else 'Unavailable',
        })
    st.dataframe(rows, hide_index=True, width='stretch')
