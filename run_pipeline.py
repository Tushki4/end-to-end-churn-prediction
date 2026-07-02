"""
run_pipeline.py
===============
Runs the whole five-stage retention pipeline end to end and narrates each
stage. Crucially, it then TRACES ONE MEMBER through all five stages -- raw
rows scattered across sources, reconciled, enriched, scored, and finally
appearing in an activation payload. That single thread is what makes the
capability legible: a buyer can follow one person from raw data to retention
action.

This is the UI-agnostic engine. A Streamlit (or PyWebview) layer will sit on
top of these same stage functions.

Run:  python run_pipeline.py
"""

from pipeline import synthetic, ingestion, enrichment, model, activation

DATA_DIR = "sample_data"


def hr(title):
    print("\n" + "=" * 64)
    print(title)
    print("=" * 64)


def main():
    # ---- Stage 0: generate scattered source data --------------------------
    hr("STAGE 0  Generate synthetic sources (scattered across systems)")
    info = synthetic.generate()
    print(f"Members: {info['members']:,}  |  Events: {info['events']:,}  |  "
          f"Churn rate: {info['churn_rate']:.1%}")
    print("Wrote: membership_core.csv, engagement_events.json, "
          "thirdparty_demographics.csv")

    # ---- Stage 1: ingestion ----------------------------------------------
    hr("STAGE 1  Ingestion -- reconcile differently-shaped sources")
    unified = ingestion.run(DATA_DIR)
    print(f"Unified {len(unified):,} members from 2 sources "
          f"(flat CSV + aggregated event stream).")
    print(f"Columns: {list(unified.columns)}")

    # ---- Stage 2: enrichment ---------------------------------------------
    hr("STAGE 2  Enrichment -- join third-party data the model uses")
    enriched = enrichment.run(unified, DATA_DIR)
    feats = enrichment.feature_columns(enriched)
    added = [c for c in enriched.columns if c not in unified.columns]
    print(f"Added third-party features: {added}")
    print(f"Model will train on {len(feats)} features.")

    # ---- Stage 3: model ---------------------------------------------------
    hr("STAGE 3  Model -- train churn model and score every member")
    scored, metrics = model.train_and_score(enriched, feats)
    print(f"Trained XGBoost. Hold-out ROC-AUC: {metrics['roc_auc']}")
    bands = scored["risk_band"].value_counts()
    print(f"Risk bands: High={bands.get('High',0)}, "
          f"Medium={bands.get('Medium',0)}, Low={bands.get('Low',0)}")

    # ---- Stage 4: results -------------------------------------------------
    hr("STAGE 4  Results -- top at-risk members with reasons")
    top = scored.sort_values("churn_risk", ascending=False).head(5)
    for _, r in top.iterrows():
        print(f"  {r['member_id']}  risk={r['churn_risk']:.3f}  "
              f"[{r['risk_band']}]  -> {'; '.join(r['top_reasons'])}")

    # ---- Stage 5: activation ---------------------------------------------
    hr("STAGE 5  Activation -- reshape for different destinations")
    act = activation.write_all(scored)
    print(f"CRM campaign rows:     {act['crm_rows']}")
    print(f"Ad audience (hashed):  {act['ad_audience_size']}")
    print(f"Ops alerts:            {act['ops_alerts']}")
    print(f"Wrote payloads to ./{act['out_dir']}/")

    # ---- The thread: follow ONE member through every stage ----------------
    # Pick a genuinely at-risk member so the trace shows the full activation
    # path (raw rows -> reconciled -> enriched -> scored -> intervention).
    trace_member = scored.sort_values("churn_risk", ascending=False).iloc[0]["member_id"]
    hr(f"TRACE  Following one member ({trace_member}) through the pipeline")
    _trace(unified, enriched, scored, trace_member)


def _trace(unified, enriched, scored, m):
    u = unified[unified["member_id"] == m]
    if u.empty:
        print(f"(member {m} not found)")
        return
    u = u.iloc[0]
    e = enriched[enriched["member_id"] == m].iloc[0]
    s = scored[scored["member_id"] == m].iloc[0]

    print(f"INGESTED  visits_last_30d={u['visits_last_30d']}, "
          f"days_since_last_visit={u['days_since_last_visit']}, "
          f"tenure={u['tenure_months']}m, annual={u['contract_annual']}")
    print(f"ENRICHED  distance_km={e['distance_km']}, "
          f"wearable_active={e['wearable_active']}")
    print(f"SCORED    churn_risk={s['churn_risk']:.3f}  band={s['risk_band']}")
    print(f"REASONS   {'; '.join(s['top_reasons']) or '(low risk - no flags)'}")
    if s["risk_band"] == "High":
        print(f"ACTIVATED -> CRM offer + hashed into ad audience + ops alert")
    elif s["risk_band"] == "Medium":
        print(f"ACTIVATED -> hashed into ad audience")
    else:
        print(f"ACTIVATED -> no intervention (healthy member)")


if __name__ == "__main__":
    main()
