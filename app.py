import pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
d = st.cache_data(pd.read_csv)("clean_orders.csv.gz")
d["band"] = pd.cut(d.hour, [-1,3,11,17,21,23], labels=["Night 00-04","Morning 04-12","Afternoon 12-18","Evening 18-22","Late 22-24"]).astype(str)
d["group"] = d.group.fillna("unassigned")
st.title("Zippto Night Owl")
for col, label in [("city","City"),("band","Hour band"),("week","Week"),("group","Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()))
    if pick: d = d[d[col].isin(pick)]
if d.empty: st.stop()
def kpis(x):
    n = x.groupby("customer_id").size()
    return {"Orders": len(x), "Net GMV": x.gmv.sum()-x.refund.sum(), "AOV": x.gmv.mean(),
            "Margin/order": x.margin.mean(), "Repeat %": 100*(n>=2).mean(), "On-time %": 100*x.on_time.mean()}
for c, (k, v) in zip(st.columns(6), kpis(d).items()):
    c.metric(k, f"{v:,.0f}" if k in ("Orders","Net GMV") else f"{v:,.1f}")
metric = st.selectbox("Trend metric", list(kpis(d)))
st.line_chart(pd.Series({w: kpis(x)[metric] for w, x in d.groupby("week")}))
st.subheader("Drill down")
by = st.selectbox("Break down by", ["city","band","hour","group","store_id"])
st.dataframe(pd.DataFrame({k: kpis(x) for k, x in d.groupby(by)}).T)
store = st.selectbox("Store detail", sorted(d.store_id.unique()))
st.dataframe(d[d.store_id==store].head(500))
st.caption("Delivered, cleaned orders. Margin includes night store cost since launch; refunds are not deducted from margin.")
