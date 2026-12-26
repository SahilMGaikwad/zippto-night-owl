"""Canonical ETL. Run from repo root: python -m prepare."""
from pathlib import Path
import json, urllib.request, zipfile
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parent
RAW=ROOT/'data/raw'
OUT=ROOT/'outputs'
URL='https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip'
LAUNCH=pd.Timestamp('2026-09-28')
START=pd.Timestamp('2026-08-03')
END=pd.Timestamp('2026-11-23')  # exclusive order cohort end, 16 complete weeks
MAP={'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
     'mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram',
     'hyderabad':'Hyderabad','hyd':'Hyderabad'}

def ensure_outputs():
    """Extract the shipped, reproducible outputs when deploying a fresh clone."""
    archive=ROOT/'analytics_data.zip'
    if not (OUT/'orders.parquet').exists() and archive.exists():
        OUT.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                name=Path(member.filename)
                if name.parent != Path('.') or name.name != member.filename or member.is_dir():
                    raise ValueError('Invalid analysis archive member')
                (OUT/name.name).write_bytes(z.read(member))

def download():
    if not (RAW/'orders.csv').exists():
        RAW.mkdir(parents=True,exist_ok=True)
        archive=RAW.parent/'zippto.zip'
        urllib.request.urlretrieve(URL,archive)
        with zipfile.ZipFile(archive) as z:
            # Extract only explicitly expected files, not arbitrary archive paths.
            for name in ['orders.csv','customers.csv','stores.csv','riders.csv',
                         'experiment_assignment.csv','cost_sheet.json','cost_rider_by_hour.csv','README.md','questions.md']:
                (RAW/name).write_bytes(z.read(name))

def timestamp_ist(df):
    """Do not assume naive app values are UTC; only legacy/Z values are UTC."""
    legacy=df.source_system.eq('legacy_pos')
    assert legacy.equals(df.created_at.str.endswith('Z')), 'Unexpected timezone markers'
    ts=pd.to_datetime(df.created_at.where(~legacy),format='%Y-%m-%d %H:%M:%S')
    return ts.fillna(pd.to_datetime(df.created_at.where(legacy),utc=True)
                     .dt.tz_convert('Asia/Kolkata').dt.tz_localize(None))

