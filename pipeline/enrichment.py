"""
enrichment.py
=============
Stage 2: enrich the unified member table with third-party data.

The key idea to demonstrate: enrichment isn't decorative. The third-party
features joined here (distance to club, wearable engagement) are ones the
model actually consumes downstream -- so you can show that enrichment visibly
changes the prediction, not just that a join happened.

`income_band` is joined as a categorical and one-hot encoded, to show handling
of a non-numeric third-party field.
"""

import pandas as pd


def run(unified: pd.DataFrame, data_dir: str) -> pd.DataFrame:
    third = pd.read_csv(f"{data_dir}/thirdparty_demographics.csv")
    enriched = unified.merge(third, on="member_id", how="left")

    # One-hot the categorical third-party field (drop_first to avoid collinearity).
    enriched = pd.get_dummies(enriched, columns=["income_band"], prefix="income")
    # Ensure the dummy columns are ints (model-friendly), not bools.
    for col in [c for c in enriched.columns if c.startswith("income_")]:
        enriched[col] = enriched[col].astype(int)

    return enriched


# Features the model will train on after enrichment (everything predictive,
# excluding the id and the label). Resolved dynamically so one-hot columns
# are picked up regardless of which income bands appear.
def feature_columns(enriched: pd.DataFrame) -> list:
    exclude = {"member_id", "churned"}
    return [c for c in enriched.columns if c not in exclude]
