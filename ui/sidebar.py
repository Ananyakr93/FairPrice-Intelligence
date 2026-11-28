import json
import streamlit as st
from core.schema import CATEGORIES
from core.loader import load,band
from core.engine import analyse
import hashlib

ANALYSIS_VERSION = 3

@st.cache_data(show_spinner=False)
def _cached_survey(version,digest,snapshot,_frame,c):
    return {**analyse(_frame,json.loads(snapshot),c), 'version':version}

def cached(digest,snapshot,frame,c):
    return _cached_survey(ANALYSIS_VERSION,digest,snapshot,frame,c)

def reset():
    for k in list(st.session_state):
        if k.startswith('fp_'): del st.session_state[k]

def preset(values):
    st.session_state.fp_advanced=True
    for d,cats in CATEGORIES.items():
        for cat in cats: st.session_state['fp_'+d+cat]=float(values.get(d,{}).get(cat,0))

DEMOS={
    'Food delivery / student customers':('Food delivery','Operating costs',30.,'Student-heavy',1000,400.,20.,80.),
    'Raise a grocery order from ₹600 to ₹672':('Quick commerce','High demand',12.,'Frequent users',5000,600.,18.,90.),
    'Travel booking / operating costs':('Travel booking','Operating costs',20.,'Occasional users',800,4500.,25.,85.)
}

def load_demo(name,presets):
    platform,wording,price,mix,q,p,m,r=DEMOS[name]
    preset(presets[mix])
    st.session_state.update(fp_platform=platform,fp_wording=wording,fp_price=price,fp_q=q,fp_p=p,fp_margin=m,fp_retention=r)
    st.session_state.update(fp_run_demo=True,fp_currency='INR',fp_period='Month',fp_model='Fixed unit cost',fp_factor=.7,fp_eligible=100)
    st.session_state.fp_passes=False
    st.session_state.fp_goal='Balanced'
    st.session_state.fp_risk='Balanced'

def render_sidebar(full,c,presets):
    st.header('Scenario builder')
    demo=st.selectbox('Demo scenario',list(DEMOS),key='fp_demo')
    st.button('Run demo',on_click=load_demo,args=(demo,presets))
    platform=st.radio('Platform',['Food delivery','Quick commerce','Travel booking'],key='fp_platform')
    price=st.number_input('Price increase (%)',min_value=0.0,value=30.0,step=1.0,key='fp_price')
    wording=st.selectbox('Wording to evaluate',['High demand','Operating costs','No explanation','Custom message'],key='fp_wording')
    message=st.text_area('Proposed customer message',key='fp_message') if wording=='Custom message' else ''
    tested=price==30 and (wording=='High demand' or (wording=='Operating costs' and platform=='Food delivery'))
    retention=None
    if not tested:
        st.caption('Planning scenario. Enter an assumed retention rate to explore break-even and prepare a test.')
        retention=st.number_input('Assumed retained orders (%)',0.0,100.0,80.0,key='fp_retention')
    pair={'Food delivery':int(wording=='Operating costs'),'Quick commerce':2,'Travel booking':3}[platform]
    targets={}
    sliders={}
    advanced=False
    if tested:
        with st.expander('Advanced weighting and sample presets'):
            advanced=st.toggle('Custom category weights',key='fp_advanced')
            if advanced:
                for d,cats in CATEGORIES.items():
                    st.markdown('**'+d.replace('_',' ').title()+'**')
                    values={k:st.number_input(k,min_value=0.,key='fp_'+d+k) for k in cats}
                    if sum(values.values()): targets[d]=values
            else:
                for d,name in [('ps_band','price-sensitive'),('switch_band_platform','able to switch apps easily')]:
                    sliders[d]=st.slider('Share of customers '+name+' (%)',0,100,50,key='fp_slider'+d,on_change=lambda d=d:st.session_state.update({'fp_touch'+d:True}))
            for name,values in presets.items(): st.button(name,on_click=preset,args=(values,),key='fp_p'+name)
    goal=st.selectbox('Business goal',['Balanced','Maximise acceptance','Minimise backlash'],key='fp_goal')
    risk=st.selectbox('Risk appetite',['Balanced','Conservative','Aggressive'],key='fp_risk')
    with st.expander('Optional business numbers'):
        currency=st.selectbox('Currency',['INR','USD','EUR','GBP','CAD','AUD','JPY'],key='fp_currency')
        period=st.selectbox('Reporting period',['Month','Week','Quarter','Year'],key='fp_period')
        model=st.selectbox('Cost model',['Fixed unit cost','Constant gross margin'],key='fp_model')
        q=st.number_input('Orders per reporting period',min_value=1,value=None,key='fp_q')
        p=st.number_input(f'Average order value ({currency})',min_value=.01,value=None,key='fp_p')
        margin=st.number_input('Gross margin (%)',min_value=.01,max_value=99.99,value=None,key='fp_margin')
        factor=st.slider('Stated-to-actual factor',.4,1.,.7,.1,key='fp_factor')
        eligible=st.slider('Eligible orders (%)',1,100,100,key='fp_eligible')
    with st.expander('Analysis options'):
        measure=st.radio('Fairness measure',['Composite of three items','Single item: feels fair'],key='fp_measure')
        passes=st.checkbox('Attention-check passers only',key='fp_passes')
        upload=st.file_uploader('Replace survey CSV',type='csv',key='fp_upload')
        if upload:
            try:
                candidate,warnings=load(upload)
                st.session_state.fp_data=candidate
                for msg in warnings: st.warning(msg)
            except (ValueError,UnicodeError) as err: st.error(str(err))
    full=st.session_state.get('fp_data',full)
    if tested and not advanced:
        f=full[full.attention_pass] if passes else full
        for d,v in sliders.items():
            if not st.session_state.get('fp_touch'+d): continue
            cats=CATEGORIES[d]
            bands=f.ps_band if d=='ps_band' else band(f[{'Food delivery':42,'Quick commerce':44,'Travel booking':43}[platform]],cats)
            counts=[(bands==k).sum() for k in cats[:2]]
            targets[d]={k:(100-v)*count/sum(counts) if sum(counts) else (100-v)/2 for k,count in zip(cats,counts)}
            targets[d][cats[-1]]=v
    s=dict(platform=platform,wording=wording,pair=pair,measure='fair_comp' if measure.startswith('Composite') else 'fair_item',passes=passes,targets=targets,goal=goal,risk=risk,q=q,p=p,margin=margin,factor=factor,eligible=eligible,price=price)
    digest=hashlib.sha256(full.to_csv(index=False).encode()).hexdigest()
    s['dataset']=digest
    s.update(currency=currency,period=period,model=model,uploaded='fp_data' in st.session_state,planning=not tested,retention=retention,message=message)
    if st.button('Analyse',type='primary',disabled=wording=='Custom message' and not message.strip()) or st.session_state.pop('fp_run_demo',False):
        try:
            with st.spinner('Comparing paired survey responses…'):
                st.session_state.fp_analysis={'s':s} if not tested else cached(digest,json.dumps(s,sort_keys=True),full,c)
                st.session_state.fp_source=full
        except ValueError as err: st.error(str(err))
    st.button('Reset',on_click=reset)
    return s
