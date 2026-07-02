"""
engine.py
=========
A single entry point that runs the whole pipeline and returns every artifact
the UI needs, with NO interface code. This keeps the Streamlit app purely
presentational and keeps this logic testable on its own.

`run_all(n)` returns a dict of DataFrames / lists / dicts for each stage,
plus small raw-source previews (to show the "differently-shaped sources")
and a chosen trace member.
"""

import json

import pandas as pd

from pipeline import synthetic, ingestion, enrichment, model, activation

DATA_DIR = "sample_data"


def run_all(n_members: int = 3000) -> dict:
    # Stage 0: scatter synthetic sources across files.
    gen = synthetic.generate(n=n_members)

    # Small raw previews of the three source files (for the ingestion view).
    core_preview = pd.read_csv(f"{DATA_DIR}/membership_core.csv").head(6)
    with open(f"{DATA_DIR}/engagement_events.json") as f:
        events_preview = json.load(f)[:6]
    third_preview = pd.read_csv(f"{DATA_DIR}/thirdparty_demographics.csv").head(6)

    # Stage 1-3: ingest -> enrich -> model.
    unified = ingestion.run(DATA_DIR)
    enriched = enrichment.run(unified, DATA_DIR)
    features = enrichment.feature_columns(enriched)
    scored, metrics = model.train_and_score(enriched, features)

    # Stage 5: activation payloads (in memory + persisted for downloads).
    crm = activation.crm_campaign(scored)
    audience = activation.ad_audience(scored)
    alerts = activation.ops_alerts(scored)
    act_summary = activation.write_all(scored)

    added_features = [c for c in enriched.columns if c not in unified.columns]
    trace_member = scored.sort_values("churn_risk", ascending=False).iloc[0]["member_id"]

    return {
        "generation": gen,
        "core_preview": core_preview,
        "events_preview": events_preview,
        "third_preview": third_preview,
        "unified": unified,
        "enriched": enriched,
        "features": features,
        "added_features": added_features,
        "scored": scored,
        "metrics": metrics,
        "crm": crm,
        "audience": audience,
        "alerts": alerts,
        "activation_summary": act_summary,
        "trace_member": trace_member,
    }


if __name__ == "__main__":
    out = run_all(500)
    print("keys:", list(out.keys()))
    print("AUC:", out["metrics"]["roc_auc"])
    print("scored rows:", len(out["scored"]))
    print("top importance:", out["metrics"]["feature_importance"][:3])
