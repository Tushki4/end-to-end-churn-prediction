"""
ingestion.py
============
Stage 1: capture data from differently-shaped sources and reconcile them into
one unified member table.

The point of this stage is to show that the hard part of ingestion isn't
"connecting" -- it's reconciliation: different shapes (a flat CSV vs. an event
stream), different key names (member_id vs. memberId), different grains (one
row per member vs. many rows per member). Each source is handled by a small
adapter that returns a normalized, member-keyed frame; `unify` joins them.

In a real deployment these adapters would wrap Snowflake / a data warehouse /
an event bus / a CRM export. Here they read local files, but the SHAPE of the
problem -- and the adapter pattern that solves it -- is the same.
"""

import json
from datetime import date

import pandas as pd

REFERENCE_DATE = date(2025, 6, 30)


def load_membership_core(path: str) -> pd.DataFrame:
    """Adapter: system-of-record CSV. Already member-grained; minimal work."""
    df = pd.read_csv(path)
    return df.set_index("member_id")


def load_engagement_events(path: str) -> pd.DataFrame:
    """Adapter: event stream (JSON). Reconciles the camelCase `memberId` key
    and AGGREGATES many event rows into per-member 30-day features."""
    with open(path) as f:
        events = pd.DataFrame(json.load(f))

    # Reconcile the key-name mismatch.
    events = events.rename(columns={"memberId": "member_id"})
    events["eventDate"] = pd.to_datetime(events["eventDate"]).dt.date
    events["days_ago"] = events["eventDate"].apply(lambda d: (REFERENCE_DATE - d).days)

    def per_member(g):
        visits = g[g["eventType"] == "visit"]
        return pd.Series({
            "visits_last_30d": (visits["days_ago"] < 30).sum(),
            "visits_prev_30d": ((visits["days_ago"] >= 30) & (visits["days_ago"] < 60)).sum(),
            "days_since_last_visit": int(visits["days_ago"].min()) if len(visits) else 60,
            "app_logins_last_30d": ((g["eventType"] == "app_login") & (g["days_ago"] < 30)).sum(),
            "classes_booked_last_30d": ((g["eventType"] == "class_booking") & (g["days_ago"] < 30)).sum(),
        })

    agg = events.groupby("member_id").apply(per_member, include_groups=False)
    return agg


def unify(core: pd.DataFrame, engagement: pd.DataFrame) -> pd.DataFrame:
    """Join the normalized sources into one member table. Left-join on core so
    every known member appears; members with no events get 0 / max-gap defaults."""
    unified = core.join(engagement, how="left")
    fill = {
        "visits_last_30d": 0, "visits_prev_30d": 0, "days_since_last_visit": 60,
        "app_logins_last_30d": 0, "classes_booked_last_30d": 0,
    }
    unified = unified.fillna(fill)
    int_cols = list(fill.keys())
    unified[int_cols] = unified[int_cols].astype(int)
    return unified.reset_index()


def run(data_dir: str) -> pd.DataFrame:
    """Full ingestion stage: load every source, reconcile, return unified table."""
    core = load_membership_core(f"{data_dir}/membership_core.csv")
    eng = load_engagement_events(f"{data_dir}/engagement_events.json")
    unified = unify(core, eng)
    return unified
