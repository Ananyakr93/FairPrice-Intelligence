from pathlib import Path
import pandas as pd
import streamlit as st
import statsmodels.api as sm
from scipy.stats import spearmanr
from core.schema import PAIRS,SCENARIOS
from core.evidence import evidence
from core.rules import primary
from ui.components import table

def show(r,c):
    full=st.session_state.fp_source
    f=full[full.attention_pass] if r['s']['passes'] else full
    m=r['s']['measure']
    tabs=st.tabs(['Paired comparisons','Reliability','Data quality','Associations','Design notes','Downloads'])
    with tabs[0]:
        table(r['evidence'])
        st.caption('C5 and segment tests are not multiplicity adjusted.')
        st.subheader('Verify this output')
        s=r['s']
        delta=r['result']['change']
        metric,point,minimum=primary(s['goal'],delta,c)
        st.write(f"Goal: {s['goal']}. Verdict: {r['status']}. Evidence: {r['label']}.")
        table([dict(metric=metric,minimum_gain=minimum,**point)])
        st.caption('The goal estimate and interval use the selected mix. For backlash the goal is a reduction, so a positive goal estimate means fewer reluctant buyers.')
        st.write('Unweighted paired test for the same outcome')
        table([r['row']])
        st.caption('Binary shares use an exact paired discordance test. Rating changes use the signed-rank test. Holm correction is applied within outcome for the four primary comparisons.')
        settings=c['verdict']
        tol=settings['fairness_drop_tolerance'] if s['goal']=='Maximise acceptance' else settings['accept_drop_tolerance'][s['risk']]
        guard=delta['fair' if s['goal']=='Maximise acceptance' else 'accept_top2']['mean']
        st.write(f"Other-outcome change {guard:+.3f}; lowest allowed {-tol:+.3f}. Minimum effective sample and raw pairs {c['min_effective_n']}. Thin target share {r['info']['thin']:.1%} (limit {c['thin_share_cap']:.1%}). Weighting converged: {r['info']['converged']}.")
        st.write('Groups flagged by the verdict rule: '+(', '.join(r['segments'].loc[r['segments'].protect,'segment']) or 'None'))
        for reason in r['reasons']: st.write(reason)
        tables=[]
        for name,sub in [('All',full),('Attention passes',full[full.attention_pass])]:
            if len(sub): tables.append(evidence(sub,m,c).assign(sample=name))
        table(pd.concat(tables))
    with tabs[1]: table([dict(scenario=k,alpha=v) for k,v in r['alpha'].items()])
    with tabs[2]:
        st.write(f'Raw data rows including repeated headers: {full.attrs["raw_rows"]}. Cleaned rows: {len(full)}. Attention passes: {full.attention_pass.sum()} ({full.attention_pass.mean():.1%}). Dropped for missing mix dimensions: {r["dropped"]}.')
        table([dict(scenario=k,missing=full.iloc[:,i:(g or a)+1].isna().any(axis=1).sum()) for k,(i,a,g) in SCENARIOS.items()])
    with tabs[3]:
        for a,b in PAIRS[:4]:
            data=f[['ps_score','switch_score']].assign(delta=f[m+'_'+b]-f[m+'_'+a]).dropna()
            if len(data)<30: st.info('Fewer than 30 complete responses.'); continue
            st.write(b+' vs '+a)
            rho,p=spearmanr(data.ps_score,data.delta)
            st.caption(f'Spearman rho {rho:.3f}, p {p:.3g}, n {len(data)}')
            fit=sm.OLS(data.delta,sm.add_constant(data[['ps_score','switch_score']])).fit(cov_type='HC3')
            table(pd.concat([fit.params.rename('coefficient'),fit.conf_int().set_axis(['lo','hi'],axis=1)],axis=1).reset_index())
            st.caption(f'R squared {fit.rsquared:.3f}')
    with tabs[4]:
        st.write('The grocery block shows the explained scenario before the unexplained one while the food and travel blocks show the unexplained one first, so the grocery comparison is confounded with order. The survey does not record questionnaire versions A and B. Effects are small. One price level was tested, with one wording per platform except food.')
        if not r['s'].get('uploaded'): st.write('The bundled survey is independently generated synthetic data for demonstration.')
    with tabs[5]:
        from core.report import report
        st.download_button('Cleaned data',full.to_csv(index=False),'cleaned.csv')
        st.download_button('Thresholds',Path('config/thresholds.yaml').read_bytes(),'thresholds.yaml')
        dictionary=full.attrs['header']
        st.download_button('Variable dictionary',pd.DataFrame({'position':range(len(dictionary)),'item':dictionary}).to_csv(index=False),'dictionary.csv')
        st.download_button('Pricing Communication Brief PDF',report(r,c),'Pricing_Communication_Brief.pdf','application/pdf')
