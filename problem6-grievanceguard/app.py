"""GrievanceGuard AI officer console.  streamlit run app.py"""
import io
import json
import os
from pathlib import Path

import joblib
import pandas as pd
import plotly.express as px
import streamlit as st

from grie import features as F
from grie import spikes as S
from grie import store
from grie.data import load
from grie.engine import action_queue, train_bundle
from grie.models import reason_codes
from grie.text import suggest, train_text

st.set_page_config(page_title="GrievanceGuard AI", page_icon="⚡", layout="wide")
st.markdown("""<style>
[data-testid="stSidebar"]{background:#0B1533} [data-testid="stSidebar"] *{color:#E8EEFB}
[data-testid="stSidebar"] button *{color:#0B1533}
h1,h2,h3{color:#0B1533} [data-testid="stMetric"]{background:#F3F6FD;border-radius:10px;padding:12px 16px}
.block-container{padding-top:3rem}</style>""", unsafe_allow_html=True)
BLUE = "#1F6FEB"
MODEL = Path(os.getenv("GRIE_MODEL", "artifacts/model.joblib"))
DATA = os.getenv("GRIE_DATA", "data_synthetic/complaints.csv")
con = store.connect()

# ---------- authentication ----------
if "user" not in st.session_state:
    st.title("GrievanceGuard AI")
    st.caption("Authorised users only. Create accounts with: python manage.py add-user NAME officer")
    with st.form("login"):
        name = st.text_input("User name")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            role = store.verify(con, name, pw)
            st.session_state.tries = st.session_state.get("tries", 0) + 1
            if st.session_state.tries > 5:
                st.error("Too many attempts in this session.")
            elif role:
                st.session_state.user, st.session_state.role = name, role
                store.log(con, name, "login")
                st.rerun()
            else:
                st.error("Invalid user name or password.")
    st.stop()
user, role = st.session_state.user, st.session_state.role

PAGES = ["Overview", "Data Ingestion", "Data Validation", "Risk Detection", "Recurrence Intelligence",
         "Spike Detection", "Explainable Risk", "Action Queue", "Incident Investigation",
         "Officer Response Center", "Model Performance", "System Health"]
st.sidebar.title("⚡ GrievanceGuard AI")
page = st.sidebar.radio("Module", PAGES, label_visibility="collapsed")
st.sidebar.caption(f"Signed in: {user} ({role})")
if st.sidebar.button("Sign out"):
    store.log(con, user, "logout")
    st.session_state.clear()
    st.rerun()


@st.cache_data(show_spinner="Loading data")
def read(src):
    return load(io.BytesIO(src) if isinstance(src, bytes) else src)


@st.cache_resource(show_spinner="Loading model")
def bundle_from(path, stamp):
    return joblib.load(path)


@st.cache_data(show_spinner="Scoring open complaints")
def queue_for(_df, _b, key):
    return action_queue(_df, _b)


@st.cache_data(show_spinner="Scanning for unusual volume")
def alerts_for(_df, key):
    return S.detect(_df)


src = st.session_state.get("upload", DATA)
try:
    df, report = read(src)
except (ValueError, FileNotFoundError, pd.errors.ParserError) as e:
    st.error(f"Could not load data: {e}")
    st.stop()
if "upload" not in st.session_state and "synthetic" in DATA:
    st.warning("SYNTHETIC DEMONSTRATION DATA. Nothing shown here describes a real utility.")
bundle = st.session_state.get("bundle")
if bundle is None and MODEL.exists():
    bundle = bundle_from(str(MODEL), MODEL.stat().st_mtime)
if bundle is None and page not in ("Data Ingestion", "Data Validation"):
    st.info("No trained model yet. Go to Data Ingestion and train one.")
    st.stop()
key = f"{report['rows_used']}-{report['extract_time']}-{bundle and bundle['test_start']}"
q = queue_for(df, bundle, key) if bundle else pd.DataFrame()

st.title(page)

