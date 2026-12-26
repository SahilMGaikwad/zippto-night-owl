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
ensure_outputs()
from analyze import QUERIES

D=ROOT
PDF=D/'Zippto_Night_Owl_Report.pdf'
navy=colors.HexColor('#142B3C'); teal=colors.HexColor('#087F8C'); muted=colors.HexColor('#4C6473'); pale=colors.HexColor('#F0F6F8'); red=colors.HexColor('#B34F33')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='Kicker',fontName='Helvetica-Bold',fontSize=9,leading=12,textColor=teal,spaceAfter=7))
styles.add(ParagraphStyle(name='H',fontName='Helvetica-Bold',fontSize=24,leading=28,textColor=navy,spaceAfter=10))
styles.add(ParagraphStyle(name='S',fontName='Helvetica-Bold',fontSize=13,leading=16,textColor=navy,spaceBefore=11,spaceAfter=5))
styles.add(ParagraphStyle(name='B',fontName='Helvetica',fontSize=10,leading=14,textColor=navy,spaceAfter=8))
styles.add(ParagraphStyle(name='Tiny',fontName='Helvetica',fontSize=8,leading=10.5,textColor=muted))
styles.add(ParagraphStyle(name='Cell',fontName='Helvetica',fontSize=8.6,leading=11,textColor=navy))
styles.add(ParagraphStyle(name='HeadCell',fontName='Helvetica-Bold',fontSize=8.6,leading=11,textColor=colors.white))
styles.add(ParagraphStyle(name='SQL',fontName='Courier',fontSize=8.2,leading=11,textColor=navy,wordWrap='CJK'))
styles.add(ParagraphStyle(name='Big',fontName='Helvetica-Bold',fontSize=21,leading=25,textColor=teal))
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
                           ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),
                           ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
                           ('LINEBELOW',(0,0),(-1,0),.6,teal)]))
    story.append(t);story.append(Spacer(1,8))
def br():story.append(PageBreak())
def num(x):return f'{x:,.2f}'
def ci(x):return f'[{x.ci_low:.3f}, {x.ci_high:.3f}]'
o=pd.read_parquet(OUT/'orders.parquet');s=pd.read_parquet(OUT/'store_nights.parquet')
a=json.loads((OUT/'audit.json').read_text());e=pd.read_csv(OUT/'city_economics.csv');exp=pd.read_csv(OUT/'experiment.csv')
w=pd.read_csv(OUT/'novelty.csv');r=json.loads((OUT/'randomization.json').read_text())
ans=pd.read_csv(OUT/'answers.csv');pred=pd.read_csv(OUT/'forecast.csv');model=json.loads((OUT/'forecast_model.json').read_text())
post=o[o.since_launch];n=post[post.band.eq('Night')];d=post[post.band.eq('Day')]
freq=exp.iloc[1];marg=exp.iloc[4];var=exp.iloc[5]
page('01 / CFO memo • 26 December 2026','Keep the night pilot. End blanket free delivery.','To: Zippto CFO and Growth leadership | Subject: 8-week post-launch decision | INR, IST')
add('<b>Decision:</b> Do not scale midnight-to-4 AM service nationwide. Continue a limited, paid pilot in Bengaluru and Mumbai with tighter unit-economics targets. Reassess Hyderabad and Gurugram store-night schedules; avoid indiscriminate shutdowns before testing capacity and demand.')
# Large metrics aligned
t=Table([[p('INR -21.52','Big'),p('+14.85%','Big'),p('85.72%','Big')],[p('Night contribution / order','Tiny'),p('Free-delivery frequency lift','Tiny'),p('Night customer repeat rate','Tiny')]],colWidths=[170,170,170])
t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),pale),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),8)]))
story.append(t)
sec('Three pieces of evidence')
add(f'<b>1. CFO is right on current economics.</b> {len(n):,} night orders lost INR {abs(n.margin.sum()):,.0f} in aggregate; day orders earned INR {d.margin.mean():.2f} per order. Fixed night operations cost INR {s.cost.sum():,.0f}. Bengaluru is nearest break-even (-INR 1.77); Hyderabad is worst (-INR 52.14).')
add(f'<b>2. Growth effect is real, but expensive.</b> Free delivery raised orders per assigned user from {freq.control:.3f} to {freq.free_delivery:.3f} (95% lift CI {freq.lift_ci_low:.1f}% to {freq.lift_ci_high:.1f}%). The allocated margin/user difference was INR {marg.difference:.2f}, CI {ci(marg)}; variable-only margin/user difference was INR {var.difference:.2f}, so this is not merely a fixed-cost allocation artifact.')
add(f'<b>3. Habit does not yet justify a waiver.</b> Night repeat is 85.72%, but weekly treatment lift fell from {w.iloc[0].lift_pct:.1f}% to {w.iloc[-1].lift_pct:.1f}% by week 16. Day orders per user are nearly identical for observed night vs non-night users; randomized daytime lift is inconclusive.')
sec('Risks and next action')
add('Run a 4-week fee and store-hours test with pre-registered incremental contribution/user, order frequency and on-time guardrails. Monitor city/store break-even, refunds and retention. A 22% refund-adjusted goods-margin sensitivity is even more negative. No cost of customer acquisition, inventory spoilage, long-run retention or rider capacity constraints is supplied, so contribution is not full profit. Trial results apply to these assigned users and period, not every future market.')
add('Source: India AI Open, Zippto Night Owl official dataset v1.1. Reproducible methods and SQL follow.','Tiny')
br()
page('02 / M1 data quality','A reconciled order population','Raw data: 340,249 rows across the 16-week study. All timestamps are converted to IST before assigning a night, date or week.')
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
page('03 / M2 unit economics','Fixed costs change the decision','Official cost sheet: net revenue = 22% × (gross GMV - discount) + delivery fee. CM = net revenue - rider - packaging - night store cost. Gross GMV and net GMV are separate measures.')
rows=[]
for name,x in [('Night',n),('Day',d)]:
    rows.append([name,f'{len(x):,}',num(x.gmv.mean()),num(x.net_revenue.mean()),num(x.rider_cost.mean()),num(x.packaging_cost.mean()),num(x.store_cost.mean()),num(x.margin.mean())])
