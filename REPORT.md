# Zippto Night Owl: report

## CFO memo
**Decision:** Do not keep night delivery as it runs today. End free night delivery now. Give nights a time-boxed test with a fee, and close them in Hyderabad and Gurugram if they stay loss-making.

**Evidence**
1. Night orders lose INR 21.52 each after store cost; day orders earn INR 97.17. Hyderabad (-52.14) and Gurugram (-50.65) are worst; Mumbai (-9.41) and Bengaluru (-1.77) are near break-even.
2. Free delivery raised night orders per user 14.9%, but the lift fell from 36.6% in week 1 to about 0% in week 8. Margin per assigned user (before fixed cost) fell INR 7.47 (95% CI 1.16 to 13.77).
3. No sign that free delivery builds a day habit: day orders per user +1.0% (not significant).

**Risks:** A fee may cut volume, and store cost is fixed, so loss per order can rise. The test compares free with paid delivery, not night delivery with no night delivery. Only 8 weeks of data.

## M1 Data quality
| Issue | Rows | Fix |
|---|---|---|
| Duplicate order_id + status across app and legacy_pos | 3,702 | kept one (340,249 → 336,547) |
| Test orders (is_test) | 900 | removed (→ 335,647) |
| UTC timestamps (raw rows) | 102,224 | +5:30 to IST |
| City spellings (raw rows changed) | 56,831 | mapped to 4 cities |
| Refunds as negative rows | 10,005 | linked to the original order by order_id |
| Cancelled | 8,661 | excluded |
| Final delivered orders | 316,981 | |

## M2 Unit economics
Revenue = 22% of (GMV - discount) + delivery fee. Margin = revenue - rider cost by hour - INR 7 packaging - night store cost (2,300 × 16 stores × 56 nights = INR 20.6 lakh).
Night hours: about -21 to -22 per order. 06:00-22:00: about +97 to +99. 22:00-24:00: about +90.

By city and hour band (INR per order, since launch):

| city      |   00-04 |   04-12 |   12-18 |   18-22 |   22-24 |
|:----------|--------:|--------:|--------:|--------:|--------:|
| Bengaluru |   -1.77 |   97.7  |   98.93 |   97.02 |   88.85 |
| Gurugram  |  -50.65 |   98.12 |   98.86 |   98.25 |   90.26 |
| Hyderabad |  -52.14 |   96.94 |   97.84 |   98.24 |   91.37 |
| Mumbai    |   -9.41 |   97.62 |   97.93 |   98.07 |   90.41 |

Refunds are not in the cost sheet's formula. Deducting them fully gives night -34.44, day +86.76: same conclusion.

## M3 Answers (queries use the frames in analysis.ipynb)
| # | Answer | Query |
|---|---|---|
| 1 | 316,981 | len(d) |
| 2 | Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52 | p.groupby("city").gmv.sum()-p.groupby("city").refund.sum() |
| 3 | 16.89% | len(night)/len(p) |
| 4 | night 475.08, day 575.30 | night.gmv.mean(), day.gmv.mean() |
| 5 | night 80.31%, day 66.58% | night.on_time.mean(), day.on_time.mean() |
| 6 | night -21.52, day 97.17 | (night.cm_var.sum()-fixed)/len(night), day.cm_var.mean() |
| 7 | Hyderabad (-52.14) | (city cm_var sum - city store cost) / city night orders |
| 8 | 85.72% | (night.groupby("customer_id").size()>=2).mean() |
| 9 | night 2.72%, day 1.81% | refund.sum()/gmv.sum() |
| 10 | 3,702 | o.duplicated(["order_id","status"]).sum() |
| 11 | 102,224 | raw.created_at.str.endswith("Z").sum() |
| 12 | free 0.7467, control 0.6501, lift 14.9% | night orders per assigned user, zeros included |

## M4 Experiment
- Randomisation: 21,098 free vs 20,902 control (SRM p=0.34); city balance p=0.49; pre-launch orders p=0.83.
- Night orders per user: +0.097 (95% CI 0.067 to 0.126).
- Conversion: 21.5% vs 21.2%, +0.35 points (95% CI -0.43 to 1.14, p=0.38). Night AOV: -0.45 (p=0.88). So the lift is frequency, not new night users.
- Margin per user (all orders since launch, before fixed cost): -7.47 (CI -13.77 to -1.16).
- Novelty: weekly lift 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0%. The 8-week average overstates the lasting effect.

## M7 AI judgment
(Write this yourself: what Claude did, what you checked by hand, and one mistake you found.)
