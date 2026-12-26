"""Generate the submission PDF from verified output files."""
from pathlib import Path
import json, html
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.units import mm
from prepare import ROOT,OUT,ensure_outputs
from analyze import QUERIES
from reportlab.graphics.shapes import Drawing, Rect, Line, String, Circle
ensure_outputs()

D=ROOT; D.mkdir(parents=True,exist_ok=True)
PDF=D/'Zippto_Night_Owl_Report.pdf'
navy=colors.HexColor('#142B3C'); teal=colors.HexColor('#087F8C'); muted=colors.HexColor('#4C6473'); pale=colors.HexColor('#F0F6F8'); red=colors.HexColor('#B34F33')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='Kicker',fontName='Helvetica-Bold',fontSize=9.5,leading=13,textColor=teal,spaceAfter=8))
styles.add(ParagraphStyle(name='H',fontName='Helvetica-Bold',fontSize=26,leading=30,textColor=navy,spaceAfter=10))
styles.add(ParagraphStyle(name='S',fontName='Helvetica-Bold',fontSize=14,leading=18,textColor=navy,spaceBefore=11,spaceAfter=5))
styles.add(ParagraphStyle(name='B',fontName='Helvetica',fontSize=10.6,leading=15,textColor=navy,spaceAfter=8))
styles.add(ParagraphStyle(name='Tiny',fontName='Helvetica',fontSize=8.8,leading=12,textColor=muted))
styles.add(ParagraphStyle(name='Cell',fontName='Helvetica',fontSize=9.1,leading=12,textColor=navy))
styles.add(ParagraphStyle(name='HeadCell',fontName='Helvetica-Bold',fontSize=9.1,leading=12,textColor=colors.white))
styles.add(ParagraphStyle(name='SQL',fontName='Courier',fontSize=9.5,leading=13,textColor=navy,wordWrap='CJK'))
styles.add(ParagraphStyle(name='Big',fontName='Helvetica-Bold',fontSize=21,leading=25,textColor=teal))
styles.add(ParagraphStyle(name='Loss',fontName='Helvetica-Bold',fontSize=21,leading=25,textColor=red))
story=[]
def p(text,style='B'):return Paragraph(text,styles[style])
def add(text,style='B'):story.append(p(text,style))
def sec(text):add(text,'S')
def page(k,title,sub=None):
    add(k.upper(),'Kicker');add(title,'H')
    if sub:add(sub)
def table(headers,rows,widths,sql_col=None):
    cells=[[p(html.escape(str(x)),'HeadCell') for x in headers]]
    for row in rows:cells.append([p(html.escape(str(x)),'SQL' if j==sql_col else 'Cell') for j,x in enumerate(row)])
    t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,pale]),
                           ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),13 if sql_col is not None else 8),('BOTTOMPADDING',(0,0),(-1,-1),13 if sql_col is not None else 8),
                           ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
                           ('LINEBELOW',(0,0),(-1,0),.6,teal)]))
    story.append(t);story.append(Spacer(1,8))
def br():story.append(PageBreak())
def chart_line(xs, ys, lows, highs, ymin, ymax, ylabel, yticks, height=140, forecast_start=None):
    W=510; H=height; left=46; right=12; bottom=22; top=15
    g=Drawing(W,H); ww=W-left-right; hh=H-bottom-top
    x=lambda i:left+ww*i/max(1,len(xs)-1)
    y=lambda v:bottom+(v-ymin)/(ymax-ymin)*hh
    for v in yticks:
        g.add(Line(left,y(v),W-right,y(v),strokeColor=colors.HexColor('#CCD9E0'),strokeWidth=.45))
        g.add(String(left-6,y(v)-3,f'{v:g}',fontName='Helvetica',fontSize=8.5,fillColor=muted,textAnchor='end'))
    g.add(String(1,H-9,ylabel,fontName='Helvetica-Bold',fontSize=8.5,fillColor=navy))
    for i,week in enumerate(xs):
        g.add(String(x(i),5,str(week),fontName='Helvetica',fontSize=8.5,fillColor=muted,textAnchor='middle'))
        if lows[i] is not None:
            g.add(Line(x(i),y(lows[i]),x(i),y(highs[i]),strokeColor=teal,strokeWidth=1.2))
            for v in [lows[i],highs[i]]: g.add(Line(x(i)-3,y(v),x(i)+3,y(v),strokeColor=teal,strokeWidth=1.2))
        if i:
            g.add(Line(x(i-1),y(ys[i-1]),x(i),y(ys[i]),strokeColor=teal,strokeWidth=1.6,strokeDashArray=[4,3] if forecast_start is not None and i>=forecast_start else None))
        g.add(Circle(x(i),y(ys[i]),2.6,fillColor=teal,strokeColor=colors.white,strokeWidth=.5))
    story.append(g)