table(['Band','Orders','AOV','Net rev.','Rider','Pack.','Store','CM/order'],rows,[53,72,60,65,60,60,65,75])
sec('City-level contribution margin per order (INR)')
table(['City','Night orders','Night CM/order','Day CM/order','Refund-adjusted night CM/order'],[
    [city,f'{int(x.orders):,}',num(x.margin_per_order),num(e[(e.city==city)&(e.band=='Day')].margin_per_order.iloc[0]),num(x.refund_adjusted_margin_per_order)]
    for city,x in e[e.band.eq('Night')].set_index('city').sort_values('margin_per_order',ascending=False).iterrows()],[95,90,105,100,120])
sec('Fixed-cost ledger and allocation')
add('16 night-enabled stores × 56 nights × INR 2,300 = INR 2,060,800. Build a complete store × date grid, left-join order counts, then spread each store-night fixed cost across its own orders. Zero-order store-nights remain in the cost ledger, not silently discarded. This file contains 0 zero-order store-nights, so allocated cost and total ledger cost reconcile exactly. Hour-level allocation follows orders within the store-night; any empty-night cost would be spread across the 4 hours in aggregate.')
sec('Refund interpretation & break-even')
add(f'Cost-sheet primary formula uses delivered gross GMV less discount. Net GMV always deducts full refunds. If refunded goods also reduce goods-margin revenue, subtract 22% of refunded GMV: night CM/order = INR {n.refund_adjusted_margin.mean():.2f}, day = INR {d.refund_adjusted_margin.mean():.2f}. Either convention keeps the decision unchanged. At unchanged mix, the average night needs INR {-n.margin.mean():.2f} more contribution/order, or more volume to cover fixed costs. The dashboard provides city/hour drill-down and a fee-volume simulator.')
br()
page('04 / M4 randomized experiment','Frequency rises; margin falls','Intent-to-treat, all assigned users (including zero-order users). Analysis unit = customer, not order. Conversion = at least one delivered night order during the 8-week launch period; no visitor/session denominator is available.')
add(f'<b>Randomization checks:</b> {r["free_assigned"]:,} free vs {r["control_assigned"]:,} control. 50/50 sample-ratio mismatch p={r["srm_p"]:.3f}; city-by-group chi-square p={r["city_p"]:.3f}; pre-launch orders/user difference {r["baseline_difference"]:.4f}, p={r["baseline_p"]:.3f}. No detectable imbalance, not proof of perfect randomisation.')
rows=[]
for _,x in exp.iloc[:7].iterrows():
    rows.append([x.metric,f'{x.free_delivery:.3f}',f'{x.control:.3f}',f'{x.difference:.3f}',ci(x),f'{x.p_value:.3g}'])