if page == "Overview":
    c = st.columns(4)
    c[0].metric("Open complaints", f"{len(q):,}")
    c[1].metric("Past target", f"{int(q.overdue.sum()) if len(q) else 0:,}")
    c[2].metric("High risk, not yet late", f"{int(((q.overdue == 0) & (q.risk >= 0.5)).sum()) if len(q) else 0:,}")
    c[3].metric("Safety wording", f"{int(q.safety.sum()) if len(q) else 0:,}")
    st.caption(f"As of data extract {report['extract_time']}. Risk is a model estimate, not an official SLA status.")
    a, b = st.columns(2)
    recent = df[df.created_at >= df.attrs["extract"] - pd.Timedelta(days=90)]
    closed = recent[(recent.deadline < df.attrs["extract"])]
    late = closed.assign(late=(closed.closed_at.isna() | (closed.closed_at > closed.deadline)))
    wk = late.set_index("created_at").resample("W").late.mean().reset_index()
    a.plotly_chart(px.line(wk, x="created_at", y="late", title="Observed late share by week of filing",
                           color_discrete_sequence=[BLUE]).update_layout(yaxis_tickformat=".0%", xaxis_title=""))
    if len(q):
        g = q.groupby("area").risk.mean().reset_index()
        b.plotly_chart(px.bar(g, x="area", y="risk", title="Mean predicted risk, open complaints",
                              color_discrete_sequence=[BLUE]).update_layout(yaxis_tickformat=".0%"))

elif page == "Data Ingestion":
    st.write("Upload a masked complaint CSV. Columns are mapped by config/schema.json. "
             "The file stays in memory and is not written to disk.")
    up = st.file_uploader("Complaint CSV", type="csv")
    if up and st.button("Use this file"):
        st.session_state.upload = up.getvalue()
        st.session_state.pop("bundle", None)
        store.log(con, user, "data_loaded", {"rows": up.getvalue().count(b"\n")})
        st.rerun()
    if role == "manager" and st.button("Train models on current data"):
        try:
            with st.spinner("Training"):
                nb = train_bundle(df)
                nb["text"] = train_text(df, nb["val_start"], nb["test_start"])
            st.session_state.bundle = nb
            store.log(con, user, "model_trained", nb["sizes"])
            st.success(f"Trained for this session. Delay model: {nb['delay'].chosen}")
        except ValueError as e:
            st.error(str(e))
    elif role != "manager":
        st.caption("Only the manager role can train models.")
    st.dataframe(pd.DataFrame({"field": [c for c in df.columns], "type": [str(t) for t in df.dtypes]}), hide_index=True)

elif page == "Data Validation":
    c = st.columns(3)
    c[0].metric("Rows read", f"{report['rows_read']:,}")
    c[1].metric("Rows used", f"{report['rows_used']:,}")
    c[2].metric("Open (censored)", f"{report['open_complaints']:,}")
    st.subheader("Checks")
    st.table(pd.DataFrame({"check": [k for k in report if k != "missing_values"],
                           "result": [str(report[k]) for k in report if k != "missing_values"]}))
    st.subheader("Missing values by field")
    st.table(pd.DataFrame({"field": list(report["missing_values"]), "missing": list(report["missing_values"].values())}))

elif page == "Risk Detection":
    if len(q):
        st.plotly_chart(px.histogram(q[q.overdue == 0], x="risk", nbins=25, title="Risk among open, not-yet-late complaints",
                                     color_discrete_sequence=[BLUE]))
        cat = st.multiselect("Category", sorted(q.category.unique()))
        view = q[q.category.isin(cat)] if cat else q
        st.dataframe(view[["rank", "complaint_id", "category", "area", "age_h", "target_h", "risk", "band"]],
                     hide_index=True, column_config={"risk": st.column_config.ProgressColumn(min_value=0, max_value=1)})
    if bundle.get("text", {}).get("classifier") is not None:
        st.subheader("Suggest category and office for a new complaint")
        t = st.text_input("Complaint text")
        if t:
            cat_, conf, office = suggest(bundle["text"], t)
            if conf < 0.6:
                st.warning(f"Low confidence ({conf:.0%}). Route manually.")
            else:
                st.success(f"Category {cat_} ({conf:.0%}). Suggested office: {office}. Please confirm.")