def city_chart(ec):
    g=Drawing(510,118); x0=410; width=306
    for i,(city,r) in enumerate(ec.iterrows()):
        yy=91-i*24; val=r.margin_per_order
        g.add(String(0,yy+3,city,fontName='Helvetica-Bold',fontSize=10,fillColor=navy))
        g.add(Rect(x0+val*width/55,yy-2,-val*width/55,13,fillColor=red,strokeColor=None))
        g.add(String(x0+8,yy+1,f'{val:.2f}',fontName='Helvetica-Bold',fontSize=10,fillColor=navy))
    g.add(Line(x0,13,x0,110,strokeColor=muted,strokeWidth=.6))
    g.add(String(106,3,'-55',fontName='Helvetica',fontSize=8,fillColor=muted))
    g.add(String(x0,3,'0',fontName='Helvetica',fontSize=8,fillColor=muted,textAnchor='middle'))
    story.append(g)

def num(x):return f'{x:,.2f}'
def ci(x):return f'[{x.ci_low:.3f}, {x.ci_high:.3f}]'
o=pd.read_parquet(OUT/'orders.parquet');s=pd.read_parquet(OUT/'store_nights.parquet')
a=json.loads((OUT/'audit.json').read_text());e=pd.read_csv(OUT/'city_economics.csv');exp=pd.read_csv(OUT/'experiment.csv')
w=pd.read_csv(OUT/'novelty.csv');r=json.loads((OUT/'randomization.json').read_text())
ans=pd.read_csv(OUT/'answers.csv');pred=pd.read_csv(OUT/'forecast.csv');model=json.loads((OUT/'forecast_model.json').read_text())
post=o[o.since_launch];n=post[post.band.eq('Night')];d=post[post.band.eq('Day')]
freq=exp.iloc[1];marg=exp.iloc[4];var=exp.iloc[5]
page('CFO DECISION MEMO  |  26 DEC 2026','Zippto Night Owl: the case for a paid pilot','TO: Chief Financial Officer and Growth leadership     |     STUDY: 3 Aug - 22 Nov 2026')
add('Recommendation and evidence from the eight-week launch period (28 Sep - 22 Nov). All amounts in Indian rupees (INR); time in IST.','Tiny')
add('<b>Decision:</b> Do not expand the free-delivery offer across the four cities. Continue a limited, paid pilot in Bengaluru and Mumbai with tighter unit-economics targets. Reassess Hyderabad and Gurugram store-night schedules; avoid indiscriminate shutdowns before testing capacity and demand.')
# Large metrics aligned
t=Table([[p('INR -21.52','Loss'),p('+14.85%','Big'),p('INR -19.17','Loss')],[p('Night contribution / order','Tiny'),p('Free-delivery frequency lift','Tiny'),p('Incremental night CM / assigned user','Tiny')]],colWidths=[170,170,170])
t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),pale),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),8)]))
story.append(t)
sec('Three pieces of evidence')
add(f'<b>1. CFO is right on current economics.</b> {len(n):,} night orders lost INR {abs(n.margin.sum()):,.0f} in aggregate; day orders earned INR {d.margin.mean():.2f} per order. Fixed night operations cost INR {s.cost.sum():,.0f}. Bengaluru is nearest break-even (-INR 1.77); Hyderabad is worst (-INR 52.14).')
add(f'<b>2. Growth effect is real, but expensive.</b> Free delivery raised orders per assigned user from {freq.control:.3f} to {freq.free_delivery:.3f} (95% lift CI {freq.lift_ci_low:.1f}% to {freq.lift_ci_high:.1f}%). The allocated margin/user difference was INR {marg.difference:.2f}, CI {ci(marg)}; variable-only margin/user difference was INR {var.difference:.2f}, so this is not merely a fixed-cost allocation artifact.')
add(f'<b>3. Habit does not yet justify a waiver.</b> 85.72% of night customers placed two or more night orders, but weekly treatment lift fell from {w.iloc[0].lift_pct:.1f}% to essentially zero by week 16. Day orders per user are nearly identical for observed night vs non-night users; randomized daytime lift is inconclusive.')
sec('Risks and next action')
add('Run a four-week fee and store-hours test. Require non-negative fully allocated night contribution per order before expanding; measure incremental contribution per assigned user and protect the observed 80.31% night on-time rate. Monitor city/store break-even, refunds and retention. A 22% refund-adjusted goods-margin sensitivity is even more negative. No cost of customer acquisition, inventory spoilage, long-run retention or rider capacity constraints is supplied, so contribution is not full profit. Trial results apply to these assigned users and period, not every future market.')
add('Source: India AI Open, Zippto Night Owl official dataset v1.1. Reproducible methods and SQL follow.','Tiny')
br()
page('DATA QUALITY','From raw transaction rows to delivered orders','Raw data: 340,249 rows across the 16-week study. All timestamps are converted to IST before assigning a night, date or week.')
table(['Stage / issue','Rows affected','Fix / after'],[
('Raw input','340,249','Start from official orders.csv.'),
('Duplicate IDs','3,702','1,133 exact; 2,569 nonexact. Normalize before comparing; ID copies agree canonically. 336,547 rows remain.'),
('City spellings / whitespace','102,359 raw; 101,238 after dedup','Trim whitespace, lowercase, map aliases including BLR/Bangalore, Bombay and Gurgaon. Validate store-city matches. 0 mismatches remain.'),
('UTC vs IST','102,224 raw; 101,137 after dedup','legacy_pos Z parsed UTC, converted +05:30; app remains IST. 17,710 raw night flags and 201 launch flags differ vs naive clocks.'),
('Test rows','917 raw; 900 after dedup','Remove is_test=true; 335,647 rows remain.'),
('Refund rows','10,005 unique','Strip -R suffix, sum negative GMV by parent and join to delivered order. 10,005 matched; 0 unmatched.'),
('Cancelled rows','8,661','Exclude cancelled orders.'),
('Final delivered orders','316,981','No duplicate IDs, null required fields or city/store mismatches.')],[145,100,265])
sec('Why the order of operations matters')
add('Refund records use IDs such as O0306630-R. They are events, not delivered orders. Refunds are attributed to the original purchase city, band and launch cohort, including refunds posted just after the order observation window. Promo-code blanks are valid no-promo cases; cancelled/refunded delivery-time blanks are expected.')
add('Study period: 3 Aug through 22 Nov 2026 (16 complete weeks); launch: 28 Sep through 22 Nov (56 nights). Night = hour 0 through 3 inclusive; 04:00 is day. All 42,000 customer assignments are retained even if users order zero times.')
br()
page('UNIT ECONOMICS','Night operations are not yet profitable','Official cost sheet: net revenue = 22% x (gross GMV - discount) + delivery fee. CM = net revenue - rider - packaging - night store cost. Gross GMV and net GMV are separate measures.')
rows=[]
for name,x in [('Night',n),('Day',d)]:
    rows.append([name,f'{len(x):,}',num(x.gmv.mean()),num(x.net_revenue.mean()),num(x.rider_cost.mean()),num(x.packaging_cost.mean()),num(x.store_cost.mean()),num(x.margin.mean())])
