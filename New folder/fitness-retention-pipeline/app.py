"""
app.py  —  Fitness & Wellness Retention Intelligence
====================================================
A presentation layer over the pipeline engine. It calls engine.run_all() and
visualizes each of the five stages: ingestion, enrichment, model, results,
activation — plus a single-member journey.

Run:
    pip install -r requirements.txt
    streamlit run app.py
"""

import json

import altair as alt
import pandas as pd
import streamlit as st

import engine

# --------------------------------------------------------------------------
# Page config + theming
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="Retention Intelligence",
    page_icon="🏋️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ACCENT = "#2dd4bf"
HIGH = "#f97066"
MED = "#fdb022"
LOW = "#32d583"
BAND_COLORS = {"High": HIGH, "Medium": MED, "Low": LOW}

st.markdown(
    f"""
    <style>
      .block-container {{ padding-top: 2.2rem; padding-bottom: 2rem; max-width: 1300px; }}
      /* Hero */
      .hero {{
        background: linear-gradient(120deg, #0e1a30 0%, #10233a 55%, #123a3a 100%);
        border: 1px solid #1e2d47; border-radius: 18px;
        padding: 26px 30px; margin-bottom: 18px;
      }}
      .hero h1 {{ margin: 0; font-size: 2.0rem; font-weight: 750;
        letter-spacing: -0.5px; color: #f1f5f9; }}
      .hero p {{ margin: 6px 0 0; color: #93a4bf; font-size: 1.02rem; }}
      .hero .tag {{ display:inline-block; margin-top:12px; padding:3px 12px;
        border:1px solid {ACCENT}55; border-radius:999px; color:{ACCENT};
        font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; }}
      /* Stage strip */
      .flow {{ display:flex; gap:8px; margin: 6px 0 20px; flex-wrap:wrap; }}
      .flow .pill {{ flex:1; min-width:120px; text-align:center;
        background:#111c30; border:1px solid #1e2d47; border-radius:12px;
        padding:10px 8px; color:#c7d2e2; font-weight:600; font-size:.9rem; }}
      .flow .pill span {{ display:block; color:#64748b; font-size:.68rem;
        font-weight:600; letter-spacing:.12em; text-transform:uppercase; }}
      .flow .arrow {{ align-self:center; color:{ACCENT}; font-size:1.1rem; }}
      /* Metric cards */
      .cards {{ display:flex; gap:14px; margin: 4px 0 8px; flex-wrap:wrap; }}
      .card {{ flex:1; min-width:170px; background:#111c30;
        border:1px solid #1e2d47; border-left:4px solid {ACCENT};
        border-radius:12px; padding:16px 18px; }}
      .card .k {{ color:#8595ad; font-size:.74rem; letter-spacing:.1em;
        text-transform:uppercase; margin-bottom:6px; }}
      .card .v {{ color:#f1f5f9; font-size:1.7rem; font-weight:750; line-height:1; }}
      .card .s {{ color:#64748b; font-size:.78rem; margin-top:5px; }}
      /* Journey stepper */
      .step {{ background:#111c30; border:1px solid #1e2d47; border-radius:12px;
        padding:14px 18px; margin-bottom:10px; position:relative; }}
      .step .lab {{ color:{ACCENT}; font-size:.72rem; letter-spacing:.14em;
        text-transform:uppercase; font-weight:700; margin-bottom:4px; }}
      .step .body {{ color:#dbe4f0; font-size:.98rem; }}
      .badge {{ display:inline-block; padding:2px 12px; border-radius:999px;
        font-weight:700; font-size:.82rem; }}
      .reason {{ display:inline-block; background:#14243d; border:1px solid #24406b;
        color:#bcd0ee; border-radius:999px; padding:3px 11px; margin:3px 4px 0 0;
        font-size:.82rem; }}
      section[data-testid="stSidebar"] {{ background:#0c1526; }}
      h2, h3 {{ color:#eef2f8 !important; }}
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------
# Data (cached so the pipeline runs once per member-count)
# --------------------------------------------------------------------------
@st.cache_data(show_spinner="Running the retention pipeline…")
def load(n):
    return engine.run_all(n)


def card(k, v, s=""):
    return f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{s}</div></div>'


def band_badge(band):
    c = BAND_COLORS.get(band, "#94a3b8")
    return f'<span class="badge" style="background:{c}22;color:{c};border:1px solid {c}66">{band}</span>'


# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### ⚙️ Pipeline controls")
    n = st.select_slider(
        "Member population",
        options=[1000, 2000, 3000, 5000],
        value=3000,
    )
    st.caption("Synthetic members generated and scattered across source systems.")
    st.divider()
    st.markdown("**Risk bands**")
    st.markdown(
        f"<span class='badge' style='background:{HIGH}22;color:{HIGH};"
        f"border:1px solid {HIGH}66'>High</span> &nbsp; intervene now<br>"
        f"<span class='badge' style='background:{MED}22;color:{MED};"
        f"border:1px solid {MED}66'>Medium</span> &nbsp; watch / nurture<br>"
        f"<span class='badge' style='background:{LOW}22;color:{LOW};"
        f"border:1px solid {LOW}66'>Low</span> &nbsp; healthy",
        unsafe_allow_html=True,
    )
    st.divider()
    st.caption("All data is synthetic. Capability demonstration only.")

d = load(n)
scored = d["scored"]
metrics = d["metrics"]
bands = scored["risk_band"].value_counts()
churn_rate = d["generation"]["churn_rate"]

# --------------------------------------------------------------------------
# Hero + flow + headline metrics
# --------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
      <h1>Fitness &amp; Wellness — Retention Intelligence</h1>
      <p>From data scattered across source systems to a targeted retention action — end to end.</p>
      <span class="tag">Ingest → Enrich → Model → Results → Activate</span>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="flow">
      <div class="pill"><span>Stage 1</span>Ingestion</div>
      <div class="arrow">→</div>
      <div class="pill"><span>Stage 2</span>Enrichment</div>
      <div class="arrow">→</div>
      <div class="pill"><span>Stage 3</span>Model</div>
      <div class="arrow">→</div>
      <div class="pill"><span>Stage 4</span>Results</div>
      <div class="arrow">→</div>
      <div class="pill"><span>Stage 5</span>Activation</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="cards">'
    + card("Members", f"{len(scored):,}", "unified from 2 sources")
    + card("Model ROC-AUC", metrics["roc_auc"], f"{metrics['n_features']} features")
    + card("High-risk flagged", f"{bands.get('High', 0):,}",
           f"{bands.get('High', 0)/len(scored):.0%} of base")
    + card("Base churn rate", f"{churn_rate:.0%}", "historical label")
    + "</div>",
    unsafe_allow_html=True,
)

tabs = st.tabs(
    ["🔌 Ingestion", "✨ Enrichment", "🧠 Model", "🎯 Results",
     "🚀 Activation", "🧭 Member Journey"]
)

# --------------------------------------------------------------------------
# Tab 1 — Ingestion
# --------------------------------------------------------------------------
with tabs[0]:
    st.subheader("Reconciling differently-shaped sources")
    st.write(
        "The hard part of ingestion isn't connecting — it's **reconciliation**. "
        "Two sources arrive in different shapes, with different keys and grains, "
        "and are unified into one member table."
    )
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Source A · Membership core** &nbsp; `CSV · one row per member`")
        st.dataframe(d["core_preview"], hide_index=True, width='stretch')
    with c2:
        st.markdown("**Source B · Engagement events** &nbsp; `JSON · many rows per member`")
        st.code(json.dumps(d["events_preview"], indent=2), language="json")
    st.caption(
        "Note the key mismatch (`memberId` vs `member_id`) and the grain difference — "
        "events must be aggregated into per-member 30-day features before joining."
    )
    st.markdown("**→ Unified member table**")
    st.dataframe(d["unified"].head(12), hide_index=True, width='stretch')

# --------------------------------------------------------------------------
# Tab 2 — Enrichment
# --------------------------------------------------------------------------
with tabs[1]:
    st.subheader("Enriching with third-party data the model uses")
    st.write(
        "Enrichment isn't decorative here — the joined third-party features are "
        "consumed by the model, so they visibly change predictions."
    )
    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown("**Third-party demographics** &nbsp; `joined on member_id`")
        st.dataframe(d["third_preview"], hide_index=True, width='stretch')
    with c2:
        st.markdown("**Features added to the model**")
        for f in d["added_features"]:
            st.markdown(f"<span class='reason'>{f}</span>", unsafe_allow_html=True)
        st.caption(
            "The categorical `income_band` is one-hot encoded; distance and "
            "wearable engagement enter the model directly."
        )
    st.markdown("**→ Enriched table (sample)**")
    show_cols = ["member_id"] + d["added_features"] + ["churned"]
    st.dataframe(d["enriched"][show_cols].head(12), hide_index=True,
                 width='stretch')

# --------------------------------------------------------------------------
# Tab 3 — Model
# --------------------------------------------------------------------------
with tabs[2]:
    st.subheader("Churn / engagement-risk model")
    m1, m2, m3 = st.columns(3)
    m1.metric("Hold-out ROC-AUC", metrics["roc_auc"])
    m2.metric("Features", metrics["n_features"])
    m3.metric("High-risk members", f"{bands.get('High', 0):,}")

    cc1, cc2 = st.columns([3, 2])
    with cc1:
        st.markdown("**What drives churn** · mean |SHAP| across members")
        imp = pd.DataFrame(metrics["feature_importance"], columns=["feature", "importance"]).head(10)
        chart = (
            alt.Chart(imp)
            .mark_bar(color=ACCENT, cornerRadiusEnd=4)
            .encode(
                x=alt.X("importance:Q", title="mean |SHAP|"),
                y=alt.Y("feature:N", sort="-x", title=None),
                tooltip=["feature", alt.Tooltip("importance:Q", format=".3f")],
            )
            .properties(height=320)
        )
        st.altair_chart(chart, width='stretch')
    with cc2:
        st.markdown("**Risk band distribution**")
        band_df = (
            scored["risk_band"].value_counts()
            .reindex(["High", "Medium", "Low"]).fillna(0)
            .reset_index()
        )
        band_df.columns = ["band", "count"]
        donut = (
            alt.Chart(band_df)
            .mark_arc(innerRadius=62)
            .encode(
                theta="count:Q",
                color=alt.Color("band:N",
                    scale=alt.Scale(domain=["High", "Medium", "Low"],
                                    range=[HIGH, MED, LOW]),
                    legend=alt.Legend(title=None, orient="bottom")),
                tooltip=["band", "count"],
            )
            .properties(height=300)
        )
        st.altair_chart(donut, width='stretch')
    st.caption(
        "A hold-out AUC near 0.75–0.80 is realistic for this signal set; a value "
        "close to 0.99 would usually indicate leakage, not skill."
    )

# --------------------------------------------------------------------------
# Tab 4 — Results
# --------------------------------------------------------------------------
with tabs[3]:
    st.subheader("At-risk members, ranked — with reasons")
    band_filter = st.multiselect(
        "Show risk bands", ["High", "Medium", "Low"], default=["High"]
    )
    view = scored[scored["risk_band"].isin(band_filter)] \
        .sort_values("churn_risk", ascending=False)
    st.caption(f"{len(view):,} members match.")
    for _, r in view.head(12).iterrows():
        reasons = "".join(f"<span class='reason'>{x}</span>" for x in r["top_reasons"]) \
            or "<span class='reason'>no dominant risk factor</span>"
        st.markdown(
            f"""
            <div class="step">
              <div style="display:flex;justify-content:space-between;align-items:center">
                <div class="body"><b>{r['member_id']}</b> &nbsp; {band_badge(r['risk_band'])}</div>
                <div style="color:{BAND_COLORS.get(r['risk_band'],'#94a3b8')};
                     font-size:1.3rem;font-weight:750">{r['churn_risk']:.2f}</div>
              </div>
              <div style="margin-top:8px">{reasons}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# --------------------------------------------------------------------------
# Tab 5 — Activation
# --------------------------------------------------------------------------
with tabs[4]:
    st.subheader("One scored list → three destination shapes")
    st.write(
        "The same at-risk population is reshaped into the payload each "
        "activation system expects."
    )
    a1, a2, a3 = st.columns(3)
    with a1:
        st.markdown("**📇 CRM campaign**")
        st.caption("High-risk members with a mapped retention offer.")
        st.dataframe(d["crm"].head(8), hide_index=True, width='stretch')
        st.download_button(
            "Download crm_campaign.csv",
            d["crm"].to_csv(index=False),
            "crm_campaign.csv", "text/csv", width='stretch',
        )
    with a2:
        st.markdown("**📡 Ad audience**")
        st.caption("Privacy-preserving hashed match keys (no raw ids leave).")
        st.metric("Audience size", f"{len(d['audience']):,}")
        st.code("\n".join(d["audience"][:4]) + "\n…", language="text")
        st.download_button(
            "Download ad_audience.json",
            json.dumps(d["audience"]),
            "ad_audience_hashed.json", "application/json",
            width='stretch',
        )
    with a3:
        st.markdown("**🔔 Ops alerts**")
        st.caption("Prioritized alerts with reasons + suggested action.")
        st.json(d["alerts"][0], expanded=False)
        st.download_button(
            "Download ops_alerts.json",
            json.dumps(d["alerts"], indent=2),
            "ops_alerts.json", "application/json",
            width='stretch',
        )

# --------------------------------------------------------------------------
# Tab 6 — Member Journey
# --------------------------------------------------------------------------
with tabs[5]:
    st.subheader("Follow one member through the whole pipeline")
    high_ids = scored.sort_values("churn_risk", ascending=False)["member_id"].tolist()
    pick = st.selectbox("Member", high_ids[:50], index=0)

    u = d["unified"][d["unified"]["member_id"] == pick].iloc[0]
    e = d["enriched"][d["enriched"]["member_id"] == pick].iloc[0]
    s = scored[scored["member_id"] == pick].iloc[0]
    reasons = "".join(f"<span class='reason'>{x}</span>" for x in s["top_reasons"]) \
        or "<span class='reason'>healthy — no flags</span>"

    if s["risk_band"] == "High":
        activated = "CRM retention offer &nbsp;+&nbsp; hashed into ad audience &nbsp;+&nbsp; ops alert"
    elif s["risk_band"] == "Medium":
        activated = "hashed into ad audience"
    else:
        activated = "no intervention (healthy member)"

    steps = [
        ("① Ingested",
         f"visits (30d) <b>{u['visits_last_30d']}</b> &nbsp;·&nbsp; "
         f"days since last visit <b>{u['days_since_last_visit']}</b> &nbsp;·&nbsp; "
         f"tenure <b>{u['tenure_months']}m</b> &nbsp;·&nbsp; "
         f"annual <b>{'yes' if u['contract_annual'] else 'no'}</b>"),
        ("② Enriched",
         f"distance <b>{e['distance_km']} km</b> &nbsp;·&nbsp; "
         f"wearable active <b>{'yes' if e['wearable_active'] else 'no'}</b>"),
        ("③ Scored",
         f"churn risk <b style='color:{BAND_COLORS.get(s['risk_band'])}'>"
         f"{s['churn_risk']:.2f}</b> &nbsp; {band_badge(s['risk_band'])}"),
        ("④ Reasons", reasons),
        ("⑤ Activated", activated),
    ]
    for lab, body in steps:
        st.markdown(
            f'<div class="step"><div class="lab">{lab}</div>'
            f'<div class="body">{body}</div></div>',
            unsafe_allow_html=True,
        )
