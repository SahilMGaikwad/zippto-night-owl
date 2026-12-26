"""Interactive executive dashboard. Run: streamlit run app.py"""
from pathlib import Path
import json,re,html
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from prepare import OUT, LAUNCH, ensure_outputs
from analyze import QUERIES

st.set_page_config(page_title="Zippto | Night Owl",page_icon="🌙",layout="wide")
st.markdown("""<style>
:root {--navy:#172942;--muted:#617487;--line:#E1E8EF;--teal:#087F8C;--coral:#C85D48;}
/* Streamlit owns background and foreground, so light/dark preferences never mix. */
.block-container {max-width:1550px;padding-top:2.25rem;padding-bottom:2rem;padding-left:2.1rem;padding-right:2.1rem}
[data-testid=stSidebar] {border-right:1px solid #9DADB94D}
[data-testid=stSidebar] [data-testid=stVerticalBlock] {gap:.65rem}
[data-testid=stSidebar] [role=radiogroup] label {padding:.4rem .5rem;border-radius:7px}
[data-testid=stSidebar] [role=radiogroup] label:has(input:checked) {background:#087F8C22;font-weight:650}
[data-baseweb=tag] {background-color:#147F89!important;color:#fff!important}
[data-testid=stMetric] {background:#fff;border:1px solid #DCE6ED;border-radius:11px;padding:14px 12px;min-height:96px;box-shadow:0 2px 4px #142B3C07}
[data-testid=stMetricLabel] p {font-size:.79rem;font-weight:650;color:#526678}
[data-testid=stMetricValue] {font-size:1.67rem;font-weight:650;color:#172942;letter-spacing:-.035em}
[data-testid=stVerticalBlockBorderWrapper] {border-radius:12px}
h1 {font-size:2.05rem!important;letter-spacing:-.04em}
h2,h3,h4 {letter-spacing:-.025em}
[data-testid=stCaptionContainer] p {opacity:1}

.zo-hero {background:linear-gradient(112deg,#162A43 0%,#213D55 100%);color:#fff;border-radius:17px;padding:23px 28px 24px;margin-bottom:4px;box-shadow:0 5px 14px #17294215}
.zo-kicker {color:#8ED9DB;font-size:.75rem;letter-spacing:.10em;font-weight:700;text-transform:uppercase;margin-bottom:8px}
.zo-hero h2 {font-size:1.85rem!important;font-weight:730;color:#fff!important;margin:0 0 6px;padding:0;line-height:1.17;letter-spacing:-.04em}
.zo-hero p {color:#D9E6EE;font-size:.93rem;margin:0 0 17px;max-width:1000px}
.zo-evidence {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.zo-evidence div {padding:13px 14px;border:1px solid #ffffff26;border-radius:10px;background:#ffffff0a}
.zo-evidence strong {display:block;color:#fff;font-size:1.55rem;line-height:1.15;letter-spacing:-.04em}
.zo-evidence span {display:block;color:#CBDCE9;font-size:.76rem;line-height:1.35;margin-top:5px}
.zo-evidence .loss {color:#FFC4B5}
.zo-evidence .gain {color:#9CE3D8}
.zo-brand {border-radius:12px;background:#172942;padding:13px 14px;color:#fff;margin-bottom:8px}
.zo-brand strong {font-size:1.1rem;letter-spacing:.025em;display:block;line-height:1.1}
.zo-brand span {font-size:.73rem;color:#A9C9D7;display:block;margin-top:5px}
.zo-scope {font-size:.81rem;color:#526678;border-left:3px solid #087F8C;padding:7px 11px;background:#E9F2F5;border-radius:0 7px 7px 0}
@media(max-width:800px){.block-container{padding-left:1rem;padding-right:1rem}.zo-hero{padding:20px}.zo-evidence{grid-template-columns:1fr}.zo-hero h2{font-size:1.45rem!important}}
</style>""",unsafe_allow_html=True)
PALETTE=['#087F8C','#D66A46','#4D7298','#9A8C98']
BANDS={'Day':'#087F8C','Night':'#C85D48'}
@st.cache_data(show_spinner="Loading verified analysis")
def load_data():
    # Ship precomputed small, reproducible data; no secrets or runtime external APIs.
    ensure_outputs()
    if not (OUT/'orders.parquet').exists():
        from prepare import build
        from analyze import main
        build(); main()
    return (pd.read_parquet(OUT/'orders.parquet'),pd.read_parquet(OUT/'store_nights.parquet'),
            pd.read_parquet(OUT/'users.parquet'),json.loads((OUT/'audit.json').read_text()))
