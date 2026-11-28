from core.breakeven import DAYS,contribution
from math import ceil
import pandas as pd
import streamlit as st
from core.abplan import size
from core.breakeven import impact

MESSAGES={
    'No explanation':'Show the updated price without a reason.',
    'Operating costs':'Prices are higher because our operating costs have gone up.',
    'High demand':'Prices are higher because demand is high.'
}

def show(section,s,current):
    if s!=current: st.warning('Inputs changed. Press Analyse to update this scenario.')
    currency=s.get("currency","INR")
    period=s.get("period","Month")
    model=s.get("model","Fixed unit cost")
    u=s['price']/100
    retention=s['retention']/100
    q,p,m=s['q'],s['p'],s['margin']
    st.caption('Planning scenario · Calculations use your assumptions. The survey measured responses at a 30% increase.')
    if section in ('Decision','Business planning'):
        st.subheader('How many orders can we lose before revenue falls?')
        st.write(f'At a {u:.1%} increase, order volume can fall by {1-1/(1+u):.1%} before revenue falls below its original level.')
        cols=st.columns(3)
        cols[0].metric('Manager assumption · Increase',f'{u:.1%}')
        cols[1].metric('Calculated · Revenue break-even',f'{1/(1+u):.1%}')
        cols[2].metric('Manager assumption · Retention',f'{retention:.1%}')
        if p: st.write(f'Order value changes from {currency} {p:,.2f} to {currency} {p*(1+u):,.2f}.')
        if m: st.write(f'At a {m:g}% starting margin, profit breaks even at {(m/100)/contribution(m/100,u,model):.1%} retention, under the {model.lower()} model.')
        if all((q,p,m)):
            revenue,profit=impact(q,p,m/100,retention,u,model)
            st.subheader(f'Calculated impact per {period.lower()}' )
            a,b=st.columns(2)
            a.metric('Revenue change',f'{currency} {revenue:+,.0f}')
            b.metric('Gross profit change',f'{currency} {profit:+,.0f}')
            if section=='Business planning':
                rows=[]
                for rate in sorted({0.5,0.65,0.8,0.9,1.,retention}):
                    rev,gp=impact(q,p,m/100,rate,u,model)
                    rows.append({'Retention (%)':round(rate*100,2),f'Revenue change ({currency})':rev,f'Gross profit change ({currency})':gp})
                st.dataframe(pd.DataFrame(rows),hide_index=True)
        else: st.info('Enter orders per reporting period, average order value and gross margin in Edit scenario for the period impact.')
    if section=='Customer response':
        st.subheader('Customer response has not been measured for this scenario')
        st.write(f"The survey did not test {s['wording'].lower()} at a {s['price']:g}% increase on {s['platform'].lower()}. Use Business planning to design a test, then record the observed responses.")
        st.button('Plan a test in Business planning',on_click=st.session_state.update,args=({'fp_navigation':'Business planning'},))
    if section=='Business planning':
        st.subheader('Message and experiment')
        st.write(s['message'] or MESSAGES[s['wording']])
        if s['wording']=='No explanation':
            st.caption('Compare the current price and the proposed price, both without an explanation.')
        else:
            st.caption('Compare the same proposed price with and without this message.')
        baseline=st.number_input('Observed baseline completion rate (%)',1.,98.,40.,key='plan_baseline')
        delta=st.number_input('Minimum detectable improvement (percentage points)',.5,50.,3.,key='plan_mde')
        try: n=size(baseline/100,delta/100,.05,.8)
        except ValueError as err: st.warning(str(err)); return
        st.write(f'Randomise {n:,} customers per arm. Measure order completion and monitor 14-day repeat rate. Two-sided alpha 0.05, power 80%.')
        if q: st.caption(f'Estimated duration: {ceil(2*n/(q*s["eligible"]/100/DAYS[period]))} days at the selected eligible traffic share.')
    if section=='Evidence':
        st.subheader('Assumptions behind this scenario')
        st.write('Revenue change equals retained orders times the new unit price less original revenue. Gross profit uses the selected cost model. With constant gross margin, per-order profit scales with price. With fixed unit cost, each additional unit of price increases gross profit by the same amount.')
        st.write('The survey supports paired comparisons for high demand across three platforms and operating costs in food delivery, each at 30%. A new price or message requires new observations to estimate customer response.')
        inputs={'Cost model':model,'Reporting period':period,'Currency':currency,'Platform':s['platform'],'Proposed increase (%)':s['price'],'Explanation':s['wording'],'Assumed retention (%)':s['retention'],'Orders per period':q,'Average order value ('+currency+')':p,'Starting margin (%)':m}
        st.table(pd.DataFrame([{'Assumption':k,'Value':str(v) if v is not None else 'Unspecified'} for k,v in inputs.items()]))
