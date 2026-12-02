import streamlit as st
from core.recommender import generate, rank_with_evidence


def show(analysis, current, config):
    st.subheader('AI Explanation Recommendation Engine')
    st.write('Generate message options for this scenario, then use measured evidence where the survey actually tested a matching explanation.')
    if analysis is None:
        st.info('Choose a scenario and press Analyse to generate tailored explanations.')
        return
    s = analysis['s']
    st.caption('Generated from editable templates; no external LLM call or trained prediction model is used.')
    cols = st.columns(2)
    with cols[0]:
        segment = st.selectbox('Customer profile', ['All customers', 'Price-sensitive', 'Frequent users', 'Students', 'Working professionals'], key='rec_segment')
        reason = st.selectbox('Reason for increase', ['Operational costs', 'Service quality', 'Transparency and empathy', 'Customer benefit'], key='rec_reason')
    with cols[1]:
        objective = st.selectbox('Business goal', ['Improve willingness to buy', 'Build trust', 'Explain the change clearly'], key='rec_goal')
        tone = st.selectbox('Preferred tone', ['Empathetic', 'Transparent', 'Benefit-oriented', 'Neutral'], key='rec_tone')
    # Keep values aligned to current scenario; a planning scenario can be explored
    # before analysis as well, while changes to inputs remain visibly stale.
    increase = float(s.get('price', 30))
    platform = s.get('platform', 'Food delivery')
    st.caption(f'Scenario: {platform} · {increase:g}% price increase · {segment} · {objective}')
    candidates = generate(platform, increase, segment, reason, objective)
    rows = rank_with_evidence(candidates, analysis, platform, increase)
    # With no measured message outcomes, use the user's chosen explanation
    # rationale to put the closest draft first; this is not outcome ranking.
    ranked = sorted(rows, key=lambda row: row['candidate'].category != reason)
    st.markdown('### Recommended explanations')
    if any(row['measured'] for row in ranked):
        st.caption('Generated variants remain unmeasured; survey scores are not transferred to different text.')
    for index, row in enumerate(ranked, start=1):
        candidate = row['candidate']
        title = 'Closest match to your selected reason' if index == 1 else f'Option {index}'
        with st.container(border=True):
            st.markdown(f'**{title} · {candidate.category}**')
            st.caption(f'Tone: {candidate.tone}')
            st.write(candidate.text)
            if row['measured']:
                st.metric('Observed survey willingness', f"{row['willingness']:.1%}")
                lo, hi = row['interval']
                st.caption(f'95% interval: {lo:.1%} to {hi:.1%}. This is stated willingness in the survey, not a purchase prediction.')
            else:
                st.caption('Willingness score: not measured')
    st.markdown('### Next step')
    st.write('Choose two messages and compare them in a randomized customer test. Measure completed orders and track repeat purchases as a guardrail.')
    st.caption('Customer segment and tone personalize the draft. They do not affect scores because this project has no trained model for those effects.')