elif page == "Recurrence Intelligence":
    if not bundle["recur"]:
        st.info("Not enough history for a recurrence model.")
    else:
        rec = F.recurrence_table(df, bundle["window_days"])
        fresh = rec[rec.t >= df.attrs["extract"] - pd.Timedelta(days=7)].copy()
        fresh["repeat_risk"] = bundle["recur"].predict(fresh)
        fresh["complaint_id"] = df.complaint_id.values[fresh.row]
        st.caption(f"Closed in the last 7 days, ranked for follow-up. Repeat means: {rec.attrs['grain']} "
                   f"within {bundle['window_days']} days.")
        st.dataframe(fresh.sort_values("repeat_risk", ascending=False).head(50)
                     [["complaint_id", "category", "area", "repeat_risk", "consumer_prior_60d", "unit_cat_30d"]],
                     hide_index=True)
        sig = df[df.created_at >= df.attrs["extract"] - pd.Timedelta(days=30)].groupby(["unit", "category"]).size()
        st.subheader("Repeat signatures: same unit and category, last 30 days")
        st.dataframe(sig.sort_values(ascending=False).head(15).rename("complaints").reset_index(), hide_index=True)

elif page == "Spike Detection":
    al = alerts_for(df, key)
    st.info("An alert means volume is statistically unusual. It is not a confirmed operational incident.")
    st.dataframe(al.sort_values("date", ascending=False), hide_index=True)
    if len(al):
        pick = st.selectbox("Series", (al.area + " | " + al.category).unique())
        a_, c_ = pick.split(" | ")
        s = S.daily_counts(df)[(a_, c_)].tail(180).rename("complaints").reset_index()
        fig = px.line(s, x="index", y="complaints", title=pick, color_discrete_sequence=[BLUE])
        hit = al[(al.area == a_) & (al.category == c_) & (al.date >= s["index"].min())]
        fig.add_scatter(x=hit.date, y=hit["count"], mode="markers", name="alert", marker=dict(size=11, color="#B42318"))
        st.plotly_chart(fig.update_layout(xaxis_title=""))

elif page in ("Explainable Risk", "Incident Investigation", "Officer Response Center"):
    if not len(q):
        st.info("No open complaints.")
        st.stop()
    if page == "Officer Response Center":
        st.subheader("Review a case")
    cid = st.selectbox("Complaint (ranked order)", q.complaint_id.head(200))
    row = q[q.complaint_id == cid].iloc[0]
    c = st.columns(4)
    c[0].metric("Queue rank", int(row["rank"]))
    c[1].metric("Predicted late risk" if not row.overdue else "Status", f"{row.risk:.0%}" if not row.overdue else "Past target")
    c[2].metric("Age / target", f"{row.age_h:.0f} h / {row.target_h:.0f} h")
    c[3].metric("Band", row.band)
    st.markdown("**Why it is here**")
    for r in row.reasons.split("; "):
        st.markdown(f"- {r}")
    if page == "Explainable Risk":
        i = df.index[df.complaint_id == cid][0]
        x = F.delay_features(df, [i], [df.attrs["extract"]])
        con_ = bundle["delay"].contributions(x).iloc[0].sort_values(key=abs, ascending=False).head(8)[::-1]
        st.plotly_chart(px.bar(x=con_.values, y=con_.index, orientation="h", title="Contribution to log-odds of lateness",
                               color=con_.values > 0, color_discrete_map={True: "#B42318", False: BLUE})
                        .update_layout(showlegend=False, xaxis_title="lowers  ←  →  raises", yaxis_title=""))
    if page == "Incident Investigation":
        hist = df[(df.unit == row.unit) & (df.created_at >= df.attrs["extract"] - pd.Timedelta(days=30))]
        st.subheader(f"Same unit ({row.unit}), last 30 days: {len(hist)} complaints")
        st.plotly_chart(px.histogram(hist, x="created_at", color="category", nbins=30).update_layout(xaxis_title=""))
        st.dataframe(hist[["complaint_id", "created_at", "closed_at", "category"]].sort_values("created_at", ascending=False), hide_index=True)
    if page == "Officer Response Center":
        st.markdown("**Suggested next step** (needs your approval): " + (
            "verify the safety report by phone now." if row.safety else
            "escalate to the section officer and update the consumer." if row.overdue else
            "confirm assignment and field visit time before the deadline."))
        with st.form("decide", clear_on_submit=True):
            decision = st.radio("Decision", ["Accept", "Override"], horizontal=True)
            note = st.text_input("Action taken or reason")
            if st.form_submit_button("Record decision"):
                try:
                    store.record_action(con, user, role, cid, row.risk, decision, note)
                    st.success("Recorded. The complaint itself is unchanged.")
                except (ValueError, PermissionError) as e:
                    st.error(str(e))
        acts = pd.read_sql("SELECT id, ts, user, complaint_id, risk, decision, note, outcome FROM actions ORDER BY id DESC", con)
        st.subheader("Recorded decisions and outcomes")
        st.dataframe(acts, hide_index=True)
        if len(acts):
            a, b = st.columns([1, 3])
            aid = a.selectbox("Decision id", acts.id)
            out = b.text_input("Outcome")
            if st.button("Save outcome") and out:
                try:
                    store.record_outcome(con, user, role, aid, out)
                    st.rerun()
                except PermissionError as e:
                    st.error(str(e))