def build():
    download(); OUT.mkdir(exist_ok=True)
    d=pd.read_csv(RAW/'orders.csv')
    stores=pd.read_csv(RAW/'stores.csv')
    assignment=pd.read_csv(RAW/'experiment_assignment.csv')
    customers=pd.read_csv(RAW/'customers.csv')
    riders=pd.read_csv(RAW/'riders.csv')
    costs=json.loads((RAW/'cost_sheet.json').read_text())
    hourly=pd.read_csv(RAW/'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
    raw=len(d); raw_utc=int(d.source_system.eq('legacy_pos').sum())
    raw_alias=int((d.city!=d.city.str.strip().str.lower().map(MAP)).sum())
    raw_test=int(d.is_test.sum())
    exact=int(d.duplicated().sum()); duplicated=int(d.duplicated('order_id').sum())
    d['ts_ist']=timestamp_ist(d)
    d['city_canonical']=d.city.str.strip().str.lower().map(MAP)
    assert d.city_canonical.notna().all()
    # All copies must agree AFTER normalization; don't arbitrarily keep conflicting money/time.
    cols=[c for c in d.columns if c not in ['city','created_at','source_system']]
    assert not d[cols].duplicated('order_id',False).empty
    assert d[cols].drop_duplicates().order_id.is_unique, 'Duplicate ID has conflicting canonical fields'
    # Count hour and night membership changes from naive wall-clock interpretation.
    naive=pd.to_datetime(d.created_at.str.replace('T',' ',regex=False).str.replace('Z','',regex=False),format='%Y-%m-%d %H:%M:%S')
    night_changed=int((naive.dt.hour.lt(4)!=d.ts_ist.dt.hour.lt(4)).sum())
    launch_changed=int((naive.ge(LAUNCH)!=d.ts_ist.ge(LAUNCH)).sum())
    d=d.drop_duplicates('order_id').copy(); after_dedup=len(d)
    clean_alias=int((d.city!=d.city_canonical).sum()); clean_utc=int(d.source_system.eq('legacy_pos').sum())
    d['city']=d.pop('city_canonical')
    d=d[~d.is_test].copy(); after_test=len(d)
    assert d.store_id.isin(stores.store_id).all() and d.customer_id.isin(customers.customer_id).all()
    assert d.rider_id.isin(riders.rider_id).all()
    assert (d.city==d.store_id.map(stores.set_index('store_id').city)).all()
    assert assignment.customer_id.is_unique and customers.customer_id.is_unique
    refunds=d[d.status.eq('REFUNDED')].copy()
    refunds['parent_id']=refunds.order_id.str.replace(r'-R$','',regex=True)
    assert refunds.gmv.lt(0).all()
    orders=d[d.status.eq('DELIVERED')].copy()
    assert orders.order_id.is_unique and orders.delivered_minutes.notna().all()
    assert orders.ts_ist.ge(START).all() and orders.ts_ist.lt(END).all()
    matched=refunds.parent_id.isin(orders.order_id)
    refund_total=-refunds[matched].groupby('parent_id').gmv.sum()
    orders['refund']=orders.order_id.map(refund_total).fillna(0)
    assert (orders.refund<=orders.gmv+0.01).all()
    orders['net_gmv']=orders.gmv-orders.refund
    orders['date']=orders.ts_ist.dt.normalize()
    orders['hour']=orders.ts_ist.dt.hour
    orders['band']=np.where(orders.hour.lt(4),'Night','Day')
    orders['since_launch']=orders.ts_ist.ge(LAUNCH)
    orders['week']=((orders.date-START).dt.days//7+1).astype(int)
    orders['on_time']=orders.delivered_minutes.le(orders.promised_minutes)
    orders['experiment_group']=orders.customer_id.map(assignment.set_index('customer_id').experiment_group)
    assert orders.experiment_group.notna().all()
    orders['rider_cost']=orders.hour.map(hourly)
    orders['packaging_cost']=costs['packaging_cost_per_order']
    # Literal formula in official cost sheet. Refund-adjusted goods margin is a sensitivity.
    orders['net_revenue']=costs['gross_margin_on_goods']*(orders.gmv-orders.discount)+orders.delivery_fee
    orders['refund_adjusted_revenue']=orders.net_revenue-costs['gross_margin_on_goods']*orders.refund
    night=orders.since_launch & orders.band.eq('Night')
    enabled=stores[stores.night_enabled]
    assert orders.loc[night,'store_id'].isin(enabled.store_id).all()
    dates=pd.date_range(LAUNCH,END-pd.Timedelta(days=1),freq='D')
    ledger=enabled[['store_id','city']].merge(pd.DataFrame({'date':dates}),how='cross')
    counts=orders[night].groupby(['store_id','date']).size().rename('night_orders')
    ledger=ledger.merge(counts,on=['store_id','date'],how='left')
    ledger['night_orders']=ledger.night_orders.fillna(0).astype(int)
    ledger['cost']=costs['night_store_cost_per_store_per_night_inr']
    ledger['zero_order_cost']=ledger.cost.where(ledger.night_orders.eq(0),0)
    ledger['week']=((ledger.date-START).dt.days//7+1).astype(int)
    orders=orders.merge(ledger[['store_id','date','night_orders','cost']],on=['store_id','date'],how='left')
    orders['store_cost']=np.where(orders.since_launch & orders.band.eq('Night'),orders.cost/orders.night_orders,0)
    orders['margin']=orders.net_revenue-orders.rider_cost-orders.packaging_cost-orders.store_cost
    orders['refund_adjusted_margin']=orders.margin-costs['gross_margin_on_goods']*orders.refund
    assert np.isclose(orders.store_cost.sum()+ledger.zero_order_cost.sum(),ledger.cost.sum())
    assert abs(orders.refund.sum()-(-refunds.loc[matched,'gmv'].sum()))<.01
    # Public dashboard only needs pseudonymous customer keys and operational measures.
    keep=['order_id','customer_id','store_id','city','ts_ist','date','hour','band','since_launch','week','experiment_group',
          'gmv','refund','net_gmv','discount','delivery_fee','on_time','net_revenue','rider_cost','packaging_cost',
          'store_cost','margin','refund_adjusted_margin']
    orders=orders[keep]
    pre=orders[~orders.since_launch].groupby('customer_id').size().rename('pre_orders')
    post=orders[orders.since_launch].copy()
    n=post[post.band.eq('Night')]
    day=post[post.band.eq('Day')]
    users=assignment.merge(customers,on='customer_id',validate='one_to_one')
    for label,series in [('pre_orders',pre),('night_orders',n.groupby('customer_id').size()),('day_orders',day.groupby('customer_id').size()),
                         ('night_gmv',n.groupby('customer_id').gmv.sum()),('night_margin',n.groupby('customer_id').margin.sum())]:
        users[label]=users.customer_id.map(series).fillna(0)
    audit={'raw_rows':raw,'raw_utc':raw_utc,'raw_city_aliases':raw_alias,'raw_test':raw_test,'exact_duplicate_rows':exact,
           'duplicate_rows_removed':duplicated,'nonexact_duplicate_rows':duplicated-exact,'after_dedup':after_dedup,
           'city_aliases_after_dedup':clean_alias,'utc_after_dedup':clean_utc,'raw_night_classification_changed':night_changed,
           'raw_launch_membership_changed':launch_changed,'test_removed':after_dedup-after_test,'after_test':after_test,
           'refund_rows':len(refunds),'refund_matched':int(matched.sum()),'refund_unmatched':int((~matched).sum()),
           'cancelled_removed':int(d.status.eq('CANCELLED').sum()),'delivered_orders':len(orders),
           'canonical_city_errors_after':int((orders.city!=orders.store_id.map(stores.set_index('store_id').city)).sum()),
           'duplicates_after':int(orders.order_id.duplicated().sum()),'missing_required_after':int(orders.isna().sum().sum()),
           'night_store_days':len(ledger),'zero_order_store_nights':int(ledger.night_orders.eq(0).sum()),'night_store_cost':float(ledger.cost.sum())}
    orders.to_parquet(OUT/'orders.parquet',index=False)
    ledger.to_parquet(OUT/'store_nights.parquet',index=False)
    users.to_parquet(OUT/'users.parquet',index=False)
    (OUT/'audit.json').write_text(json.dumps(audit,indent=2))
    (OUT/'costs.json').write_text(json.dumps(costs,indent=2))
    print(json.dumps(audit,indent=2))
    return orders,ledger,users,audit
if __name__=='__main__': build()