table(['Band','Orders','AOV','Net rev.','Rider','Pack.','Store','CM/order'],rows,[53,72,60,65,60,60,65,75])
sec('City-level contribution margin per order (INR)')
table(['City','Night orders','Night CM/order','Day CM/order','Refund-adjusted night CM/order'],[
    [city,f'{int(x.orders):,}',num(x.margin_per_order),num(e[(e.city==city)&(e.band=='Day')].margin_per_order.iloc[0]),num(x.refund_adjusted_margin_per_order)]
    for city,x in e[e.band.eq('Night')].set_index('city').sort_values('margin_per_order',ascending=False).iterrows()],[95,90,105,100,120])
add('Night contribution per order by city (INR). All four cities are below zero.','Tiny')
city_chart(e[e.band.eq('Night')].set_index('city').sort_values('margin_per_order',ascending=False))
sec('Fixed-cost ledger and allocation')
add('16 night-enabled stores x 56 nights x INR 2,300 = INR 2,060,800. Build a complete store x date grid, left-join order counts, then spread each store-night fixed cost across its own orders. Zero-order store-nights remain in the cost ledger, not silently discarded. This file contains 0 zero-order store-nights, so allocated cost and total ledger cost reconcile exactly. Hour-level allocation follows orders within the store-night; any empty-night cost would be spread across the 4 hours in aggregate.')
sec('Refund interpretation & break-even')
add(f'Cost-sheet primary formula uses delivered gross GMV less discount. Net GMV always deducts full refunds. If refunded goods also reduce goods-margin revenue, subtract 22% of refunded GMV: night CM/order = INR {n.refund_adjusted_margin.mean():.2f}, day = INR {d.refund_adjusted_margin.mean():.2f}. Either convention keeps the decision unchanged. At unchanged mix, the average night needs INR {-n.margin.mean():.2f} more contribution/order, or more volume to cover fixed costs. The dashboard provides city/hour drill-down and a fee-volume simulator.')
br()
page('RANDOMIZED EXPERIMENT','The waiver drives frequency, not profit','Intent-to-treat, all assigned users (including zero-order users). Analysis unit = customer, not order. Conversion = at least one delivered night order during the 8-week launch period; no visitor/session denominator is available.')
add(f'<b>Randomization checks:</b> {r["free_assigned"]:,} free vs {r["control_assigned"]:,} control. 50/50 sample-ratio mismatch p={r["srm_p"]:.3f}; city-by-group chi-square p={r["city_p"]:.3f}; pre-launch orders/user difference {r["baseline_difference"]:.4f}, p={r["baseline_p"]:.3f}. No detectable imbalance, not proof of perfect randomisation.')
rows=[]
for _,x in exp.iloc[:7].iterrows():
    rows.append([x.metric,f'{x.free_delivery:.3f}',f'{x.control:.3f}',f'{x.difference:.3f}',ci(x),f'{x.p_value:.3g}'])