o,ledger,users,audit=load_data()
@st.cache_data
def read_csv(name):return pd.read_csv(OUT/name)
@st.cache_data
def read_json(name):return json.loads((OUT/name).read_text())
post=o[o.since_launch]
cities=sorted(o.city.unique())
groups=['control','free_delivery']
st.sidebar.markdown('''<div class="zo-brand"><strong>ZIPPTO / NIGHT OWL</strong><span>Decision intelligence · India AI Open</span></div>''',unsafe_allow_html=True)
page=st.sidebar.radio("Explore",["Executive overview","Unit economics","Experiment","Data quality","12 answers + SQL","Forecast & behavior","Ask the data"],label_visibility="collapsed")
st.sidebar.divider()
st.sidebar.markdown("#### Dashboard filters")
def reset_filters():
    for key,value in {'city':cities,'band':['Night','Day'],'week':(9,16),'group':groups,'store':'All stores'}.items():
        st.session_state[key]=value
st.sidebar.button("Reset filters",on_click=reset_filters,width="stretch")
city=st.sidebar.multiselect("City",cities,default=cities,key="city")
band=st.sidebar.multiselect("Hour band",['Night','Day'],default=['Night','Day'],key='band')
week=st.sidebar.slider("Study week",1,16,(9,16),format="Week %d",key="week")
group=st.sidebar.multiselect("Experiment group",groups,default=groups,format_func=lambda g:g.replace('_',' ').title(),key='group')
stores=sorted(o.loc[o.city.isin(city),'store_id'].unique())
store=st.sidebar.selectbox("Drill down · store",["All stores"]+stores,key="store")
st.sidebar.caption("IST · W9 = launch on 28 Sep 2026. Experiment labels before launch are retrospective, not exposure.")
f=o[o.city.isin(city)&o.band.isin(band)&o.week.between(*week)&o.experiment_group.isin(group)]
if store!="All stores":f=f[f.store_id.eq(store)]
sl=ledger[ledger.city.isin(city)&ledger.week.between(*week)]
if store!="All stores":sl=sl[sl.store_id.eq(store)]
# For hypothetical empty store-nights, show their cost even when no orders.
zero=float(sl.zero_order_cost.sum()) if 'Night' in band else 0
zero*=users.experiment_group.isin(group).mean()

def money(x):return f"₹{x:,.2f}"
def cr(x):return f"₹{x/1e7:,.2f} cr"
def pct(x):return f"{x:.2f}%"
def repeat_rate(d):return 100*(d.groupby('customer_id').size()>=2).mean() if len(d) else np.nan
def chart(fig,height=330):
    fig.update_layout(template='plotly_white',height=height,paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',
        margin=dict(l=8,r=12,t=18,b=24),font=dict(color='#24394D',size=13),legend_title_text='',
        legend=dict(orientation='h',yanchor='bottom',y=1.01,xanchor='right',x=1),hoverlabel=dict(bgcolor='white',font=dict(color='#172942',size=13),bordercolor='#7B8EA0'))
    fig.update_xaxes(gridcolor='#E1E8EF',linecolor='#B8C6D0',tickfont=dict(color='#24394D',size=12),title_font=dict(color='#24394D'),automargin=True)
    fig.update_yaxes(gridcolor='#E1E8EF',zerolinecolor='#8FA4B4',tickfont=dict(color='#24394D',size=12),title_font=dict(color='#24394D'),automargin=True)
    st.plotly_chart(fig,theme=None,width="stretch",config={'displayModeBar':False})
def heading(title,sub):
    st.title(title);st.caption(sub)
def section(title,sub=None):
    st.markdown(f"#### {title}")
    if sub:st.caption(sub)
def signed_currency(x):
    return ("−" if x<0 else "+")+f"₹{abs(x):,.2f}"
