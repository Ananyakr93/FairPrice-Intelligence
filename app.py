from pathlib import Path
import yaml
import streamlit as st
from core.config import validate
from core.loader import load
from ui.sidebar import render_sidebar
from ui.components import display

st.set_page_config(page_title='FairPrice Intelligence',layout='wide')
root=Path(__file__).resolve().parent
@st.cache_data
def shipped():
    return load(root/'data/survey.csv')

try:
    frame,warnings=shipped()
    c=yaml.safe_load((root/'config/thresholds.yaml').read_text())
    validate(c)
    presets=yaml.safe_load((root/'config/presets.yaml').read_text())['presets']
except (OSError,ValueError,KeyError,yaml.YAMLError) as err:
    st.error('Could not load survey or settings: '+str(err))
    st.stop()

from ui.design import chrome
from ui.sidebar import ANALYSIS_VERSION, cached
import json

brand, navigation = st.columns([1,2],vertical_alignment="center")
with brand: chrome()
groups={
    'Decision':['Advisor','Strategy Lab','Explanation Recommender','FairPrice AI Copilot'],
    'Customer response':['Risk Radar','Segment Playbook','Switching Exposure'],
    'Business planning':['Business Impact','Test Planner'],
    'Evidence':['Evidence and Method']
}
section=navigation.radio('Workspace',list(groups),horizontal=True,key='fp_navigation',label_visibility='collapsed')
heading,edit=st.columns([4,1],vertical_alignment='center')
heading.subheader(section)
with edit.popover('Edit scenario',width='stretch'):
    for msg in warnings: st.warning(msg)
    current=render_sidebar(frame,c,presets)
if 'fp_analysis' not in st.session_state:
    with st.spinner('Preparing survey results…'):
        st.session_state.fp_analysis=cached(current['dataset'],json.dumps(current,sort_keys=True),frame,c)
        st.session_state.fp_source=frame
r=st.session_state.fp_analysis
s=r['s']
if not s.get('planning') and (r.get('version')!=ANALYSIS_VERSION or 'raw_counts' not in r):
    source=st.session_state.get('fp_source')
    if source is None:
        st.info('Press Analyse to restore the results from your selected survey.')
        st.stop()
    with st.spinner('Updating the saved survey results…'):
        r=cached(s['dataset'],json.dumps(s,sort_keys=True),source,c)
        st.session_state.fp_analysis=r
heading.caption(f"{s['platform']} · {s['wording']} · {s['price']:g}% increase")
from ui.review import comparison, experiments
if s.get('planning'):
    from ui.planning import show
    if section=='Decision':
        title=st.radio('View',groups[section],horizontal=True,label_visibility='collapsed',key='fp_decision_view')
        if title=='FairPrice AI Copilot':
            from ui.copilot import show as show_copilot
            show_copilot(r)
        else:
            show(section,s,current)
            comparison(r)
    else:
        show(section,s,current)
    if section=='Business planning': experiments(s)
    st.stop()
options=groups[section]
title=st.radio('View',options,horizontal=True,label_visibility='collapsed',format_func=lambda x:{'Advisor':'Overview','Risk Radar':'Customer reactions','Segment Playbook':'Customer groups','Switching Exposure':'Switching behaviour'}.get(x,x)) if len(options)>1 else options[0]
if title=='Explanation Recommender':
    from ui.recommender import show
    show(r,current,c)
elif title=='FairPrice AI Copilot':
    from ui.copilot import show
    show(r)
else: display(title,r,current,c)
if title=="Test Planner": experiments(s)


