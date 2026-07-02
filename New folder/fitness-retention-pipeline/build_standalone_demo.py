"""
build_standalone_demo.py
========================
Runs the pipeline once and bakes the results into a SINGLE self-contained
HTML file (standalone_demo.html) that needs no Python, no install, and no
server. The presenter just double-clicks the HTML — it opens in any browser,
works offline, and walks through all five stages plus the member journey.

Run once (on a machine that has the pipeline set up):
    python build_standalone_demo.py

Then ship the generated `standalone_demo.html` anywhere. It is a snapshot of
one pipeline run; re-run this script to refresh the numbers.
"""

import json

import pandas as pd

import engine

N = 3000


def df_records(df, cols=None, n=None):
    d = df[cols] if cols else df
    if n:
        d = d.head(n)
    return json.loads(d.to_json(orient="records"))


def build_payload():
    d = engine.run_all(N)
    scored = d["scored"]
    bands = scored["risk_band"].value_counts()

    # Members for results + journey (top at-risk plus a few healthy for contrast).
    ranked = scored.sort_values("churn_risk", ascending=False)
    journey_cols = [
        "member_id", "churn_risk", "risk_band", "top_reasons",
        "visits_last_30d", "days_since_last_visit", "tenure_months",
        "contract_annual", "distance_km", "wearable_active",
    ]
    members = df_records(ranked, journey_cols, n=60)
    # add a few low-risk members for the journey contrast
    low = ranked[ranked["risk_band"] == "Low"].tail(6)
    members += df_records(low, journey_cols)

    payload = {
        "meta": {
            "n_members": int(len(scored)),
            "roc_auc": d["metrics"]["roc_auc"],
            "n_features": d["metrics"]["n_features"],
            "churn_rate": d["generation"]["churn_rate"],
            "events": d["generation"]["events"],
            "high": int(bands.get("High", 0)),
            "medium": int(bands.get("Medium", 0)),
            "low": int(bands.get("Low", 0)),
        },
        "core_preview": df_records(d["core_preview"]),
        "events_preview": d["events_preview"],
        "third_preview": df_records(d["third_preview"]),
        "unified_preview": df_records(d["unified"].head(12)),
        "added_features": d["added_features"],
        "enriched_preview": df_records(
            d["enriched"], ["member_id"] + d["added_features"] + ["churned"], n=12
        ),
        "feature_importance": [
            {"feature": f, "importance": round(v, 3)}
            for f, v in d["metrics"]["feature_importance"][:10]
        ],
        "members": members,
        "crm": df_records(d["crm"]),
        "crm_count": int(len(d["crm"])),
        "audience": d["audience"],
        "alerts": d["alerts"],
    }
    return payload


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fitness &amp; Wellness — Retention Intelligence</title>
<style>
  :root {
    --accent:#2dd4bf; --high:#f97066; --med:#fdb022; --low:#32d583;
    --bg:#0b1220; --panel:#111c30; --panel2:#141c2f; --border:#1e2d47;
    --text:#e2e8f0; --muted:#93a4bf; --muted2:#64748b;
  }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--text);
    font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
    line-height:1.5; }
  .wrap { max-width:1240px; margin:0 auto; padding:26px 22px 60px; }
  .hero { background:linear-gradient(120deg,#0e1a30 0%,#10233a 55%,#123a3a 100%);
    border:1px solid var(--border); border-radius:18px; padding:26px 30px; }
  .hero h1 { margin:0; font-size:2rem; font-weight:750; letter-spacing:-.5px; color:#f1f5f9; }
  .hero p { margin:6px 0 0; color:var(--muted); font-size:1.02rem; }
  .tag { display:inline-block; margin-top:12px; padding:3px 12px;
    border:1px solid #2dd4bf55; border-radius:999px; color:var(--accent);
    font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; }
  .flow { display:flex; gap:8px; margin:18px 0; flex-wrap:wrap; }
  .flow .pill { flex:1; min-width:120px; text-align:center; background:var(--panel);
    border:1px solid var(--border); border-radius:12px; padding:10px 8px;
    color:#c7d2e2; font-weight:600; font-size:.9rem; }
  .flow .pill span { display:block; color:var(--muted2); font-size:.68rem;
    font-weight:600; letter-spacing:.12em; text-transform:uppercase; }
  .flow .arrow { align-self:center; color:var(--accent); font-size:1.1rem; }
  .cards { display:flex; gap:14px; margin:10px 0 18px; flex-wrap:wrap; }
  .card { flex:1; min-width:170px; background:var(--panel); border:1px solid var(--border);
    border-left:4px solid var(--accent); border-radius:12px; padding:16px 18px; }
  .card .k { color:#8595ad; font-size:.74rem; letter-spacing:.1em; text-transform:uppercase; margin-bottom:6px; }
  .card .v { color:#f1f5f9; font-size:1.7rem; font-weight:750; line-height:1; }
  .card .s { color:var(--muted2); font-size:.78rem; margin-top:5px; }
  .tabs { display:flex; gap:6px; flex-wrap:wrap; border-bottom:1px solid var(--border); margin-bottom:18px; }
  .tabs button { background:none; border:none; color:var(--muted); padding:11px 16px;
    font-size:.95rem; font-weight:600; cursor:pointer; border-bottom:2px solid transparent; }
  .tabs button.active { color:var(--accent); border-bottom-color:var(--accent); }
  .tab { display:none; } .tab.active { display:block; }
  h2 { color:#eef2f8; font-size:1.3rem; margin:0 0 6px; }
  .sub { color:var(--muted); margin:0 0 16px; }
  .grid2 { display:grid; grid-template-columns:1fr 1fr; gap:18px; }
  @media (max-width:820px){ .grid2 { grid-template-columns:1fr; } }
  table { width:100%; border-collapse:collapse; font-size:.85rem; }
  th,td { text-align:left; padding:7px 10px; border-bottom:1px solid var(--border); }
  th { color:var(--muted2); font-weight:600; font-size:.72rem; text-transform:uppercase; letter-spacing:.06em; }
  td { color:#dbe4f0; }
  .mono { font-family:ui-monospace,Menlo,Consolas,monospace; font-size:.78rem; }
  pre { background:#0c1526; border:1px solid var(--border); border-radius:10px;
    padding:12px 14px; overflow:auto; color:#bcd0ee; font-size:.78rem; max-height:340px; }
  .lbl { color:var(--muted); font-size:.9rem; margin:0 0 8px; }
  .lbl code { background:#14243d; padding:1px 7px; border-radius:6px; color:#9fd; font-size:.8rem; }
  .reason { display:inline-block; background:#14243d; border:1px solid #24406b; color:#bcd0ee;
    border-radius:999px; padding:3px 11px; margin:3px 4px 0 0; font-size:.82rem; }
  .badge { display:inline-block; padding:2px 12px; border-radius:999px; font-weight:700; font-size:.82rem; }
  .step { background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:14px 18px; margin-bottom:10px; }
  .step .slab { color:var(--accent); font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; font-weight:700; margin-bottom:4px; }
  .step .body { color:#dbe4f0; font-size:.98rem; }
  .bar-row { display:flex; align-items:center; gap:10px; margin:6px 0; }
  .bar-row .name { width:170px; color:#c7d2e2; font-size:.82rem; text-align:right; }
  .bar-row .track { flex:1; background:#0c1526; border-radius:6px; height:16px; overflow:hidden; }
  .bar-row .fill { height:100%; background:var(--accent); border-radius:6px; }
  .bar-row .val { width:52px; color:var(--muted); font-size:.78rem; }
  .donut-wrap { display:flex; align-items:center; gap:22px; }
  .donut { width:150px; height:150px; border-radius:50%; }
  .legend div { margin:6px 0; color:#c7d2e2; font-size:.9rem; }
  .dot { display:inline-block; width:11px; height:11px; border-radius:50%; margin-right:8px; }
  button.dl { background:var(--accent); color:#04201c; border:none; border-radius:9px;
    padding:9px 14px; font-weight:700; cursor:pointer; font-size:.85rem; margin-top:10px; width:100%; }
  select { background:var(--panel); color:var(--text); border:1px solid var(--border);
    border-radius:9px; padding:9px 12px; font-size:.95rem; min-width:220px; }
  .chips { margin:8px 0; }
  .foot { color:var(--muted2); font-size:.8rem; margin-top:28px; text-align:center; }
  .controls { margin:0 0 14px; }
  .controls label { color:var(--muted); font-size:.85rem; margin-right:10px; }
  .filterbtn { background:var(--panel); border:1px solid var(--border); color:#c7d2e2;
    border-radius:999px; padding:5px 14px; font-size:.82rem; cursor:pointer; margin-right:6px; }
  .filterbtn.active { border-color:var(--accent); color:var(--accent); }
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <h1>Fitness &amp; Wellness — Retention Intelligence</h1>
    <p>From data scattered across source systems to a targeted retention action — end to end.</p>
    <span class="tag">Ingest → Enrich → Model → Results → Activate</span>
  </div>

  <div class="flow">
    <div class="pill"><span>Stage 1</span>Ingestion</div><div class="arrow">→</div>
    <div class="pill"><span>Stage 2</span>Enrichment</div><div class="arrow">→</div>
    <div class="pill"><span>Stage 3</span>Model</div><div class="arrow">→</div>
    <div class="pill"><span>Stage 4</span>Results</div><div class="arrow">→</div>
    <div class="pill"><span>Stage 5</span>Activation</div>
  </div>

  <div class="cards" id="metricCards"></div>

  <div class="tabs" id="tabbar"></div>
  <div id="panels"></div>

  <div class="foot">All data is synthetic. Capability demonstration — snapshot of one pipeline run.</div>
</div>

<script>
const DATA = __DEMO_DATA__;
const C = { High:'#f97066', Medium:'#fdb022', Low:'#32d583' };

function el(html){ const t=document.createElement('template'); t.innerHTML=html.trim(); return t.content.firstChild; }
function badge(b){ return `<span class="badge" style="background:${C[b]}22;color:${C[b]};border:1px solid ${C[b]}66">${b}</span>`; }
function reasons(arr){ return (arr&&arr.length? arr : ['healthy — no flags']).map(r=>`<span class="reason">${r}</span>`).join(''); }
function table(rows){
  if(!rows.length) return '<p class="sub">No rows.</p>';
  const cols=Object.keys(rows[0]);
  let h='<table><thead><tr>'+cols.map(c=>`<th>${c}</th>`).join('')+'</tr></thead><tbody>';
  h+=rows.map(r=>'<tr>'+cols.map(c=>`<td>${r[c]}</td>`).join('')+'</tr>').join('');
  return h+'</tbody></table>';
}
function download(name, text, type){
  const b=new Blob([text],{type}); const u=URL.createObjectURL(b);
  const a=document.createElement('a'); a.href=u; a.download=name; a.click(); URL.revokeObjectURL(u);
}
function csvFrom(rows){
  const cols=Object.keys(rows[0]);
  return cols.join(',')+'\n'+rows.map(r=>cols.map(c=>r[c]).join(',')).join('\n');
}

// ---- metric cards ----
const m=DATA.meta;
document.getElementById('metricCards').innerHTML =
  card('Members', m.n_members.toLocaleString(), 'unified from 2 sources') +
  card('Model ROC-AUC', m.roc_auc, m.n_features+' features') +
  card('High-risk flagged', m.high.toLocaleString(), Math.round(m.high/m.n_members*100)+'% of base') +
  card('Base churn rate', Math.round(m.churn_rate*100)+'%', 'historical label');
function card(k,v,s){ return `<div class="card"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`; }

// ---- tabs ----
const TABS = [
  ['Ingestion', ingestion], ['Enrichment', enrichment], ['Model', model],
  ['Results', results], ['Activation', activation], ['Member Journey', journey]
];
const tabbar=document.getElementById('tabbar'), panels=document.getElementById('panels');
TABS.forEach(([name,fn],i)=>{
  const b=el(`<button>${name}</button>`); if(i===0)b.className='active';
  b.onclick=()=>{ [...tabbar.children].forEach(x=>x.classList.remove('active'));
    [...panels.children].forEach(x=>x.classList.remove('active'));
    b.classList.add('active'); panels.children[i].classList.add('active'); };
  tabbar.appendChild(b);
  const p=el(`<div class="tab${i===0?' active':''}"></div>`); p.appendChild(fn()); panels.appendChild(p);
});

function ingestion(){
  const ev=JSON.stringify(DATA.events_preview,null,2);
  return el(`<div>
    <h2>Reconciling differently-shaped sources</h2>
    <p class="sub">The hard part of ingestion isn't connecting — it's reconciliation. Two sources arrive in different shapes, keys and grains, and are unified into one member table.</p>
    <div class="grid2">
      <div><p class="lbl">Source A · Membership core &nbsp; <code>CSV · one row per member</code></p>${table(DATA.core_preview)}</div>
      <div><p class="lbl">Source B · Engagement events &nbsp; <code>JSON · many rows per member</code></p><pre>${ev}</pre></div>
    </div>
    <p class="sub" style="margin-top:12px">Note the key mismatch (<code>memberId</code> vs <code>member_id</code>) and the grain difference — events are aggregated into per-member 30-day features before joining.</p>
    <p class="lbl">→ Unified member table</p>${table(DATA.unified_preview)}
  </div>`);
}
function enrichment(){
  const chips=DATA.added_features.map(f=>`<span class="reason">${f}</span>`).join('');
  return el(`<div>
    <h2>Enriching with third-party data the model uses</h2>
    <p class="sub">Enrichment isn't decorative — the joined features are consumed by the model, so they visibly change predictions.</p>
    <div class="grid2">
      <div><p class="lbl">Third-party demographics &nbsp; <code>joined on member_id</code></p>${table(DATA.third_preview)}</div>
      <div><p class="lbl">Features added to the model</p><div class="chips">${chips}</div>
        <p class="sub" style="margin-top:10px">The categorical <code>income_band</code> is one-hot encoded; distance and wearable engagement enter the model directly.</p></div>
    </div>
    <p class="lbl">→ Enriched table (sample)</p>${table(DATA.enriched_preview)}
  </div>`);
}
function model(){
  const max=Math.max(...DATA.feature_importance.map(f=>f.importance));
  const bars=DATA.feature_importance.map(f=>`<div class="bar-row"><div class="name">${f.feature}</div>
    <div class="track"><div class="fill" style="width:${(f.importance/max*100).toFixed(0)}%"></div></div>
    <div class="val">${f.importance}</div></div>`).join('');
  const tot=m.high+m.medium+m.low;
  const hi=m.high/tot*360, md=(m.high+m.medium)/tot*360;
  const donut=`background:conic-gradient(${C.High} 0 ${hi}deg, ${C.Medium} ${hi}deg ${md}deg, ${C.Low} ${md}deg 360deg);`;
  return el(`<div>
    <h2>Churn / engagement-risk model</h2>
    <p class="sub">Hold-out ROC-AUC ${m.roc_auc} · ${m.n_features} features · trained with XGBoost, explained with SHAP.</p>
    <div class="grid2">
      <div><p class="lbl">What drives churn · mean |SHAP| across members</p>${bars}</div>
      <div><p class="lbl">Risk band distribution</p>
        <div class="donut-wrap"><div class="donut" style="${donut}"></div>
          <div class="legend">
            <div><span class="dot" style="background:${C.High}"></span>High · ${m.high}</div>
            <div><span class="dot" style="background:${C.Medium}"></span>Medium · ${m.medium}</div>
            <div><span class="dot" style="background:${C.Low}"></span>Low · ${m.low}</div>
          </div></div></div>
    </div>
    <p class="sub" style="margin-top:14px">A hold-out AUC near 0.75–0.80 is realistic for this signal set; a value close to 0.99 would usually indicate leakage, not skill.</p>
  </div>`);
}
function results(){
  const box=el(`<div><h2>At-risk members, ranked — with reasons</h2>
    <p class="sub">Filter by risk band. Members are ordered by churn risk.</p>
    <div class="controls" id="filters"></div><div id="rlist"></div></div>`);
  const bandsList=['High','Medium','Low']; let active={High:true,Medium:false,Low:false};
  const filters=box.querySelector('#filters'), rlist=box.querySelector('#rlist');
  function draw(){
    const sel=bandsList.filter(b=>active[b]);
    const rows=DATA.members.filter(x=>sel.includes(x.risk_band)).slice(0,14);
    rlist.innerHTML=rows.map(r=>`<div class="step">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <div class="body"><b>${r.member_id}</b> &nbsp; ${badge(r.risk_band)}</div>
        <div style="color:${C[r.risk_band]};font-size:1.3rem;font-weight:750">${r.churn_risk.toFixed(2)}</div>
      </div><div style="margin-top:8px">${reasons(r.top_reasons)}</div></div>`).join('')
      || '<p class="sub">No members in the selected bands.</p>';
  }
  bandsList.forEach(b=>{ const btn=el(`<button class="filterbtn${active[b]?' active':''}">${b}</button>`);
    btn.onclick=()=>{ active[b]=!active[b]; btn.classList.toggle('active'); draw(); }; filters.appendChild(btn); });
  draw(); return box;
}
function activation(){
  const box=el(`<div><h2>One scored list → three destination shapes</h2>
    <p class="sub">The same at-risk population, reshaped into the payload each activation system expects.</p>
    <div class="grid2" style="grid-template-columns:1fr 1fr 1fr">
      <div><p class="lbl">📇 CRM campaign</p><p class="sub">High-risk members + mapped offer.</p>
        ${table(DATA.crm.slice(0,7))}<button class="dl" id="dlcrm">Download crm_campaign.csv (${DATA.crm_count} rows)</button></div>
      <div><p class="lbl">📡 Ad audience</p><p class="sub">Hashed match keys — no raw ids leave.</p>
        <p class="v" style="font-size:1.5rem;font-weight:750;color:#f1f5f9">${DATA.audience.length.toLocaleString()}</p>
        <pre>${DATA.audience.slice(0,4).join('\n')}\n…</pre>
        <button class="dl" id="dlaud">Download ad_audience.json</button></div>
      <div><p class="lbl">🔔 Ops alerts</p><p class="sub">Prioritized, with reasons + action.</p>
        <pre>${JSON.stringify(DATA.alerts[0],null,2)}</pre>
        <button class="dl" id="dlops">Download ops_alerts.json</button></div>
    </div></div>`);
  box.querySelector('#dlcrm').onclick=()=>download('crm_campaign.csv',csvFrom(DATA.crm),'text/csv');
  box.querySelector('#dlaud').onclick=()=>download('ad_audience_hashed.json',JSON.stringify(DATA.audience),'application/json');
  box.querySelector('#dlops').onclick=()=>download('ops_alerts.json',JSON.stringify(DATA.alerts,null,2),'application/json');
  return box;
}
function journey(){
  const box=el(`<div><h2>Follow one member through the whole pipeline</h2>
    <p class="sub">Pick a member and trace them from raw data to retention action.</p>
    <div style="margin-bottom:14px"><select id="msel"></select></div><div id="jbody"></div></div>`);
  const sel=box.querySelector('#msel'), body=box.querySelector('#jbody');
  DATA.members.forEach((r,i)=>{ const o=document.createElement('option'); o.value=i;
    o.textContent=`${r.member_id}  ·  ${r.risk_band}  ·  ${r.churn_risk.toFixed(2)}`; sel.appendChild(o); });
  function draw(){
    const r=DATA.members[sel.value];
    const act = r.risk_band==='High' ? 'CRM retention offer &nbsp;+&nbsp; hashed into ad audience &nbsp;+&nbsp; ops alert'
      : r.risk_band==='Medium' ? 'hashed into ad audience' : 'no intervention (healthy member)';
    const steps=[
      ['① Ingested', `visits (30d) <b>${r.visits_last_30d}</b> &nbsp;·&nbsp; days since last visit <b>${r.days_since_last_visit}</b> &nbsp;·&nbsp; tenure <b>${r.tenure_months}m</b> &nbsp;·&nbsp; annual <b>${r.contract_annual?'yes':'no'}</b>`],
      ['② Enriched', `distance <b>${r.distance_km} km</b> &nbsp;·&nbsp; wearable active <b>${r.wearable_active?'yes':'no'}</b>`],
      ['③ Scored', `churn risk <b style="color:${C[r.risk_band]}">${r.churn_risk.toFixed(2)}</b> &nbsp; ${badge(r.risk_band)}`],
      ['④ Reasons', reasons(r.top_reasons)],
      ['⑤ Activated', act]
    ];
    body.innerHTML=steps.map(([l,b])=>`<div class="step"><div class="slab">${l}</div><div class="body">${b}</div></div>`).join('');
  }
  sel.onchange=draw; draw(); return box;
}
</script>
</body>
</html>"""


def main():
    payload = build_payload()
    html = HTML_TEMPLATE.replace("__DEMO_DATA__", json.dumps(payload))
    with open("standalone_demo.html", "w", encoding="utf-8") as f:
        f.write(html)
    kb = round(len(html) / 1024)
    print(f"Wrote standalone_demo.html ({kb} KB) — double-click to open, no install needed.")


if __name__ == "__main__":
    main()