def launch_brief():
    # Global study results, deliberately independent of sidebar filters.
    night=post[post.band.eq('Night')]
    day=post[post.band.eq('Day')]
    ncm=(night.margin.sum()-ledger.zero_order_cost.sum())/len(night)
    dcm=day.margin.mean()
    ex=read_csv('experiment.csv')
    freq=ex.loc[ex.metric.eq('Night orders / assigned user')].iloc[0]
    muser=ex.loc[ex.metric.eq('Night margin / assigned user (INR)')].iloc[0]
    return f"""<section class="zo-hero"><div class="zo-kicker">Executive decision · full launch cohort / weeks 9–16</div>
    <h2>Retain a targeted night pilot. End blanket free delivery.</h2>
    <p>Night demand is meaningful, but the waiver increases frequency at the expense of contribution. Prioritize Bengaluru and Mumbai for a paid pilot; review costly store hours in Hyderabad and Gurugram.</p>
    <div class="zo-evidence">
    <div><strong class="loss">{signed_currency(ncm)}</strong><span>Night contribution per order · day {signed_currency(dcm)}</span></div>
    <div><strong class="gain">+{freq.lift_pct:.2f}%</strong><span>Night frequency lift · 95% CI {freq.lift_ci_low:.1f}%–{freq.lift_ci_high:.1f}%</span></div>
    <div><strong class="loss">{signed_currency(muser.difference)}</strong><span>Incremental night contribution per assigned user</span></div>
    </div></section>"""
def cohort_label():
    cities_text='All cities' if len(city)==len(cities) else ', '.join(city) or 'No cities'
    bands_text='Day + Night' if len(band)==2 else ', '.join(band) or 'No hour bands'
    group_text='Both experiment groups' if len(group)==2 else ', '.join(x.replace('_',' ').title() for x in group) or 'No groups'
    label=f"{cities_text} · {bands_text} · Weeks {week[0]}–{week[1]} · {group_text} · {store}"
    st.markdown(f'<div class="zo-scope"><b>Filtered view:</b> {html.escape(label)}</div>',unsafe_allow_html=True)

def metrics(d):
    n=len(d)
    row=st.columns(6)
    vals=[('Delivered orders',f'{n:,}'),('Net GMV',cr(d.net_gmv.sum())),('Gross AOV',money(d.gmv.mean()) if n else '—'),
          ('CM / order',money((d.margin.sum()-zero)/n) if n else '—'),
          ('Repeat customers',pct(repeat_rate(d)) if n else '—'),('On-time',pct(d.on_time.mean()*100) if n else '—')]
    for col,(label,val) in zip(row,vals):col.metric(label,val)
def grouped(d,keys):
    x=d.groupby(keys,observed=True).agg(orders=('order_id','size'),gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),
        net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging_cost','sum'),store=('store_cost','sum'),
        margin=('margin','sum'),ontime=('on_time','mean')).reset_index()
    # Actual dataset has no empty store-night costs. KPI accounts for any such cost.
    x['margin_per_order']=x.margin/x.orders;x['aov']=x.gmv/x.orders;x['on_time_pct']=100*x.ontime
    return x

