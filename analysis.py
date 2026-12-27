import json, numpy as np, pandas as pd
from scipy import stats
R = lambda f: pd.read_csv(f"data/{f}.csv")
raw, stores, cust, exp = R("orders"), R("stores"), R("customers"), R("experiment_assignment")
cost = json.load(open("data/cost_sheet.json"))
rider = R("cost_rider_by_hour").set_index("hour").rider_cost_per_order
LAUNCH = pd.Timestamp("2026-09-28")

o = raw.copy()
# 1. timestamps: trailing Z = UTC, convert to IST (+5:30)
utc = o.created_at.str.endswith("Z")
o["ts"] = pd.to_datetime(o.created_at.str.rstrip("Z"), format="mixed")
o.loc[utc, "ts"] += pd.Timedelta("5h30min")
# 2. city spellings
o["city"] = o.city.str.strip().str.lower().replace(
    {"bombay":"mumbai","bangalore":"bengaluru","blr":"bengaluru","gurgaon":"gurugram","hyd":"hyderabad"}).str.title()
# 3. duplicates: same order_id + status (one copy from each source system)
dup = o.duplicated(["order_id","status"])
g = o.groupby(["order_id","status"])[["customer_id","store_id","gmv","ts","city"]].nunique()
print("duplicate groups that disagree:\n", (g > 1).sum())
o = o[~dup]
n_dedup = len(o)
# 4. test orders
test = o.is_test.astype(str).eq("True"); o = o[~test]
# 5. split sales and refunds, link refunds to their order
ref = o[o.status=="REFUNDED"].assign(order_id=lambda d: d.order_id.str.removesuffix("-R"))
d = o[o.status=="DELIVERED"].copy()
amt = (-ref.groupby("order_id").gmv.sum())
d["refund"] = d.order_id.map(amt).fillna(0)
print("refunds without a delivered order:", (~amt.index.isin(d.order_id)).sum())
d["hour"] = d.ts.dt.hour
d["night"] = d.hour < 4
d["post"] = d.ts >= LAUNCH
d["on_time"] = d.delivered_minutes <= d.promised_minutes
d["revenue"] = cost["gross_margin_on_goods"]*(d.gmv-d.discount) + d.delivery_fee
d["cm_var"] = d.revenue - d.hour.map(rider) - cost["packaging_cost_per_order"]
# night store cost: every night-enabled store, every night since launch
nights = (d.ts.max().normalize() - LAUNCH).days + 1
n_stores = int(stores.night_enabled.sum())
fixed = cost["night_store_cost_per_store_per_night_inr"]*n_stores*nights
# spread it over the store-night's orders; empty store-nights stay in the totals
key = [d.store_id, d.ts.dt.date]
d["store_cost"] = np.where(d.night & d.post, cost["night_store_cost_per_store_per_night_inr"] / d.groupby(key+[d.night]).order_id.transform("size"), 0)

p = d[d.post]; night, day = p[p.night], p[~p.night]
print("\nCLEANING: raw", len(raw), "dups", dup.sum(), "after", n_dedup, "test", test.sum(), "cancelled", (o.status=="CANCELLED").sum(), "refund rows", len(ref), "UTC", utc.sum(), "city rows changed", (raw.city!=raw.city.str.strip().str.title()).sum())
print("nights", nights, "night stores", n_stores, "fixed", fixed, "max ts", d.ts.max())
print("night orders at non-night stores:", (~night.store_id.isin(stores[stores.night_enabled].store_id)).sum())
print("Q1", len(d))
print("Q2", (p.groupby("city").gmv.sum()-p.groupby("city").refund.sum()).sort_values(ascending=False).round(2).to_dict())
print("Q3", round(100*len(night)/len(p),2), len(night), len(p))
print("Q4 night, day", night.gmv.mean().round(2), day.gmv.mean().round(2))
print("Q5", round(100*night.on_time.mean(),2), round(100*day.on_time.mean(),2))
cm_n = (night.cm_var.sum()-fixed)/len(night); cm_d = day.cm_var.mean()
print("Q6 night, day", round(cm_n,2), round(cm_d,2))
print("  if refunds also deducted", round(cm_n-night.refund.mean(),2), round(cm_d-day.refund.mean(),2))
per_city = stores[stores.night_enabled].groupby("city").size()*nights*cost["night_store_cost_per_store_per_night_inr"]
c = night.groupby("city").cm_var.agg(["sum","size"])
print("Q7", ((c["sum"]-per_city)/c["size"]).sort_values().round(2).to_dict())
k = night.groupby("customer_id").size()
print("Q8", round(100*(k>=2).mean(),2))
print("Q9", round(100*night.refund.sum()/night.gmv.sum(),2), round(100*day.refund.sum()/day.gmv.sum(),2))
print("Q10", dup.sum(), "Q11", utc.sum())

# experiment: one row per ASSIGNED user, zeros included
u = exp.set_index("customer_id")
u["night_orders"] = night.groupby("customer_id").size()
u["day_orders"] = day.groupby("customer_id").size()
u["margin"] = p.groupby("customer_id").cm_var.sum()
u["pre_orders"] = d[~d.post].groupby("customer_id").size()
u["night_aov"] = night.groupby("customer_id").gmv.mean()
u = u.fillna({c:0 for c in ["night_orders","day_orders","margin","pre_orders"]})
u["converted"] = (u.night_orders>0).astype(float)
grp = u.experiment_group
n = grp.value_counts()
print("\nQ12", u.groupby(grp).night_orders.mean().round(4).to_dict(), n.to_dict())
print("SRM p", stats.chisquare(n).pvalue)
u = u.join(cust.set_index("customer_id").city)
print("city balance p", stats.chi2_contingency(pd.crosstab(u.city,grp)).pvalue)
for m in ["pre_orders","converted","night_orders","night_aov","day_orders","margin"]:
    a = u.loc[grp=="free_delivery",m].dropna(); b = u.loc[grp=="control",m].dropna()
    diff = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
    print(f"{m}: free {a.mean():.4f} ctrl {b.mean():.4f} diff {diff:.4f} CI [{diff-1.96*se:.4f}, {diff+1.96*se:.4f}] lift {100*diff/b.mean():.1f}% p {stats.ttest_ind(a,b,equal_var=False).pvalue:.3g}")
x = night.assign(g=night.customer_id.map(exp.set_index("customer_id").experiment_group), week=(night.ts-LAUNCH).dt.days//7+1)
w = x.groupby(["week","g"]).size().unstack()/n
w["lift_%"] = 100*(w.free_delivery/w.control-1)
print(w.round(4))
print("night fee by group", x.groupby("g").delivery_fee.mean().to_dict())
print("night margin/order by group (variable only)", x.groupby("g").cm_var.mean().round(2).to_dict())
print("hour band CM", p.assign(c=p.cm_var-p.store_cost).groupby("hour").c.mean().round(1).to_dict())

d["group"] = d.customer_id.map(exp.set_index("customer_id").experiment_group)
d["margin"] = d.cm_var - d.store_cost
d["week"] = d.ts.dt.to_period("W").dt.start_time.dt.date
d[["order_id","customer_id","store_id","city","week","hour","group","gmv","refund","margin","on_time"]].to_csv("clean_orders.csv.gz", index=False)