table(['Metric','Free','Control','Free - ctrl','95% CI (diff)','p-value'],rows,[153,61,61,68,105,62])
sec('Novelty effect: weekly relative frequency lift')
table(['Week','Lift','95% lift CI'],[[int(x.week),f'{x.lift_pct:.2f}%',f'{x.lift_ci_low:.2f}% to {x.lift_ci_high:.2f}%'] for _,x in w.iterrows()],[90,120,300])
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
    page(f'{5+idx:02d} / M3 business answers',f'Business questions {rr[0]}–{rr[1]}','Executable SQLite queries. Run python -m prepare then python -m analyze to regenerate analytics.sqlite and answers.csv. All launch queries use the delivered order cohort.')
    rows=[]
    for i in range(rr[0],rr[1]+1):
        row=ans[ans.question_number.eq(i)].iloc[0];rows.append([f'Q{i} {row.question}',answer_text(i,json.loads(row.answer)),row['query']])
    table(['Question','Verified answer','SQL query'],rows,[100,135,275],sql_col=2)
    add('Numbers displayed with rounding; SQL and CSV retain full precision. Q6/Q7 include the separate zero-order store-night ledger; Q12 uses every assigned user, not just customers who converted.','Tiny')
    br()
page('08 / M5–M7 + bonuses','Dashboard, outlook and AI judgment','Dashboard implements city, hour band, study week, experiment group and store drill-down. Full official question and experiment pages intentionally do not inherit filters; they retain the required analysis scope.')
sec('Daytime behavior and forecast')
add('Observed night users average 3.439 day orders vs 3.437 for non-night users after launch. They had slightly higher baseline orders before launch (3.454 vs 3.399). Self-selection makes the observational comparison non-causal. Randomized day frequency difference is 0.033 orders/user (95% CI -0.026 to 0.091), inconclusive.')
table(['Forecast week','Night orders','Approximate range'],[[int(x.week),int(x.forecast),f'{int(x.lower):,}–{int(x.upper):,}'] for _,x in pred.iterrows()],[150,150,210])
add(f'Last-week baseline chosen by rolling-origin validation (4 one-week holdouts): MAE {model["rolling_mae"]["last_week"]:.1f} vs last-4 mean {model["rolling_mae"]["mean_last_4"]:.1f} and linear trend {model["rolling_mae"]["linear_trend"]:.1f}. Ranges use rolling residuals and widen by horizon; only eight weeks of demand, no calibrated future coverage. Assumes unchanged operating hours, fees and market conditions.')
sec('AI assistance & verification (honest disclosure)')
add('<b>AI helped:</b> ChatGPT drafted the Python cleaning pipeline, SQL, experiment methods, Streamlit UI, documentation and this report. AI assistance is allowed by the brief; the entrant should run, inspect and explain the analysis and independently verify the logic before accepting the submission declaration.')
add('<b>One concrete AI mistake:</b> the first city-mapping implementation lowercased but did not strip trailing whitespace, so 11,624 raw Bengaluru and 9,041 Hyderabad alias rows failed the recognized-city assertion. Inspecting repr(city) exposed the spaces. The fix added strip() before lower() and mapping, then re-ran the full pipeline; all delivered order cities matched the store dimension.')
add('<b>Checks:</b> canonical duplicate equality, raw-to-delivered reconciliation, original-order refund linkage, UTC boundary test, fixed-cost reconciliation, independent pandas comparisons to SQL, and Streamlit page smoke tests. The ask-the-data bonus uses transparent intent matching to verified SQL; it is not an unrestricted LLM and refuses unsupported questions.')
sec('Reproducibility')
add('Source: official dataset README.md, questions.md, cost_sheet.json and CSVs (v1.1). Run python -m prepare; python -m analyze; python -m unittest -v test_analysis; streamlit run app.py. No fabricated answers or predictions of selection.')
def footer(c,doc):
    c.setFillColor(muted);c.setFont('Helvetica',8);c.drawString(42,24,'ZIPPTO NIGHT OWL  /  INDIA AI OPEN  /  DATA ANALYST')
    c.drawRightString(A4[0]-42,24,f'{doc.page}');c.setStrokeColor(teal);c.line(42,36,A4[0]-42,36)
doc=SimpleDocTemplate(str(PDF),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=40,bottomMargin=48,title='Zippto Night Owl | Decision Intelligence',author='India AI Open submission draft')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(PDF)