if page=="Executive overview":
    heading("Night Owl | Executive overview","Midnight delivery decision • 16-week study • 28 September 2026 launch")
    st.markdown(launch_brief(),unsafe_allow_html=True)
    st.markdown("### Performance explorer")
    cohort_label()
    metrics(f)
    if not len(f):st.warning("No orders match these filters. Change the selections.");st.stop()
    a,b=st.columns([1.05,1])
    with a:
        with st.container(border=True):
            section("Demand by week","Delivered volume by time band")
            trend=grouped(f,['week','band'])
            fig=px.line(trend,x='week',y='orders',color='band',markers=True,color_discrete_map=BANDS,labels={'week':'Study week','orders':'Delivered orders'})
            fig.update_traces(line_width=2.8,marker_size=7)
            chart(fig,300)
    with b:
        with st.container(border=True):
            section("Profitability by city","Contribution margin per delivered order")
            ec=grouped(f,['city','band'])
            fig=px.bar(ec,x='city',y='margin_per_order',color='band',barmode='group',color_discrete_map=BANDS,labels={'margin_per_order':'CM / order (₹)','city':''})
            fig.update_traces(hovertemplate='%{x}: ₹%{y:,.2f}<extra>%{fullData.name}</extra>')
            chart(fig,300)
    a,b=st.columns(2)
    with a:
        with st.container(border=True):
            section("Order volume by hour","Hour of original order in IST")
            hourly=grouped(f,['hour']);hourly['time_band']=np.where(hourly.hour<4,'Night','Day')
            chart(px.bar(hourly,x='hour',y='orders',color='time_band',color_discrete_map=BANDS,labels={'hour':'Hour (IST)','orders':'Orders'}),270)
    with b:
        with st.container(border=True):
            section("Hourly unit economics","Contribution margin per delivered order")
            fig=px.line(hourly,x='hour',y='margin_per_order',markers=True,color_discrete_sequence=[PALETTE[0]],labels={'hour':'Hour (IST)','margin_per_order':'CM / order (₹)'})
            fig.add_hline(y=0,line_dash='dash',line_color='#C85D48')
            chart(fig,270)
    st.markdown("### Store-level drill-down")
    t=grouped(f,['city','store_id','band']).drop(columns='ontime')
    config={'city':'City','store_id':'Store','band':'Hour band','orders':st.column_config.NumberColumn('Orders',format='%d'),
            'margin_per_order':st.column_config.NumberColumn('CM / order (₹)',format='%.2f'),
            'on_time_pct':st.column_config.NumberColumn('On-time %',format='%.2f')}
    for name,label in [('gmv','Gross GMV (₹)'),('net_gmv','Net GMV (₹)'),('net_revenue','Net revenue (₹)'),('rider','Rider (₹)'),('packaging','Packaging (₹)'),('store','Night store (₹)'),('margin','Contribution (₹)'),('aov','AOV (₹)')]:
        config[name]=st.column_config.NumberColumn(label,format='%.2f')
    st.dataframe(t,column_config=config,hide_index=True,width="stretch")
    st.download_button("Download filtered store detail",t.to_csv(index=False),"store_detail.csv")
    st.caption("Repeat = customers with at least 2 orders within the selected cohort / customers with at least 1. Select Night and weeks 9–16 for Q8.")
elif page=="Unit economics":
    heading("Unit economics","Trace every rupee from gross merchandise value to contribution margin. Filtered view.")
    cohort_label()
    metrics(f)
    if not len(f):st.warning("No orders match these filters.");st.stop()
    n=len(f)
    steps=['Gross goods margin','Discount impact','Delivery fees','Rider','Packaging','Night store','Contribution margin']
    vals=[.22*f.gmv.sum()/n,-.22*f.discount.sum()/n,f.delivery_fee.sum()/n,-f.rider_cost.sum()/n,-f.packaging_cost.sum()/n,-(f.store_cost.sum()+zero)/n,0]
    fig=go.Figure(go.Waterfall(x=steps,y=vals,measure=['relative']*6+['total'],connector={'line':{'color':'#9CB4C1'}},increasing={'marker':{'color':PALETTE[0]}},decreasing={'marker':{'color':PALETTE[1]}},totals={'marker':{'color':'#142B3C'}}))
    fig.update_yaxes(title='INR / order');chart(fig)
    st.caption("Official cost-sheet formula: 22% × (gross GMV − discounts) + delivery fees. Refund-adjusted sensitivity below.")
    a,b=st.columns(2)
    with a:
        t=grouped(f,['city','hour']);h=t.pivot(index='city',columns='hour',values='margin_per_order')
        chart(px.imshow(h,aspect='auto',color_continuous_scale='RdYlGn',color_continuous_midpoint=0,labels={'color':'CM / order (₹)','x':'Hour (IST)','y':'City'}))
    with b:
        st.markdown("#### Refund treatment")
        st.metric("Refund-adjusted CM / order",money((f.refund_adjusted_margin.sum()-zero)/n))
        st.caption("Sensitivity subtracts the 22% goods margin on returned GMV. Net GMV always subtracts full refund amounts.")
        st.metric("Fixed night store cost included",money(f.store_cost.sum()+zero))
        st.caption(f"Full dataset: {audit['night_store_days']} store-nights, including {audit['zero_order_store_nights']} with zero orders.")
    st.markdown("#### Profitability simulator")
    st.caption("Illustrative, night-only, full launch cohort within selected cities and stores. Assumes current AOV, discounts, rider and packaging costs stay constant.")
    ndata=post[post.band.eq('Night') & post.city.isin(city)]
    simledger=ledger[ledger.city.isin(city)]
    if store!='All stores':ndata=ndata[ndata.store_id.eq(store)];simledger=simledger[simledger.store_id.eq(store)]
    if len(ndata):
        c1,c2=st.columns(2);vol=c1.slider("Night order volume multiplier",0.5,2.0,1.0,.05);fee=c2.slider("Additional fee per night order (₹)",0,60,0)
        q=len(ndata)*vol; fixed=simledger.cost.sum()
        base=(ndata.net_revenue-ndata.rider_cost-ndata.packaging_cost).mean()
        est=base+fee-fixed/q
        st.metric("Scenario CM / night order",money(est));st.write(f"Break-even additional fee at this volume: **{money(max(0,fixed/q-base))}**.")
