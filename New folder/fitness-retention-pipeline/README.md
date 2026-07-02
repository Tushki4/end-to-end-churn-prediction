# Fitness & Wellness Retention Pipeline — Engine Spine

An end-to-end **member retention** pipeline for a fitness / wellness business,
built as a capability demo. It walks a member from raw data scattered across
source systems all the way to a retention action:

```
ingestion → enrichment → model → results → activation
```

This repository is the **UI-agnostic engine**. Every stage is an importable
module with no interface code, so a Streamlit (or PyWebview) front end can sit
on top of these same functions without touching the logic underneath.

If you run one thing, run `python run_pipeline.py` — it executes all five
stages and then **traces a single member through every stage**, which is the
clearest way to see what the pipeline does.

---

## The five stages

**1. Ingestion** (`pipeline/ingestion.py`)
Captures data from differently-shaped sources and reconciles them into one
member table. The demo uses two sources with deliberately different shapes: a
flat system-of-record CSV, and an event stream (JSON) with a different key
name (`memberId`) and a different grain (many rows per member) that must be
aggregated into per-member features. Each source is handled by a small
adapter — the pattern that would wrap a warehouse, an event bus, or a CRM
export in production. The real work here is *reconciliation*, not connection.

**2. Enrichment** (`pipeline/enrichment.py`)
Joins third-party data (distance to club, wearable engagement, income band)
that the model then actually consumes — so enrichment visibly changes the
prediction rather than being a checkbox.

**3. Model** (`pipeline/model.py`)
Trains an XGBoost churn / engagement-risk model with imbalance-aware training,
scores every member, and attaches per-member **SHAP** reasons translated into
plain language. Low-risk members get no reasons (surfacing weak factors for a
healthy member would be noise).

**4. Results**
The scored, ranked member list with risk bands and reasons — surfaced in the
orchestrator output and consumed directly by activation.

**5. Activation** (`pipeline/activation.py`)
Reshapes the *same* scored list into the payloads different destinations
expect: a CRM campaign table with a mapped retention offer, a
privacy-preserving **hashed** ad-platform audience, and a prioritized ops-team
alert feed with reasons and a suggested action. Showing one output
transformed into three destination shapes is what demonstrates integration
realism.

---

## The single-member trace

At the end of a run, the pipeline follows one at-risk member through all five
stages:

```
INGESTED  visits_last_30d=0, days_since_last_visit=46, tenure=14m, annual=0
ENRICHED  distance_km=0.7, wearable_active=0
SCORED    churn_risk=0.971  band=High
REASONS   low recent visit frequency; recent failed payments; short tenure
ACTIVATED -> CRM offer + hashed into ad audience + ops alert
```

That thread — raw rows → reconciled → enriched → scored → intervention — is
the story the eventual UI will animate stage by stage.

---

## Run it

Requires Python 3.9+.

```bash
pip install -r requirements.txt
python run_pipeline.py
```

The run generates synthetic source files under `sample_data/`, writes
activation payloads under `activation_output/`, and prints a summary of each
stage. Nothing here uses real data — the generator (`pipeline/synthetic.py`)
scatters a synthetic "ground truth" population across the source files so the
ingestion stage has something realistic to reconcile.

## Run the visual app (Streamlit)

The same engine also powers a presentation UI — a staged, visual walk-through
of all five stages plus a single-member journey view.

**Three ways to run it, easiest first:**

1. **Zero-install demo (recommended for presenting).** Open
   `standalone_demo.html` by double-clicking it. It opens in any browser, needs
   no Python and no install, and works offline. It's a *snapshot* of one
   pipeline run — perfect for walking a room through the five stages, with the
   activation download buttons working. Re-generate it any time with
   `python build_standalone_demo.py`.

2. **One-click live app (Windows, if Python is installed).** Double-click
   `run_app.bat`. It installs dependencies on first run and launches the live
   Streamlit app in your browser. Use this when you want to change the member
   population live.

3. **Manual live app.**

   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```

This opens the app in a browser tab. Use the sidebar to set the member
population; the tabs walk through ingestion, enrichment, model, results, and
activation, and the **Member Journey** tab follows one at-risk member from raw
data to retention action. The app is a thin presentation layer — it calls the
same `engine.run_all()` used by the CLI, so the logic is identical.

## Project layout

```
pipeline/
  synthetic.py     Stage 0: generate scattered synthetic sources
  ingestion.py     Stage 1: reconcile sources into one member table
  enrichment.py    Stage 2: join third-party features
  model.py         Stage 3: train + score + explain (XGBoost + SHAP)
  activation.py    Stage 5: reshape into destination payloads
run_pipeline.py    orchestrates all stages + the single-member trace
```

---

## Design notes

- **UI-agnostic by design.** No stage imports any interface library. The
  Streamlit layer will call `ingestion.run()`, `enrichment.run()`,
  `model.train_and_score()`, and `activation.*` directly.
- **A believable model, not a suspicious one.** The hold-out ROC-AUC lands
  around **0.75**. That's realistic for this signal set; an AUC near 0.99 on a
  churn problem usually means leakage, not skill.
- **Thin slice first.** This is the deliberately narrow end-to-end spine (two
  sources, one enrichment set, one model, three activation destinations). It
  is built to be widened — more sources and adapters, richer enrichment, more
  activation destinations — without changing the shape.

## What a production version would add

- Real historical labels with time-based validation (train on past, validate
  on a later window) to avoid leakage.
- Real source connectors (warehouse, event bus, CRM) behind the same adapter
  interface.
- Threshold tuning to intervention economics, plus experiment tracking and
  drift monitoring around the model stage.
- Measurement of whether activations actually reduce churn (holdouts), not
  just whether the model predicts it.

---

*Capability demo. All data is synthetic; no real member data is involved.*
