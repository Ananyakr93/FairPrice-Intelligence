import os
import streamlit as st
from core.copilot import ask, dashboard_context, load_project_env

load_project_env()


def show(analysis):
    st.subheader('FairPrice AI Copilot')
    st.write('Ask a pricing question in your own words. The response uses the current scenario, survey estimates, customer mix, and business assumptions where available.')
    question = st.text_area(
        'Your question',
        placeholder='We are increasing food delivery prices by 25%. Our customers are highly price-sensitive. What should we do?',
        height=110,
        key='fp_copilot_question',
    )
    configured = bool(os.getenv('GROQ_API_KEY') or os.getenv('FAIRPRICE_LLM_API_KEY') or os.getenv('OPENAI_API_KEY'))
    if configured:
        provider = 'Groq' if os.getenv('GROQ_API_KEY') else 'configured OpenAI-compatible provider'
        st.caption(f'{provider} enabled. The question and aggregate dashboard results are sent to the configured provider. Respondent-level survey rows are not sent.')
    else:
        st.caption('Groq API key not configured. Add a free Groq API key as GROQ_API_KEY to enable LLM responses; until then, the copilot uses a dashboard-grounded local response.')
    if st.button('Ask FairPrice AI', type='primary', disabled=not question.strip(), key='fp_ask_copilot'):
        context = dashboard_context(analysis) if analysis else {'scenario': {}, 'evidence_status': 'Unavailable', 'business_assumptions': {}, 'willingness': {}, 'switching_exposure': {}}
        with st.spinner('Preparing a grounded recommendation…'):
            answer, source = ask(question.strip(), context)
        st.session_state.fp_copilot_answer = answer
        st.session_state.fp_copilot_source = source
    if st.session_state.get('fp_copilot_answer'):
        st.markdown('### AI recommendation' if st.session_state.get('fp_copilot_source') == 'llm' else '### Dashboard-grounded recommendation')
        st.markdown(st.session_state.fp_copilot_answer)
    st.caption('Recommendations distinguish observed survey responses from assumptions. Survey willingness is not a forecast of actual purchases.')