elif page=="Experiment":
    heading("Free delivery experiment","Full post-launch randomized cohort · all 42,000 assigned users · filters are not applied to inference.")
    exp=read_csv('experiment.csv');checks=read_json('randomization.json');w=read_csv('novelty.csv')
    c=st.columns(4)
    c[0].metric("Free delivery assigned",f"{checks['free_assigned']:,}")
    c[1].metric("Control assigned",f"{checks['control_assigned']:,}")
    c[2].metric("Allocation check p",f"{checks['srm_p']:.3f}")
    c[3].metric("Pre-launch balance p",f"{checks['baseline_p']:.3f}")
    st.caption(f"City balance χ² p = {checks['city_p']:.3f}. No clear imbalance detected; this does not prove randomization.")
    freq=exp.loc[exp.metric.eq('Night orders / assigned user')].iloc[0]
    mu=exp.loc[exp.metric.eq('Night margin / assigned user (INR)')].iloc[0]
    st.markdown("### Business impact of the waiver")
    aa,bb=st.columns(2)
    with aa:
        st.metric("Night frequency lift",f"+{freq.lift_pct:.2f}%")
        st.caption(f"95% CI: {freq.lift_ci_low:.2f}% to {freq.lift_ci_high:.2f}%")
    with bb:
        st.metric("Contribution change per assigned user",signed_currency(mu.difference))
        st.caption(f"95% CI: ₹{mu.ci_low:.2f} to ₹{mu.ci_high:.2f}")
    st.markdown("### Intent-to-treat results")
    shown=exp.iloc[:7][['metric','free_delivery','control','difference','ci_low','ci_high','p_value']]
    st.dataframe(shown,hide_index=True,width="stretch",column_config={c:st.column_config.NumberColumn(c.replace('_',' ').title(),format='%.4f') for c in shown.columns[1:]})
    st.caption("95% confidence intervals for free − control; customer-cluster delta-method standard errors. Conversion is percentage points. AOV/margin per order are ratio-of-totals, not individual-order iid. Secondary tests exploratory, no multiplicity adjustment.")
    st.markdown("### Novelty fades")
    fig=go.Figure();fig.add_trace(go.Scatter(x=w.week,y=w.lift_pct,mode='lines+markers',line={'color':PALETTE[0]},name='Lift',error_y={'type':'data','symmetric':False,'array':w.lift_ci_high-w.lift_pct,'arrayminus':w.lift_pct-w.lift_ci_low}))
    fig.add_hline(y=0,line_dash='dash');fig.update_xaxes(title='Study week');fig.update_yaxes(title='Relative order-frequency lift (%)');chart(fig)
    st.info("Frequency increased significantly, but the lift approaches zero in week 16. Conversion and AOV have inconclusive differences, while treatment margin per assigned user worsened. Do not scale the blanket waiver.")
    st.caption("Weekly confidence intervals are pointwise, not simultaneous. The pattern is descriptive; duration and calendar effects cannot be separated with this design.")
elif page=="Data quality":
    heading("Data quality | Reconciliation","Full raw 16-week dataset · verified, auditable transformations")
    c=st.columns(4)
    for col,key in zip(c,['raw_rows','duplicate_rows_removed','test_removed','delivered_orders']):col.metric(key.replace('_',' ').title(),f"{audit[key]:,}")
    rows=[('Input rows',audit['raw_rows'],'Official v1.1'),('Duplicate order IDs',audit['duplicate_rows_removed'],'Normalize city and IST first, verify canonical equality, keep one ID'),('Test orders',audit['test_removed'],'Remove is_test=true after deduplication'),('Cancelled rows',audit['cancelled_removed'],'Exclude non-delivered orders'),('Refund records',audit['refund_rows'],'Join -R rows to original order; no extra orders'),('Final delivered',audit['delivered_orders'],'One row per delivered order')]
    st.dataframe(pd.DataFrame(rows,columns=['Stage','Rows','Action']),hide_index=True,width="stretch")
    st.markdown("### Issues and validation")
    st.dataframe(pd.DataFrame(audit.items(),columns=['Metric','Count']),hide_index=True,width="stretch")
    st.caption("Raw UTC count is before deduplication. Night memberships changed after timezone correction. All refunds were matched; no missing required fields or duplicate delivered IDs remain.")
