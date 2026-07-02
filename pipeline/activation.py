"""
activation.py
=============
Stage 5: turn the scored at-risk members into the payloads that different
activation systems expect.

The point: the same scored list has to be RESHAPED per destination -- a CRM
wants a campaign row with an offer, an ad platform wants a (hashed) audience,
an ops tool wants a prioritized alert with a suggested action. Showing one
output transformed into three destination shapes is what proves integration
realism rather than "we can export a CSV".

Each builder returns an in-memory object; `write_all` persists them so the
demo can show the actual files.
"""

import hashlib
import json
import os

import pandas as pd


def _offer_for(row):
    """Simple rules mapping the dominant reason to a retention offer."""
    reasons = row["top_reasons"]
    if any("payment" in r for r in reasons):
        return "Billing outreach + 1 month hold"
    if any("gap" in r or "visit" in r for r in reasons):
        return "Win-back: free PT session + class pass"
    if any("annual" in r for r in reasons):
        return "Upgrade-to-annual discount"
    return "General re-engagement offer"


def crm_campaign(scored: pd.DataFrame) -> pd.DataFrame:
    """CRM destination: a campaign-ready table of high-risk members + offer."""
    high = scored[scored["risk_band"] == "High"].copy()
    high["offer"] = high.apply(_offer_for, axis=1)
    high["channel"] = "email"
    return high[["member_id", "churn_risk", "offer", "channel"]] \
        .sort_values("churn_risk", ascending=False)


def ad_audience(scored: pd.DataFrame, salt: str = "campaign-salt-v1") -> list:
    """Ad-platform destination: a privacy-preserving audience of HASHED ids
    (you push match keys, not raw member ids -- same hashing idea as a clean
    room). Returns a list of hashes for high+medium risk members."""
    targets = scored[scored["risk_band"].isin(["High", "Medium"])]["member_id"]
    return [hashlib.sha256(f"{salt}:{m}".encode()).hexdigest() for m in targets]


def ops_alerts(scored: pd.DataFrame, top_n: int = 25) -> list:
    """Ops destination: prioritized alerts for the retention team, with the
    reasons and a suggested action -- the human-in-the-loop output."""
    top = scored.sort_values("churn_risk", ascending=False).head(top_n)
    alerts = []
    for _, r in top.iterrows():
        alerts.append({
            "member_id": r["member_id"],
            "churn_risk": round(float(r["churn_risk"]), 3),
            "risk_band": r["risk_band"],
            "reasons": r["top_reasons"],
            "suggested_action": _offer_for(r),
        })
    return alerts


def write_all(scored: pd.DataFrame, out_dir: str = "activation_output") -> dict:
    os.makedirs(out_dir, exist_ok=True)

    crm = crm_campaign(scored)
    crm.to_csv(f"{out_dir}/crm_campaign.csv", index=False)

    audience = ad_audience(scored)
    with open(f"{out_dir}/ad_audience_hashed.json", "w") as f:
        json.dump(audience, f)

    alerts = ops_alerts(scored)
    with open(f"{out_dir}/ops_alerts.json", "w") as f:
        json.dump(alerts, f, indent=2)

    return {
        "crm_rows": len(crm),
        "ad_audience_size": len(audience),
        "ops_alerts": len(alerts),
        "out_dir": out_dir,
    }