table(['Metric','Free','Control','Free - ctrl','95% CI (diff)','p-value'],rows,[153,61,61,68,105,62])
sec('Novelty effect: weekly relative frequency lift')
chart_line(list(w.week),list(w.lift_pct),list(w.lift_ci_low),list(w.lift_ci_high),-10,50,'Lift (%)',[-10,0,10,20,30,40,50],height=145)
add('Week 9: +36.57% (95% CI 26.97% to 46.91%); week 16: -0.03% (95% CI -7.22% to 7.72%). Points are weekly estimates; whiskers show pointwise 95% CIs.','Tiny')
add('Difference CI uses independent customer-cluster standard errors; ratio-of-totals (AOV and CM/order) uses delta-method influence values per assigned customer. Two-sided normal tests, pointwise 95% CIs. Margin/user includes zero-order costs; variable-only check excludes shared store costs. Secondary/weekly comparisons are exploratory and unadjusted for multiple testing. Orders within a customer are dependent; capacity spillovers and shared store costs may create interference. Weekly attenuation is consistent with novelty, not a separately randomized time effect.','Tiny')
br()
def answer_text(i,records):
    a=records[0]
    if i==1:return f'{a["delivered_orders"]:,}'
    if i==2:return '; '.join(f'{r["rank"]}. {r["city"]}: INR {r["net_gmv"]:,.2f}' for r in records)
    if i==3:return f'{a["night_pct"]:.4f}%'
    if i in [4,5,6,9]:
        field={4:'aov',5:'on_time_pct',6:'margin_per_order',9:'refund_pct'}[i]
        return '; '.join(f'{x["band"]}: {x[field]:,.4f}'+('%' if i in [5,9] else ' INR') for x in records)
    if i==7:return f'{a["city"]}: INR {a["margin_per_night_order"]:.4f}'
    if i==8:return f'{a["repeat_pct"]:.4f}%'
    if i==10:return f'{a["duplicate_rows_removed"]:,.0f}'
    if i==11:return f'{a["raw_utc_rows"]:,.0f}'
    if i==12:return f'Free: {a["free_delivery"]:.6f}; control: {a["control"]:.6f}; lift: {a["lift_pct"]:.4f}%'
for idx,rr in enumerate([(1,4),(5,8),(9,12)]):
    page('SQL ANSWER TABLE',f'Business questions {rr[0]}-{rr[1]}','Executable SQLite queries. Run python -m prepare then python -m analyze to regenerate analytics.sqlite and answers.csv. All launch queries use the delivered order cohort.')
    rows=[]
    for i in range(rr[0],rr[1]+1):
        row=ans[ans.question_number.eq(i)].iloc[0];rows.append([f'Q{i} {row.question}',answer_text(i,json.loads(row.answer)),row['query']])
    table(['Question','Verified answer','SQL query'],rows,[100,135,275],sql_col=2)
    add('Numbers displayed with rounding; SQL and CSV retain full precision. Q6/Q7 include the separate zero-order store-night ledger; Q12 uses every assigned user, not just customers who converted.','Tiny')
    br()