elif page=="12 answers + SQL":
    heading("Verified business questions","Full official scope · answers are fixed, regardless of dashboard filters.")
    ans=read_csv('answers.csv')
    for _,r in ans.iterrows():
        with st.expander(f"Q{r.question_number} · {r.question}",expanded=(r.question_number==1)):
            st.dataframe(pd.DataFrame(json.loads(r.answer)).round(4),hide_index=True,width="stretch")
            st.code(r['query'],language='sql')
    st.caption("Expand any question to review the calculated answer and exact SQL query.")
    st.download_button("Download answer table with SQL",ans.to_csv(index=False),"answers.csv")
elif page=="Forecast & behavior":
    heading("Demand outlook & daytime habit","Full cohort · bonus analysis, not used as proof of causality")
    model=read_json('forecast_model.json');pred=read_csv('forecast.csv')
    history=pd.DataFrame({'week':range(9,17),'orders':model['history']})
    fig=go.Figure();fig.add_trace(go.Scatter(x=history.week,y=history.orders,mode='lines+markers',name='Observed',line={'color':PALETTE[0]}))
    fig.add_trace(go.Scatter(x=pred.week,y=pred.forecast,mode='lines+markers',name='Forecast',line={'color':PALETTE[1],'dash':'dash'}))
    fig.add_trace(go.Scatter(x=list(pred.week)+list(pred.week[::-1]),y=list(pred.upper)+list(pred.lower[::-1]),fill='toself',fillcolor='rgba(214,106,70,.15)',line={'color':'rgba(0,0,0,0)'},name='Approx. range'))
    fig.update_xaxes(title='Study week');fig.update_yaxes(title='Night orders');chart(fig)
    st.dataframe(pred,hide_index=True,width="stretch")
    st.caption(f"Selected {model['model']} by rolling-origin MAE: {model['rolling_mae']}. {model['note']}")
    st.markdown("### Do night customers order more during the day?")
    behavior=read_csv('day_behavior.csv');st.dataframe(behavior,hide_index=True,width="stretch")
    st.caption("Observed day frequency is nearly identical. This comparison is descriptive and self-selected; the randomized day-frequency comparison is on the experiment page.")
else:
    heading("Ask the data","Query-backed assistant · local, deterministic natural-language routing · no fabricated answers or external model.")
    st.caption("Supported intents: worst / profitable city, contribution margin, AOV, on-time, repeat, refund, night share, GMV, duplicate, UTC, free delivery, delivered orders. Uses the official full cohort and displays its SQL.")
    q=st.text_input("Your question",placeholder="Which city loses the most money at night?")
    if q:
        t=q.lower()
        routes=[(r'worst|most negative|which city|loses|loss',7),(r'duplicate',10),(r'utc|timezone',11),(r'free.delivery|experiment|lift|control',12),(r'refund rate|refund %',9),(r'repeat|habit',8),(r'on.time|promised|late',5),(r'aov|average order',4),(r'share|night percent|night %',3),(r'net gmv|gmv by city|rank',2),(r'margin|profit',6),(r'delivered|total order|how many orders',1)]
        found=next((i for pattern,i in routes if re.search(pattern,t)),None)
        if found:
            row=read_csv('answers.csv').query('question_number==@found').iloc[0]
            st.markdown(f"**{row.question}**");st.dataframe(pd.DataFrame(json.loads(row.answer)).round(4),hide_index=True,width="stretch")
            st.code(row['query'],language='sql')
        else:st.warning("I couldn't match this to a verified intent. Try one of the examples above.")
st.divider()
st.markdown("[Source repository](https://github.com/SahilMGaikwad/zippto-night-owl)  ·  [CFO report &amp; 12 answers](https://raw.githubusercontent.com/SahilMGaikwad/zippto-night-owl/main/Zippto_Night_Owl_Report.pdf)")
st.caption("Official competition dataset v1.1 · INR · IST")
