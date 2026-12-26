"""Independently reconcile all 12 scored answers from the official CSVs.

No imports from prepare.py or analyze.py; no dependency on processed orders.
Usage: python validate_raw.py data/raw outputs/answers.csv
"""
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

raw = Path(sys.argv[1] if len(sys.argv) > 1 else 'data/raw')
answer_file = Path(sys.argv[2] if len(sys.argv) > 2 else 'outputs/answers.csv')

def rows(name):
    with (raw / name).open(newline='', encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)

stores = {r['store_id']: r for r in rows('stores.csv')}
assignment = {r['customer_id']: r['experiment_group']
              for r in rows('experiment_assignment.csv')}
rider = {int(r['hour']): float(r['rider_cost_per_order'])
         for r in rows('cost_rider_by_hour.csv')}
cost = json.loads((raw / 'cost_sheet.json').read_text())
launch = datetime(2026, 9, 28)
end = datetime(2026, 11, 23)
unique = {}
utc = duplicate = 0
for r in rows('orders.csv'):
    utc += r['created_at'].endswith('Z')
    if r['order_id'] in unique:
        duplicate += 1
    else:
        unique[r['order_id']] = r
refunds = defaultdict(float)
for r in unique.values():
    if r['status'] == 'REFUNDED' and r['is_test'] == 'False':
        refunds[r['order_id'].removesuffix('-R')] -= float(r['gmv'])

# Independent aggregation: subtract fixed costs in total, not at order level.
delivered = 0
groups = defaultdict(Counter)
city_net = Counter()
city_night = defaultdict(Counter)
repeat = Counter()
frequency = Counter()
for r in unique.values():
    if r['is_test'] != 'False' or r['status'] != 'DELIVERED':
        continue
    delivered += 1
    stamp = r['created_at']
    ts = datetime.fromisoformat(stamp.removesuffix('Z'))
    if stamp.endswith('Z'):
        ts += timedelta(hours=5, minutes=30)
    if not launch <= ts < end:
        continue
    band = 'Night' if ts.hour < 4 else 'Day'
    gmv = float(r['gmv'])
    refund = refunds[r['order_id']]
    variable = (cost['gross_margin_on_goods'] *
                (gmv - float(r['discount'])) + float(r['delivery_fee'])
                - rider[ts.hour] - cost['packaging_cost_per_order'])
    city = stores[r['store_id']]['city']  # canonical dimension, not alias mapping
    groups[band].update({'n': 1, 'gmv': gmv, 'refund': refund,
                         'on_time': int(float(r['delivered_minutes']) <= float(r['promised_minutes'])),
                         'variable': variable})
    city_net[city] += gmv - refund
    if band == 'Night':
        city_night[city].update({'n': 1, 'variable': variable})
        repeat[r['customer_id']] += 1
        frequency[assignment[r['customer_id']]] += 1

fixed = Counter()
for s in stores.values():
    if s['night_enabled'] == 'True':
        fixed[s['city']] += (end - launch).days * cost['night_store_cost_per_store_per_night_inr']
n, d = groups['Night'], groups['Day']
band_order = ['Night', 'Day']
worst = min(city_night, key=lambda c: (city_night[c]['variable'] - fixed[c]) / city_night[c]['n'])
assigned = Counter(assignment.values())
free = frequency['free_delivery'] / assigned['free_delivery']
control = frequency['control'] / assigned['control']
expected = {
    1: [{'delivered_orders': delivered}],
    2: [{'city': c, 'net_gmv': round(v, 2), 'rank': i}
        for i, (c, v) in enumerate(city_net.most_common(), 1)],
    3: [{'night_pct': 100*n['n']/(n['n']+d['n'])}],
    4: [{'band': b, 'aov': groups[b]['gmv']/groups[b]['n']} for b in band_order],
    5: [{'band': b, 'on_time_pct': 100*groups[b]['on_time']/groups[b]['n']} for b in band_order],
    6: [{'band': b, 'margin_per_order':
         (groups[b]['variable']-(sum(fixed.values()) if b == 'Night' else 0))/groups[b]['n']}
        for b in band_order],
    7: [{'city': worst, 'margin_per_night_order':
         (city_night[worst]['variable']-fixed[worst])/city_night[worst]['n']}],
    8: [{'repeat_pct': 100*sum(v >= 2 for v in repeat.values())/len(repeat)}],
    9: [{'band': b, 'refund_pct': 100*groups[b]['refund']/groups[b]['gmv']} for b in band_order],
    10: [{'duplicate_rows_removed': duplicate}],
    11: [{'raw_utc_rows': utc}],
    12: [{'free_delivery': free, 'control': control, 'lift_pct': 100*(free/control-1)}]
}
with answer_file.open(newline='', encoding='utf-8') as f:
    actual = {int(r['question_number']): json.loads(r['answer']) for r in csv.DictReader(f)}

assert set(actual) == set(expected), 'Missing or extra questions'
for q, result in expected.items():
    assert len(result) == len(actual[q]), (q, 'row count')
    for a, b in zip(result, actual[q]):
        assert a.keys() == b.keys(), (q, 'columns')
        for k, v in a.items():
            assert (math.isclose(v, b[k], rel_tol=1e-9, abs_tol=1e-6)
                    if isinstance(v, (int, float)) else v == b[k]), (q, k, v, b[k])
    print(f'Q{q:02d}: PASS — {json.dumps(result)}')
print(f'All {len(expected)} answers match. Fixed store cost reconciled independently: INR {sum(fixed.values()):,.0f}.')
