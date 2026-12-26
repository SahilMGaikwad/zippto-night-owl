# 20-minute AI walkthrough preparation

You must understand the project, not memorize sentences. Open each file and run each command before submitting. Explain the reasoning in your own words.

## 1. Start with the business decision (one minute)

The CFO is right about current contribution: night margin is -₹21.52 per delivered order, day +₹97.17. The Growth team is right that the free-delivery experiment increased frequency (+14.85%), but the lift fades and margin/user is worse. Recommend a targeted paid pilot, not blanket expansion.

## 2. Explain the five cleaning issues

- Why not remove only identical rows? **3,702** duplicate IDs versus **1,133** identical whole rows. The remaining copies differ in aliases/time representations. Convert city/time first, confirm every canonical field agrees, then keep one ID.
- Why IST? 102,224 raw rows are UTC; 18:30 UTC becomes 00:00 IST next day. Treating it as 18:30 would miss night orders; 17,710 raw classification flags change.
- How handle city aliases? Trim whitespace, lowercase, map all 13 representations to 4 canonical cities, validate against stores.
- Why not count refunds as orders? O...-R is a refund event rather than a delivered order; join negative amount back to original order. All 10,005 remaining refund events link. Q2 and Q9 use refund-adjusted GMV.
- Why remove tests and cancelled? They do not represent delivered real purchases. Waterfall: 340,249 - 3,702 - 900 - 10,005 - 8,661 = 316,981.

## 3. Explain margin formula and store nights

Example: GMV ₹500, discount ₹50, fee ₹15, rider ₹58, packaging ₹7, 40 orders at one enabled store that night. Revenue = 0.22 × 450 + 15 = ₹114. Store cost/order = ₹2,300/40 = ₹57.50. CM = 114 − 58 − 7 − 57.50 = -₹8.50. A store with zero orders still incurs ₹2,300, so it remains in the ledger.

16 stores × 56 nights × 2,300 = ₹2,060,800. Actual all 896 store-nights have orders. Night mean allocated store cost ≈₹70.23. Night CM -₹21.52; after refund-adjusted goods margin sensitivity -₹24.36. Explain official cost sheet vs alternative.

## 4. Explain the randomized experiment

- Everyone assigned is denominator: free 21,098; control 20,902. Zero orders count as zero, not dropped.
- SRM p=.339, city balance p=.492, pre-period frequency p=.826: no detected imbalance, not proof.
- Conversion is % of assigned users with at least one delivered night order. Difference ~0.35 percentage point, CI crosses zero; no strong evidence.
- Frequency: 0.747 vs 0.650 night orders/user; 14.85% lift; positive CI 10.09–19.83%. AOV difference ~₹0.99, CI crosses zero.
- Margin/order treatment -₹32.91 vs control -₹8.31; margin/user difference -₹19.17. Variable-only difference -₹12.48/user; economics worsen even without allocating shared fixed costs.
- Why use users, not orders? Treatment assigned to customer. Orders by same customer are correlated. The delta method uses customer-level totals and order counts for AOV/margin ratios.
- 95% CI is uncertainty range under method assumptions, not a guarantee. p<.05 is evidence against no effect, not proof of commercial value.
- Week 9 lift 36.57%, week 16 -0.03%, consistent with novelty. Weekly comparisons are exploratory and repeated-user weeks are correlated; no independent time randomization.
- Could result be wrong? Sample imbalance checks have limited power; shared stores cause interference; only 8-week follow-up; fee effects may differ by city; no inventory/spoilage/lifetime value data. Future trial needed.

## 5. Explain architecture quickly

Raw CSV -> prepare.py (clean order fact + fixed-cost ledger + assigned-user table) -> analyze.py (SQLite SQL + stats) -> outputs/ -> app.py (Streamlit, filters, charts) + report.py (PDF). Each page displays source-derived values, no fabricated figures. Data stored as Parquet to avoid repeatedly loading raw CSVs.

## 6. Demo checklist

Start overview, select Night and weeks 9–16 (29,343 orders, -₹21.52 CM); check all cities; choose Hyderabad then store; show hourly heatmap, full experiment CI table, data quality waterfall, any SQL question, forecast, and query intent. Explain why the full official answer/experiment pages intentionally do not change with dashboard filters.

## 7. AI judgment

Actually observed: original city mapping lowercased but did not trim whitespace. The recognized-city assertion failed for 20,665 raw rows (11,624 Bengaluru + 9,041 Hyderabad aliases). Checked repr(city) and fixed strip().lower(). Added assertions, tests and independently compared key SQL outputs to pandas. Be honest that AI helped substantially; do not say you wrote everything unaided. Review every code path before accepting the contest declaration.

## Practice exercises

1. Change the launch boundary in a disposable copy, explain why Q3 changes; revert it.
2. Run SQL Q8 in SQLite and explain the denominator.
3. Calculate one order's margin manually; inspect one store-day and reconcile cost.
4. Filter only control stores/users; explain what app metrics represent and why experiment stays global.
5. Explain why the forecast cannot establish long-run demand and why the ask-data assistant only answers supported intents.
