from hashlib import sha256
from io import BytesIO
import json
from xml.sax.saxutils import escape
import pandas as pd
import streamlit as st
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph
from statsmodels.stats.proportion import confint_proportions_2indep
from core.breakeven import impact, contribution

def snapshot(r):
    s=r['s']
    row={'Platform':s['platform'],'Message':s['wording'],'Price increase':f"{s.get('price',30):g}%"}
    row['Analysis']='Manager assumptions' if s.get('planning') else 'Survey comparison'
    row.update({'Currency':s.get('currency','INR'),'Reporting period':s.get('period','Month'),'Cost model':s.get('model','Fixed unit cost')})
    if not s.get('planning'):
        outcome,unit,scale={'Balanced':('Fairness gain','rating points',1),'Maximise acceptance':('Willingness gain','percentage points',100),'Minimise backlash':('Reduction in reluctant buyers','percentage points',100)}[s['goal']]
        mix='; '.join(d+': '+', '.join(f'{k} {v/sum(values.values()):.1%}' for k,v in values.items() if v) for d,values in s['targets'].items())
        row.update({'Customer mix':mix or 'Survey sample','Goal':s['goal'],'Primary metric':outcome,'Unit':unit,'Risk appetite':s['risk'],'Respondents':'Attention passes' if s['passes'] else 'All','Fairness measure':s['measure']})
        v=r['metric']
        row.update({'Survey verdict':r['status'],'Evidence':r['label'],'Primary change (95% CI)':f"{scale*v['mean']:+.3f} ({scale*v['lo']:+.3f}, {scale*v['hi']:+.3f})",'Reluctant share':f"{r['result']['explained']['reluctant']['mean']:.1%}",'Backlash gauge':r['gauge']})
        return row
    u=s['price']/100
    row['Analysis']='Manager assumptions' if s.get('planning') else 'Survey comparison'
    row.update({'Currency':s['currency'],'Period':s['period'],'Cost model':s['model'],'Orders':s['q'],'Average order value':s['p'],'Starting margin (%)':s['margin'],'Assumed retention (%)':s['retention'],'Revenue break-even retention':f'{1/(1+u):.1%}'})
    if s.get('message'): row['Proposed copy']=s['message']
    if s['margin']:
        m=s['margin']/100
        row['Profit break-even retention']=f"{m/contribution(m,u,s['model']):.1%}"
        if s['q'] and s['p']:
            rev,gp=impact(s['q'],s['p'],m,s['retention']/100,u,s['model'])
            row.update({'Calculated revenue change':f'{rev:+,.2f}','Calculated gross profit change':f'{gp:+,.2f}'})
    return row

def brief(row):
    stream=BytesIO()
    styles=getSampleStyleSheet()
    content=[Paragraph('Pricing scenario brief',styles['Title']),Paragraph('Planning estimates use manager assumptions about retention and costs.',styles['BodyText'])]
    for k,v in row.items():
        content.append(Paragraph(f'<b>{escape(k)}</b> &nbsp; {escape(str(v if v is not None else "Unspecified"))}',styles['BodyText']))
    SimpleDocTemplate(stream).build(content)
    return stream.getvalue()

def comparison(r):
    row=snapshot(r)
    with st.expander('Save and compare scenarios'):
        for col,key in zip(st.columns(2),'AB'):
            if col.button('Save as scenario '+key): st.session_state['fp_compare'+key]=row
        saved={k:st.session_state['fp_compare'+k] for k in 'AB' if 'fp_compare'+k in st.session_state}
        if saved:
            frame=pd.DataFrame(saved).fillna('—').astype(str)
            st.dataframe(frame,width='stretch')
            st.download_button('Download comparison CSV',frame.to_csv(),'scenario-comparison.csv')
    if r['s'].get('planning'): st.download_button('Download planning brief',brief(row),'planning-brief.pdf','application/pdf')

def experiments(s):
    scenario_id=sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()[:12]
    with st.expander('Record observed experiment results'):
        st.caption('Observed experiment · Enter comparable counts for the same observation window in both arms.')
        with st.form('experiment_'+scenario_id):
            records=[]
            for col,arm in zip(st.columns(2),['Control','Treatment']):
                with col:
                    st.subheader(arm)
                    n=st.number_input('Eligible customers',min_value=1,key=scenario_id+arm+'eligible')
                    orders=st.number_input('Customers completing an order',min_value=0,key=scenario_id+arm+'orders')
                    repeat=st.number_input('Completers retained at follow-up',min_value=0,key=scenario_id+arm+'repeat')
                    revenue=st.number_input('Observed revenue',min_value=0.,key=scenario_id+arm+'revenue')
                    cost=st.number_input('Observed cost of sales',min_value=0.,key=scenario_id+arm+'cost')
                    records.append((arm,n,orders,repeat,revenue,cost))
            submitted=st.form_submit_button('Save observed results')
        store=st.session_state.setdefault('fp_observations',{})
        if submitted:
            if any(not 0<=repeat<=orders<=n for _,n,orders,repeat,_,_ in records):
                st.error('Retained customers must fit within completers, and completers within eligible customers.')
            else: store[scenario_id]=records
        if scenario_id in store:
            rows=[]
            for arm,n,orders,repeat,rev,cost in store[scenario_id]:
                rows.append({'Arm':arm,'Eligible':n,'Completed':orders,'Retained':repeat,'Revenue':rev,'Cost':cost,'Completion (%)':100*orders/n,'Repeat among completers (%)':100*repeat/orders if orders else None,'Gross margin (%)':100*(rev-cost)/rev if rev else None})
            f=pd.DataFrame(rows)
            st.dataframe(f,hide_index=True)
            st.write(f"Observed completion difference: {rows[1]['Completion (%)']-rows[0]['Completion (%)']:+.1f} percentage points.")
            control,treatment=rows
            lo,hi=confint_proportions_2indep(treatment['Completed'],treatment['Eligible'],control['Completed'],control['Eligible'],method='newcomb',compare='diff')
            st.caption(f"95% interval for treatment minus control: {100*lo:+.1f} to {100*hi:+.1f} percentage points. Assumes independently assigned customers, each counted once.")
            if rows[0]['Completion (%)']>0 and s.get('retention') is not None:
                observed_ratio=100*rows[1]['Completion (%)']/rows[0]['Completion (%)']
                st.write(f"Treatment/control completion ratio at equal traffic: {observed_ratio:.1f}% (assumed order retention {s['retention']:g}%; gap {observed_ratio-s['retention']:+.1f} points). This comparison assumes one order per completing customer.")
            if s.get('margin'): st.caption(f"Manager assumption · Starting gross margin {s['margin']:g}%.")
            if s.get('retention') is not None: st.caption(f"Manager assumption · Order volume retention {s['retention']:g}%. Repeat among completers measures a different outcome.")
            st.download_button('Export experiment results',f.assign(platform=s['platform'],wording=s['wording'],increase_percent=s.get('price',30),currency=s.get('currency','INR'),scenario=scenario_id).to_csv(index=False),'observed-experiment.csv')
            st.caption('Saved in this session. Export the CSV to keep a copy.')
