from core.breakeven import DAYS,contribution
from io import BytesIO
from datetime import date
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer
from . import narrative as txt
from .abplan import size
from .breakeven import minimum

def report(r,c):
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,topMargin=30,bottomMargin=30)
    styles=getSampleStyleSheet()
    story=[]
    def line(value,style='BodyText'):
        story.append(Paragraph(escape(str(value)),styles[style]))
    s=r['s']
    line('Pricing Communication Brief','Title')
    line(f"{date.today()} | {s['platform']} | {s['wording']}")
    for dim,targets in s['targets'].items(): line(dim+': '+', '.join(f'{k} {v/sum(targets.values()):.0%}' for k,v in targets.items()))
    line(f"Goal: {s['goal']}. Risk appetite: {s['risk']}. {s.get('currency','INR')} per {s.get('period','Month').lower()}. Cost model: {s.get('model','Fixed unit cost')}.")
    line(r['status'],'Heading2')
    line(r['sentence'])
    line('Evidence: '+r['label']+'. '+txt.FOOT)
    rows=[['Metric','No explanation (95% CI)','Explained (95% CI)','Pairs / effective n']]
    for k in ['fair','accept_top2','reluctant','blocker']:
        a,b=[r['result'][group][k] for group in ['baseline','explained']]
        rows.append([k,*[f"{v['mean']:.2f} ({v['lo']:.2f}, {v['hi']:.2f})" for v in (a,b)],f"{r['metric']['n']} / {r['metric']['effective']:.1f}"])
    story.append(Spacer(1,8))
    story.append(Table(rows,style=TableStyle([('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTSIZE',(0,0),(-1,-1),8)])))
    v=r['result']['explained']['reluctant']
    line(txt.GAUGE.format(gauge=r['gauge'],share=v['mean'],**v))
    line('Segment playbook','Heading2')
    for row in r['segments'].nlargest(3,'share').itertuples(): line(row.segment+' - '+row.action)
    if all(s[k] for k in ('q','p','margin')):
        m=s['margin']/100
        line(f"Profit break-even retention: {m/contribution(m,.3,s.get('model','Fixed unit cost')):.1%}. Illustrative. Based on your assumptions and stated willingness, not a forecast.")
    from numpy import clip
    p=clip(r['result']['baseline']['accept_top2']['mean']*s['factor'],.01,.99)
    dx=r['result']['change']['accept_top2']['mean']
    cfg=c['abtest']
    try:
        n=size(p,dx if dx>=cfg['min_mde'] else cfg['default_mde'],cfg['alpha'],cfg['power'])
        line(f'A/B plan: {n:,} eligible customers per arm. Compare order completion and monitor 14-day repeat rate.')
    except ValueError: line('Edit test assumptions in Test Planner to size the test.')
    line('Limitations','Heading2')
    line(txt.BANNER)
    line('One tested increase. Grocery ordering may affect the comparison. Questionnaire version was not recorded.')
    line('Uploaded data; provenance supplied by uploader.' if s.get('uploaded') else 'The bundled survey is synthetic. Treat these results as illustrative.')
    doc.build(story)
    return buf.getvalue()