page('DEMAND OUTLOOK','Retention and four-week demand outlook','Dashboard implements city, hour band, study week, experiment group and store drill-down. Full official question and experiment pages intentionally do not inherit filters; they retain the required analysis scope.')
sec('Daytime behavior and forecast')
add('Observed night users average 3.439 day orders vs 3.437 for non-night users after launch. They had slightly higher baseline orders before launch (3.454 vs 3.399). Self-selection makes the observational comparison non-causal. Randomized day frequency difference is 0.033 orders/user (95% CI -0.026 to 0.091), inconclusive.')
table(['Forecast week','Night orders','Approximate range'],[[int(x.week),int(x.forecast),f'{int(x.lower):,}-{int(x.upper):,}'] for _,x in pred.iterrows()],[150,150,210])
chart_line(list(range(9,21)),model['history']+list(pred.forecast),[None]*8+list(pred.lower),[None]*8+list(pred.upper),2900,4200,'Orders',[3000,3300,3600,3900,4200],height=160,forecast_start=8)
add('Weeks 9-16 are observed demand; dashed line and whiskers show weeks 17-20 forecast and approximate range.','Tiny')
add(f'Last-week baseline chosen by rolling-origin validation (4 one-week holdouts): MAE {model["rolling_mae"]["last_week"]:.1f} vs last-4 mean {model["rolling_mae"]["mean_last_4"]:.1f} and linear trend {model["rolling_mae"]["linear_trend"]:.1f}. Ranges use rolling residuals and widen by horizon; only eight weeks of demand, no calibrated future coverage. Assumes unchanged operating hours, fees and market conditions.')
br()
page('AUDIT AND REPRODUCIBILITY','How the analysis was checked','The report, dashboard and SQL answer table share the same cleaned data and cost definitions.')
sec('AI assistance and review')
add('<b>AI helped:</b> ChatGPT assisted substantially with the ETL, SQL, statistical analysis, dashboard, documentation and report. The analysis must be reproduced and understood by the entrant before making the competition declaration.')
add('<b>One concrete AI mistake:</b> the first city-mapping implementation lowercased but did not strip trailing whitespace, so 11,624 raw Bengaluru and 9,041 Hyderabad alias rows failed the recognized-city assertion. Inspecting repr(city) exposed the spaces. The fix added strip() before lower() and mapping, then re-ran the full pipeline; all delivered order cities matched the store dimension.')
add('<b>Checks:</b> canonical duplicate equality, raw-to-delivered reconciliation, original-order refund linkage, UTC boundary test, fixed-cost reconciliation, independent pandas comparisons to SQL, and seven Streamlit page smoke tests. A separate standard-library Python script recomputed all 12 questions directly from the official raw CSV files. It used the store dimension for canonical cities and subtracted total fixed costs at aggregate level. All 12 answers matched; the independent fixed-cost total was INR 2,060,800. The ask-the-data bonus uses transparent intent matching to verified SQL; it is not an unrestricted LLM and refuses unsupported questions.')
sec('Reproducibility')
add('Source: official dataset README.md, questions.md, cost_sheet.json and CSVs (v1.1). Run python -m prepare; python -m analyze; python validate_raw.py data/raw outputs/answers.csv; python -m unittest -v test_analysis; streamlit run app.py. The independent check establishes internal consistency, not agreement with an inaccessible official answer key.')
add('<b>Repository:</b> github.com/SahilMGaikwad/zippto-night-owl<br/><b>Dashboard:</b> zippto-night-owl-sahil.streamlit.app')
def footer(c,doc):
    c.setFillColor(navy);c.setFont('Helvetica-Bold',8);c.drawString(42,A4[1]-26,'ZIPPTO  /  NIGHT OWL');c.setFillColor(muted);c.setFont('Helvetica',8);c.drawRightString(A4[0]-42,A4[1]-26,'INDIA AI OPEN  |  ROUND 2');c.setStrokeColor(colors.HexColor('#D8E3EB'));c.line(42,A4[1]-33,A4[0]-42,A4[1]-33);c.setFillColor(muted);c.setFont('Helvetica',8);c.drawString(42,24,'ZIPPTO NIGHT OWL  /  INDIA AI OPEN  /  DATA ANALYST')
    c.drawRightString(A4[0]-42,24,f'{doc.page}');c.setStrokeColor(teal);c.line(42,36,A4[0]-42,36)
doc=SimpleDocTemplate(str(PDF),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=47,bottomMargin=48,title='Zippto Night Owl | Decision Intelligence',author='Zippto Night Owl project')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(PDF)
