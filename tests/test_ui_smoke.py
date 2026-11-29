import pytest,yaml
from streamlit.testing.v1 import AppTest
from core.engine import analyse
from core.loader import load
from core.report import report
TITLES=['Advisor','Strategy Lab','Risk Radar','Segment Playbook','Switching Exposure','Business Impact','Test Planner','Evidence and Method']
@pytest.fixture(scope='module')
def context():
    f,_=load('data/survey.csv')
    c=yaml.safe_load(open('config/thresholds.yaml'))
    t=yaml.safe_load(open('config/presets.yaml'))['presets']['Student-heavy']
    s=dict(platform='Food delivery',wording='High demand',pair=0,measure='fair_comp',passes=False,targets=t,goal='Balanced',risk='Balanced',q=1000,p=400,margin=20,factor=.7,eligible=100)
    return f,c,analyse(f,s,c)
@pytest.mark.parametrize('title',TITLES)
def test_pages(context,title):
    f,c,r=context
    def runner(title):
        import streamlit as st
        from ui.components import display
        r=st.session_state.get('fp_analysis')
        display(title,r,r['s'] if r else {},st.session_state.get('cfg',{}))
    app=AppTest.from_function(runner,args=(title,),default_timeout=60).run()
    assert not app.exception
    app.session_state['fp_source']=f
    app.session_state['fp_analysis']=r
    app.session_state['cfg']=c
    app.run()
    assert not app.exception
def test_pdf(context):
    _,c,r=context
    from io import BytesIO
    from pypdf import PdfReader
    assert 1<=len(PdfReader(BytesIO(report(r,c))).pages)<=2
def test_entry():
    at=AppTest.from_file('app.py',default_timeout=60).run()
    assert not at.exception
    at.button(key='fp_pStudent-heavy').click().run()
    next(b for b in at.button if b.label=='Analyse').click().run()
    assert not at.exception and at.session_state['fp_analysis']['s']['targets']


@pytest.mark.parametrize('name,planning',[
    ('Food delivery / student customers',False),
    ('Raise a grocery order from ₹600 to ₹672',True),
    ('Travel booking / operating costs',True),
])
def test_demo_navigation(name,planning):
    app=AppTest.from_file('app.py',default_timeout=60).run()
    app.selectbox(key='fp_demo').set_value(name).run()
    next(b for b in app.button if b.label=='Run demo').click().run()
    assert app.session_state['fp_analysis']['s']['planning']==planning
    for section in ['Decision','Customer response','Business planning','Evidence']:
        app.radio(key='fp_navigation').set_value(section).run()
        assert not app.exception
    if planning: assert 'metric' not in app.session_state['fp_analysis']

def test_custom_planning_brief_and_cost_models():
    from core.breakeven import impact
    from ui.review import snapshot,brief
    from pypdf import PdfReader
    from io import BytesIO
    s=dict(platform='Travel booking',wording='High demand',price=20,planning=True,currency='EUR',period='Week',model='Constant gross margin',q=100,p=10,margin=25,retention=90)
    row=snapshot({'s':s})
    assert row['Calculated revenue change']=='+80.00'
    assert row['Calculated gross profit change']=='+20.00'
    assert round(impact(100,10,.25,.9,.2)[1])==155
    assert 'EUR' in PdfReader(BytesIO(brief(row))).pages[0].extract_text()

def test_existing_session_reopens_customer_reactions():
    app=AppTest.from_file('app.py',default_timeout=60).run()
    previous=dict(app.session_state['fp_analysis'])
    expected=previous.pop('raw_counts')
    previous.pop('version')
    app.session_state['fp_analysis']=previous
    app.radio(key='fp_navigation').set_value('Customer response').run()
    assert not app.exception
    restored=app.session_state['fp_analysis']
    assert restored['raw_counts']==expected and restored['s']==previous['s']
    assert app.get('plotly_chart')
    app.radio(key='fp_navigation').set_value('Decision').run()
    assert not app.exception
    why=next(panel for panel in app.expander if panel.label=='How this was calculated')
    assert why.markdown and not why.json

def test_reaction_guidance_is_prose(context):
    f,c,r=context
    def runner():
        import streamlit as st
        from ui.components import display
        r=st.session_state['r']
        display('Risk Radar',r,r['s'],st.session_state['c'])
    app=AppTest.from_function(runner)
    app.session_state['r']=r
    app.session_state['c']=c
    app.run()
    panel=next(p for p in app.expander if p.label=='What the reaction counts mean')
    assert 'headcounts' in panel.markdown[0].value
    assert not panel.get('doc_string')

def test_binary_evidence_matches_tested_outcome(context):
    from scipy.stats import binomtest
    f,c,r=context
    rows=r['evidence'].query("outcome=='accept_top2'")
    assert len(rows)==5
    for entry in rows.itertuples():
        b,a=entry.comparison.split(' vs ')
        diff=f['accept_top2_'+b]-f['accept_top2_'+a]
        moves=diff[diff!=0].dropna()
        assert entry.p==pytest.approx(binomtest(int((moves>0).sum()),len(moves)).pvalue if len(moves) else 1.)

def test_custom_experiment_workflow():
    a=AppTest.from_file('app.py',default_timeout=60).run()
    a.selectbox(key='fp_demo').set_value(next(k for k in a.selectbox(key='fp_demo').options if 'grocery' in k)).run()
    next(b for b in a.button if b.label=='Run demo').click().run()
    a.radio(key='fp_navigation').set_value('Customer response').run()
    assert not any(x.label=='Observed baseline completion rate (%)' for x in a.number_input)
    next(b for b in a.button if b.label=='Plan a test in Business planning').click().run()
    for x in a.number_input:
        if x.label=='Eligible customers': x.set_value(100)
        if x.label=='Customers completing an order': x.set_value(40 if 'Control' in x.key else 45)
    next(b for b in a.button if b.label=='Save observed results').click().run()
    assert not a.exception
    assert any('+5.0 percentage points' in x.value for x in a.markdown)
    assert any('95% interval for treatment minus control' in x.value for x in a.caption)

def test_cost_model_formula_in_business_view(context):
    _,c,r=context
    r={**r,'s':{**r['s'],'model':'Constant gross margin'}}
    def runner():
        import streamlit as st
        from ui.components import display
        r=st.session_state['r']
        display('Business Impact',r,r['s'],st.session_state['c'])
    app=AppTest.from_function(runner)
    app.session_state['r']=r
    app.session_state['c']=c
    app.run()
    assert not app.exception
    assert any('Profit break-even = 1 / (1 + u) = 76.9%' in x.value for x in app.markdown)
