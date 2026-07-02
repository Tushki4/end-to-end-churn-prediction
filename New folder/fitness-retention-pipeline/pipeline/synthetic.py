"""
synthetic.py
============
Generates the "ground truth" member population, then SCATTERS it across three
differently-shaped source files -- the way real member data lives in separate
operational systems. The ingestion stage's job is to put it back together.

Emits into ./sample_data:
  membership_core.csv      one row per member; snake_case; the system-of-record
  engagement_events.json   MANY rows per member; camelCase ids; needs aggregation
  thirdparty_demographics.csv   third-party enrichment, held separately

All data is synthetic. Churn is driven by realistic factors so the model has
genuine signal to find.
"""

import json
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd

REFERENCE_DATE = date(2025, 6, 30)   # "today" for the demo
OUT_DIR = "sample_data"


def generate(n: int = 3000, seed: int = 42):
    rng = np.random.default_rng(seed)

    member_ids = [f"M{100000 + i}" for i in range(n)]

    # ---- Core attributes ----
    tenure_months = rng.integers(1, 48, n)
    monthly_fee = rng.choice([29, 39, 49, 69], n, p=[0.35, 0.3, 0.25, 0.1])
    contract_annual = rng.binomial(1, 0.45, n)
    age = rng.integers(18, 65, n)
    payment_failures_90d = rng.binomial(3, 0.08, n)

    # ---- Engagement intensity (drives how many events we emit per member) ----
    base_visits = rng.poisson(8, n).clip(0, 30)
    drift = rng.normal(0, 3, n)
    visits_last_30d = (base_visits + drift).round().clip(0, 30).astype(int)
    visits_prev_30d = base_visits
    app_logins_last_30d = rng.poisson(6, n).clip(0, 40)
    classes_booked_last_30d = rng.poisson(2, n).clip(0, 20)

    # ---- Third-party signals ----
    distance_km = rng.gamma(2.0, 2.0, n).round(1).clip(0.2, 30)
    wearable_active = rng.binomial(1, 0.4, n)
    income_band = rng.choice(["low", "mid", "high"], n, p=[0.3, 0.5, 0.2])

    # ---- Latent churn (uses core + engagement + third-party) ----
    visit_decline = visits_prev_30d - visits_last_30d
    z = (
        0.9
        - 0.16 * visits_last_30d
        + 0.10 * visit_decline
        - 0.05 * tenure_months
        - 0.8 * contract_annual
        - 0.12 * classes_booked_last_30d
        - 0.05 * app_logins_last_30d
        + 0.9 * payment_failures_90d  # failed payments -> strong churn signal
        + 0.06 * distance_km          # farther away -> more churn
        - 0.5 * wearable_active       # wearable-engaged -> less churn
        + rng.normal(0, 0.30, n)
    )
    churn_prob = 1 / (1 + np.exp(-z))
    churned = rng.binomial(1, churn_prob)

    os.makedirs(OUT_DIR, exist_ok=True)

    # ---- Source 1: membership_core.csv (system of record) ----
    core = pd.DataFrame({
        "member_id": member_ids,
        "tenure_months": tenure_months,
        "monthly_fee": monthly_fee,
        "contract_annual": contract_annual,
        "age": age,
        "payment_failures_90d": payment_failures_90d,
        "churned": churned.astype(int),   # historical label (ground truth)
    })
    core.to_csv(os.path.join(OUT_DIR, "membership_core.csv"), index=False)

    # ---- Source 2: engagement_events.json (event stream, camelCase id) ----
    # We emit individual visit / app_login / class_booking events with dates,
    # so ingestion must AGGREGATE them into per-member 30-day features.
    events = []
    for i, mid in enumerate(member_ids):
        _emit_events(events, mid, "visit", visits_last_30d[i], 0, 30, rng)
        _emit_events(events, mid, "visit", visits_prev_30d[i], 30, 60, rng)
        _emit_events(events, mid, "app_login", app_logins_last_30d[i], 0, 30, rng)
        _emit_events(events, mid, "class_booking", classes_booked_last_30d[i], 0, 30, rng)
    with open(os.path.join(OUT_DIR, "engagement_events.json"), "w") as f:
        json.dump(events, f)

    # ---- Source 3: thirdparty_demographics.csv (enrichment) ----
    third = pd.DataFrame({
        "member_id": member_ids,
        "distance_km": distance_km,
        "wearable_active": wearable_active,
        "income_band": income_band,
    })
    third.to_csv(os.path.join(OUT_DIR, "thirdparty_demographics.csv"), index=False)

    return {
        "members": n,
        "events": len(events),
        "churn_rate": round(float(core["churned"].mean()), 3),
        "out_dir": OUT_DIR,
    }


def _emit_events(events, member_id, event_type, count, day_lo, day_hi, rng):
    """Append `count` events of a type, dated uniformly in [day_lo, day_hi) ago.
    Note the camelCase keys and `memberId` -- a deliberate schema mismatch the
    ingestion layer has to reconcile."""
    for _ in range(int(count)):
        days_ago = int(rng.integers(day_lo, day_hi))
        d = REFERENCE_DATE - timedelta(days=days_ago)
        events.append({
            "memberId": member_id,
            "eventDate": d.isoformat(),
            "eventType": event_type,
        })


if __name__ == "__main__":
    print(generate())
