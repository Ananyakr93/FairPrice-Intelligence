from core.breakeven import DAYS,contribution
import math
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from scipy.stats import spearmanr
import statsmodels.api as sm
from core import narrative as txt
from core.schema import SCENARIOS,PAIRS
from core.evidence import label
from core.breakeven import impact,minimum
from core.abplan import size

def table(rows):
    st.dataframe(pd.DataFrame(rows).rename(columns={'lo':'95% CI low','hi':'95% CI high','effective':'Effective n'}),width='stretch',hide_index=True)

def display(title,r,current,c):
    from ui.design import decision
    if r is None:
        st.info('Set your customer mix in the sidebar and press Analyse.')
        return
    s=r['s']
    if title=='Advisor':
        decision(r)
    source_note=('Survey observation · Uploaded survey; provenance supplied by uploader.' if s.get('uploaded') else 'Demonstration survey · All bundled responses are synthetic. Results are illustrative.')
    st.caption(f"{r['metric']['n']} paired responses · {source_note}" if title=='Advisor' else source_note)
    if current!=s: st.warning('Inputs changed since the last analysis. Press Analyse.')
    a,b=PAIRS[s['pair']]
    weak=[k for k in [a,b] if r['alpha'][k]<c['alpha_min']]
    for category,share in r['info']['uncovered'].items():
        st.warning(f'{category} has no respondents. Its {share:.1%} target share was excluded.')
    result=r['result']
    seg=r['segments']
    if title=='Advisor':

        reading_title='How this was calculated'
        outcome={'Balanced':'fairness gain','Maximise acceptance':'increase in willingness to buy','Minimise backlash':'reduction in reluctant buyers'}[s['goal']]
        point=r['metric']
        scale,unit=(1,'rating points') if s['goal']=='Balanced' else (100,'percentage points')
        reading=(f"The {s['goal'].lower()} goal uses the {outcome}. With the {s['wording'].lower()} explanation, the estimated gain is {point['mean']*scale:+.2f} {unit} "
                 f"(95% interval {point['lo']*scale:+.2f} to {point['hi']*scale:+.2f}), based on {point['n']} paired responses. "
                 "An interval spanning zero allows for either direction of change.")
    elif title=='Strategy Lab':
        reading_title='How to compare the explanations'
        reading=f"For {s['platform'].lower()}, each row compares the same respondents under the two wordings named in that row. A positive change favours the first wording listed. Fairness uses rating points; a willingness change of 0.10 means ten percentage points. Credibility measures how many respondents believed the reason."
        rows=[]
        for name,res in r['strategy'].items():
            for k in ('fair','accept_top2'):
                ev=r['evidence']
                row=ev[(ev.comparison==name)&(ev.outcome==(s['measure'] if k=='fair' else 'accept_top2'))].iloc[0]
                rows.append(dict(comparison=name,metric=k,label=label({**row.to_dict(),**res['change'][k]},c),**res['change'][k]))
        names={'food_none':'Food delivery without an explanation','food_dem':'Food delivery with high demand','food_cost':'Food delivery with operating costs','groc_none':'Quick commerce without an explanation','groc_dem':'Quick commerce with high demand','trav_none':'Travel booking without an explanation','trav_dem':'Travel booking with high demand'}
        for row in rows:
            row['comparison']=' vs '.join(names[part] for part in row['comparison'].split(' vs '))
            row['metric']={'fair':'Fairness (points)','accept_top2':'Willingness to buy (share)'}[row['metric']]
        table(rows)
        frame=pd.DataFrame(rows)
        frame['upper']=frame.hi-frame['mean']
        frame['lower']=frame['mean']-frame.lo
        for metric,group in frame.groupby('metric',sort=False):
            fig=px.bar(group,x='mean',y='comparison',orientation='h',error_x='upper',error_x_minus='lower',labels={'mean':metric,'comparison':''},title=metric)
            if 'share' in metric: fig.update_xaxes(tickformat='.0%')
            st.plotly_chart(fig,width='stretch')
        st.subheader('Explanation credibility')
        table([dict(comparison=names[k.split(' vs ')[0]],**v['explained']['genuine_top2']) for k,v in r['strategy'].items() if k.endswith('none')])
        st.caption('A reason that customers do not believe is a risk.')
        st.caption(txt.UNTESTED)
    elif title=='Risk Radar':
        reading_title='What the reaction counts mean'
        before=result['baseline']['reluctant']['mean']
        after=result['explained']['reluctant']['mean']
        reading=f"Without an explanation, {before:.1%} of the selected mix rated the price unfair yet said they would buy. With {s['wording'].lower()}, that share was {after:.1%}. The headcounts are actual survey responses; the percentages account for your mix settings."
        st.subheader('Who would still buy despite finding the increase unfair?')
        names={'baseline':'No explanation','explained':s['wording']}
        chart,interpretation=st.columns([2,1],gap='large')
        observations=[]
        for group,name in names.items():
            v=result[group]['reluctant']
            observations.append({'Wording':name,'Share':v['mean'],'Responses':f"{v['mean']:.1%} · {r['raw_counts'][group]} of {v['n']} respondents"})
        fig=px.bar(pd.DataFrame(observations),x='Share',y='Wording',color='Wording',text='Responses',orientation='h',color_discrete_sequence=['#A99D90','#D8AF41'])
        fig.update_traces(textposition='outside',cliponaxis=False)
        fig.update_layout(showlegend=False,height=190,margin=dict(t=5,b=25,l=5,r=155),xaxis=dict(tickformat='.0%',range=[0,max(.1,max(x['Share'] for x in observations)*1.1)]),yaxis_title=None,xaxis_title=None)
        chart.plotly_chart(fig,width='stretch')
        interpretation.write('These respondents said they would buy even though they rated the increase unfair.')
        interpretation.caption('Percentages reflect the selected customer mix. Counts show individual survey responses.')
        with st.expander('All customer reactions'):
            labels={'reluctant':'Unfair, would buy','blocker':'Fair, would decline','fair_accept':'Fair, would buy','unfair_reject':'Unfair, would decline','mixed':'Other or neutral'}
            table([dict(Wording=name,Reaction=desc,**result[group][key]) for group,name in names.items() for key,desc in labels.items()])
        for k,template in [('reluctant',txt.GAUGE),('blocker',txt.BLOCKERS)]:
            v=result['explained'][k]
            st.write(template.format(gauge=r['gauge'],share=v['mean'],**v))
        table([dict(change=k,**result['change'][k]) for k in ['reluctant','blocker']])
        if 'reluctant' in seg: st.bar_chart(seg.dropna(subset=['reluctant']).sort_values('reluctant'),x='segment',y='reluctant',horizontal=True)
        st.caption('Insufficient segments: '+', '.join(seg.loc[seg.n<c['min_cell_n'],'segment']))
    elif title=='Segment Playbook':
        reading_title='How to interpret a customer group'
        reading=f"Each row compares responses within one group. Groups with fewer than {c['min_cell_n']} respondents have too little data for an action. A respondent can appear in several tables, for example under both age and occupation. Compare groups within each table."
        for d,group in seg.groupby('dimension'):
            st.subheader(d.replace('_',' ').title())
            st.caption('Target share' if d in s['targets'] else 'Sample share')
            table(group)
        for col,name,mask in zip(st.columns(2),['Who to message','Who to protect'],[seg.action.str.startswith('Show'),seg.protect]):
            col.write(name)
            col.write(', '.join(seg.loc[mask,'segment']) or 'No qualifying segments.')
        st.code('Prices are higher because '+('our operating costs have gone up.' if s['pair']==1 else 'demand is high.'))
        st.caption('Secondary material: Complaint material reviewed for this project highlights discount and offer issues and hidden or unexpected charges. If you explain a price rise, avoid surprise fees.')
    elif title=='Switching Exposure':
        reading_title='Who counts as an at-risk accepter?'
        v=r['switch']['At-risk accepters']
        reading=f"For {s['platform'].lower()}, {v['mean']:.1%} of the selected mix met all three conditions: they rated the explained increase unfair, said they would still buy, and reported that switching apps was easy. Actual departures would need follow-up data."
        st.metric('Would buy, find it unfair and can switch easily',f"{v['mean']:.1%}")
        st.caption(f"95% interval {v['lo']:.1%} to {v['hi']:.1%} · {v['n']} survey responses")
        table([dict(measure=k,**v) for k,v in r['switch'].items()])
        st.write('At-risk accepters: These customers would buy now, find it unfair, and could switch easily. This is descriptive and not a churn forecast.')
    elif title=='Business Impact':
        st.info('Illustrative. Based on your assumptions and stated willingness, not a forecast.')
        missing=[name for key,name in [('q','orders per reporting period'),('p','average order value'),('margin','gross margin')] if s[key] is None]
        if missing: st.write('Enter '+', '.join(missing)+' and press Analyse.'); return
        m=s['margin']/100
        u=c['business']['uplift']
        model=s.get('model','Fixed unit cost')
        st.caption(f"Calculated · {s.get('currency','INR')} per {s.get('period','Month').lower()} · {model}")
        formula='1 / (1 + u)' if model=='Constant gross margin' else 'm / (m + u)'
        st.write(f'Revenue break-even = 1 / (1 + u) = {1/(1+u):.1%}. Profit break-even = {formula} = {m/contribution(m,u,model):.1%}.')
        if model=='Fixed unit cost': st.caption('Revenue change = Q × P × [r × (1 + u) − 1]. Profit change = Q × P × [r × (m + u) − m]. Unit costs held constant.')
        reading_title='How to interpret the break-even table'
        reading=f"Under the {model.lower()} model and a {m:.1%} starting margin, retaining {m/contribution(m,u,model):.1%} of orders preserves gross profit. Compare the low and high retention assumptions with that threshold. The grid shows how changing the conversion factor changes profit per {s.get('period','Month').lower()}."
        rows=[]
        grid=[]
        for k in ['baseline','explained']:
            v=result[k]
            y=v['accept_top2']['mean']
            low=y*s['factor']
            high=(y+v['undecided']['mean'])*s['factor']
            for name,ret in [('low',low),('high',high)]:
                rev,profit=impact(s['q'],s['p'],m,ret,u,model)
                rows.append(dict(strategy=k,case=name,retention=ret,revenue_change=rev,profit_change=profit,status='Above break-even' if low>=m/contribution(m,u,model) else 'Below break-even' if high<m/contribution(m,u,model) else 'Straddles break-even'))
            x=m/contribution(m,u,model)/y if y>0 else None
            if x is not None: st.write(k+f': The survey acceptance only reaches profit break-even if stated willingness converts to real retention at a factor of at least {x:.2f}. '+('Even a factor of 1.0 is not enough.' if x>1 else ''))
            for factor in np.round(np.arange(.4,1.01,.1),2): grid.append(dict(strategy=k,factor=factor,profit=impact(s['q'],s['p'],m,y*factor,u,model)[1]))
        table(rows)
        st.dataframe(pd.DataFrame(grid).pivot(index='factor',columns='strategy',values='profit').style.format('{:+,.2f}'),width='stretch')
    elif title=='Test Planner':
        base=result['baseline']['accept_top2']['mean']
        dx=result['change']['accept_top2']['mean']
        if dx<=0: st.write('The observed acceptance change is zero or negative. The default MDE is used.')
        cfg=c['abtest']
        p=st.number_input('Baseline completion rate',.01,.99,float(np.clip(base*s['factor'],.01,.99)))
        mde=st.number_input('Minimum detectable change',cfg['min_mde'],.98,float(dx if dx>=cfg['min_mde'] else cfg['default_mde']),format='%.3f')
        alpha=st.number_input('Alpha',.001,.5,cfg['alpha'],format='%.3f')
        power=st.number_input('Power',.5,.999,cfg['power'])
        try: n=size(p,mde,alpha,power,cfg['min_mde'])
        except ValueError as err: st.warning(str(err)); return
        reading_title='What the test size means'
        reading=f"With a baseline completion rate of {p:.1%}, this plan needs {n:,} customers in each arm ({2*n:,} total) to detect a rise to {p+mde:.1%} with {power:.0%} power at alpha {alpha:g}. Duration depends on eligible traffic."
        duration=math.ceil(2*n/(s['q']*s['eligible']/100/DAYS[s.get('period','Month')])) if s['q'] else 'Enter orders per reporting period'
        brief=f"## Test plan\n\nHypothesis: {s['wording']} changes completion relative to no explanation on {s['platform']}. Randomise eligible customers equally between these arms.\n\nPrimary metric: order completion rate. Guardrail: 14-day repeat rate.\n\nBaseline {p:.1%}, MDE {mde:.1%}, alpha {alpha}, power {power}. {n:,} per arm. Estimated days: {duration}.\n\nThe test measures actual completion and repeat behaviour. The survey measures stated willingness."
        st.markdown(brief)
        st.download_button('Download test brief',brief,'test-plan.md')
    else:
        reading_title='Which evidence supports this comparison?'
        reading=f"For {s['platform'].lower()} with {s['wording'].lower()}, open Verify this output in Paired comparisons to find the evidence row used for the verdict. Those tests use unweighted survey pairs. The sensitivity table shows how the estimates change when only attention-check passers are included."
        from ui.evidence_page import show
        show(r,c)
    with st.expander(reading_title):
        st.write(reading)
        if title=='Advisor':
            for reason in r['reasons']:
                st.write(reason)
            if s['targets']:
                st.caption(f"Customer-mix weighting used {r['metric']['n']} paired responses, with an effective sample size of {r['metric']['effective']:.1f}.")
            else:
                st.caption(f"The survey sample was used as collected. {r['metric']['n']} paired responses contributed to this comparison.")
            if r['influence']:
                st.bar_chart(pd.Series(r['influence']).sort_values(key=abs),horizontal=True)
                st.caption('Change in the primary metric when only this customer dimension is reweighted.')
        if title=='Advisor' and weak and s['measure']=='fair_comp':
            names={a:s['platform']+' without an explanation',b:s['platform']+' with '+s['wording'].lower()}
            st.caption('Agreement among the three fairness questions was low for '+', '.join(names[k] for k in weak)+'. Select single-item fairness in Analysis options to compare.')

    if title=='Advisor':
        from ui.review import comparison
        comparison(r)