elif page == "Action Queue":
    st.caption("Order: safety wording, then preventable cases by risk, then overdue. Officers decide every action.")
    if len(q):
        st.dataframe(q[["rank", "band", "complaint_id", "category", "area", "risk", "age_h", "reasons"]], hide_index=True,
                     height=560, column_config={"risk": st.column_config.ProgressColumn(min_value=0, max_value=1),
                                                "reasons": st.column_config.TextColumn(width="large"),
                                                "age_h": st.column_config.NumberColumn(format="%.0f")})
        st.download_button("Download queue (CSV)", q.to_csv(index=False), "queue.csv")

elif page == "Model Performance":
    path = Path("reports/results.json")
    if not path.exists():
        st.info("Run evaluate.py first.")
    else:
        r = json.loads(path.read_text())
        show = st.warning if r["synthetic"] else st.success
        show(r["stamp"])
        st.caption(f"Test period {r['test_start']} to {r['test_end']}. These are offline results for the saved evaluation run.")
        st.subheader("Delay risk at filing")
        st.dataframe(pd.DataFrame(r["delay"]["at_filing"]).T[["pr_auc", "roc_auc", "precision", "recall", "f1", "brier"]].astype(float).round(3))
        st.subheader("Queue replay, recall in top 10%")
        st.dataframe(pd.DataFrame(r["replay"]).T[["recall_at_10", "precision_at_10"]].astype(float).round(3))
        a, b = st.columns(2)
        a.image("reports/replay.png")
        b.image("reports/calibration.png")
        st.subheader("Check by area")
        st.dataframe(pd.DataFrame(r["by_area"]).round(3), hide_index=True)

elif page == "System Health":
    c = st.columns(3)
    c[0].metric("Audit chain", "Intact" if store.verify_chain(con) else "BROKEN")
    c[1].metric("Delay model", bundle["delay"].chosen)
    c[2].metric("Trained on data before", str(bundle["val_start"].date()))
    stats = pd.read_sql("SELECT decision, COUNT(*) n FROM actions GROUP BY decision", con)
    st.subheader("Officer decisions")
    st.dataframe(stats, hide_index=True)
    st.subheader("Input drift: category share, last 30 days against training period")
    old = df[df.created_at < bundle["val_start"]].category.value_counts(normalize=True)
    new = df[df.created_at >= df.attrs["extract"] - pd.Timedelta(days=30)].category.value_counts(normalize=True)
    st.dataframe(pd.DataFrame({"training": old, "last_30_days": new}).round(3))
    if role in ("auditor", "manager"):
        st.subheader("Audit log")
        st.dataframe(pd.read_sql("SELECT ts, user, event, detail FROM audit ORDER BY id DESC LIMIT 100", con), hide_index=True)
