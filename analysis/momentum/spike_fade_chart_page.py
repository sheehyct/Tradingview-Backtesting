"""Build the private chart page for the TVB-49 scalp view (timed exits, coin groups).

Reads results/tvb49_spike_fade_scalp_<venue>.json and ..._daily.json (written by spike_fade_scalp
report) and writes results/tvb49_scalp_page.html, a self-contained page that draws ONLY numbers
present in those files. The page is a view for the owner; SPIKE_FADE_RECEIPT.md is the record. The
published link is never written into this repository (it is public).

    uv run python -m analysis.momentum.spike_fade_chart_page
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent
RESULTS = HERE / "results"
HOLDS = ("1", "2", "3", "5", "10", "15")
GROUPS = ("majors", "liquid alts", "mid alts", "thin alts")
NOW = ("first coin", "2-4 coins", "5+ coins")
SIZES = ("3-4x", "4-6x", "6x+")
BOOK_HOLDS = ("1", "5", "15")


def _pct(x: float | None) -> float | None:
    return None if x is None else round(x * 100, 4)


def _grid(block: dict, order: tuple[str, ...]) -> dict:
    out = {}
    for name in order:
        cells = block.get(name, {})
        out[name] = {
            "mean": [_pct(cells.get(h, {}).get("mean")) for h in HOLDS],
            "win": [_pct(cells.get(h, {}).get("win")) for h in HOLDS],
            "n": max((cells.get(h, {}).get("n", 0) for h in HOLDS), default=0),
        }
    return out


def _side(block: dict, daily: dict) -> dict:
    hand = [block["by_hold"].get(h, {}).get("hand", {}) for h in HOLDS]
    return {
        "n": max((c.get("n", 0) for c in hand), default=0),
        "mean": [_pct(c.get("mean")) for c in hand],
        "lo": [_pct(c.get("mean_lo")) for c in hand],
        "hi": [_pct(c.get("mean_hi")) for c in hand],
        "win": [_pct(c.get("win")) for c in hand],
        "flat": [_pct(c.get("flat")) for c in hand],
        "worst10": [_pct(c.get("worst10")) for c in hand],
        "best": [_pct(c.get("best_med")) for c in hand],
        "total": [c.get("book_total") for c in hand],
        "group": _grid(block["group"], GROUPS),
        "now": _grid(block["spiking_now"], NOW),
        "size": _grid(block["size"], SIZES),
        "day": {h: block["by_day"].get(h) for h in BOOK_HOLDS},
        "series": {h: daily.get(h, []) for h in BOOK_HOLDS},
    }


def _mfp(costs: dict) -> dict:
    """The MyFundedPerps cost check: gross and net average per trade by hold, for each side and entry."""
    reduced = costs["all"]["MFP Reduced Fees, measured spread"]
    standard = costs["all"]["MFP standard, measured spread"]

    def exact(x: float) -> float:
        return round(x * 100, 6)  # the page rounds once, to 3 places

    out: dict = {"alerts": costs["alerts"], "sample": costs["sample_alerts"]}
    for side in ("up", "down"):
        market = [reduced[side]["market"][str(h)] for h in HOLDS]
        limit = [reduced[side]["limit"][str(h)] for h in HOLDS]
        out[side] = {
            "n": market[0]["n"],
            "gross": [exact(c["gross"]) for c in market],
            "spread": [exact(c["spread"]) for c in market],
            "net": [exact(c["net"]) for c in market],
            "win": [exact(c["net_win"]) for c in market],
            "total": [c["net_total"] for c in market],
            "limit": [exact(c["net"]) for c in limit],
            "standard": [exact(standard[side]["market"][str(h)]["net"]) for h in HOLDS],
        }
    return out


def build_data(results: Path = RESULTS) -> dict:
    def load(name: str) -> dict:
        return json.loads((results / name).read_text(encoding="utf-8"))

    bn, bn_day = (
        load("tvb49_spike_fade_scalp_binance.json"),
        load("tvb49_spike_fade_scalp_binance_daily.json"),
    )
    hl, hl_day = (
        load("tvb49_spike_fade_scalp_hyperliquid.json"),
        load("tvb49_spike_fade_scalp_hyperliquid_daily.json"),
    )
    return {
        "holds": [int(h) for h in HOLDS],
        "bookHolds": list(BOOK_HOLDS),
        "stake": bn["stake"],
        "alerts": bn["alerts"],
        "bn": {s: _side(bn["all"][s], bn_day["all"][s]) for s in ("up", "down")},
        "hl": {s: _side(hl["1m bars:"][s], hl_day["1m bars:"][s]) for s in ("up", "down")},
        "mfp": _mfp(load("tvb49_spike_fade_costs.json")),
    }


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spike fade scalp view</title>
<meta name="claude:search" content="Charts of a research event study on fading price-spike alerts on crypto perpetuals with a timed exit of 1 to 15 minutes. Line charts show average return per trade and share in profit by hold time, by coin liquidity group, by how many coins were spiking together and by spike size, plus a running equal-size book by day. A final section takes MyFundedPerps commission and spread off. A read-only research dashboard.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* layout: one reading column; each finding is a sentence, a chart pair, and its numbers */
:root{
  color-scheme:light;
  --surface:#ffffff; --page:#f4f5f7; --ink:#191919; --muted:#666666; --rule:#e2e4e8;
  --s1:#257de0; --s2:#f47230; --s3:#00b894; --s4:#f2a600;
  --sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,Consolas,monospace;
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){
    color-scheme:dark;
    --surface:#191919; --page:#101113; --ink:#efefef; --muted:#9c9c9c; --rule:#303236;
    --s1:#338ced; --s2:#e76624; --s3:#00a888; --s4:#d28e05;
  }
}
:root[data-theme="dark"]{
  color-scheme:dark;
  --surface:#191919; --page:#101113; --ink:#efefef; --muted:#9c9c9c; --rule:#303236;
  --s1:#338ced; --s2:#e76624; --s3:#00a888; --s4:#d28e05;
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--page);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.5}
main{max-width:1080px;margin:0 auto;padding:28px 16px 56px;display:flex;flex-direction:column;gap:28px}
h1{font-size:26px;font-weight:600;margin:0;text-wrap:balance}
h2{font-size:18px;font-weight:600;margin:0;text-wrap:balance}
h3{font-size:13px;font-weight:600;margin:0;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
p{margin:0;max-width:72ch}
.sub{color:var(--muted)}
.num{font-family:var(--mono);font-variant-numeric:tabular-nums}
section{display:flex;flex-direction:column;gap:12px}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:14px 14px 10px;display:flex;flex-direction:column;gap:8px;min-width:0}
.plot{position:relative;height:270px}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12.5px;color:var(--muted)}
.legend span{display:inline-flex;align-items:center;gap:6px}
.legend i{width:14px;height:3px;border-radius:2px;display:inline-block}
details{font-size:12.5px}
summary{cursor:pointer;color:var(--muted)}
summary:focus-visible{outline:2px solid var(--s1);outline-offset:2px}
.scroll{overflow-x:auto}
table{border-collapse:collapse;margin-top:6px;font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:12px}
th,td{padding:3px 10px 3px 0;text-align:right;white-space:nowrap;border-bottom:1px solid var(--rule)}
th:first-child,td:first-child{text-align:left}
th{color:var(--muted);font-weight:500}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
.fact{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:12px 14px}
.fact b{display:block;font-family:var(--mono);font-size:20px;font-weight:500}
.fact span{color:var(--muted);font-size:13px}
footer{color:var(--muted);font-size:13px}
</style>
</head>
<body>
<main>
<header>
  <h1>Spike fade, scalp view</h1>
  <p class="sub">Every scanner spike alert, faded with one exit rule: time. Entry at the close of the alert minute, out 1 to 15 minutes later. Binance perps, <span class="num" id="m-alerts"></span> alerts, June to December 2026. No fees, no spread, no funding, until the MyFundedPerps section near the end.</p>
</header>

<div class="facts" id="facts"></div>

<section>
  <h2>At 1 to 5 minutes the fade is a coin flip; what edge there is shows at 10 to 15</h2>
  <p class="sub">Average return per trade and share of trades in profit, by how long the fade is held. The shaded band is the 90% range of the average.</p>
  <div class="pair">
    <div class="card"><h3>Average per trade</h3><div class="legend" id="lg-mean"></div><div class="plot"><canvas id="c-mean"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-mean"></div></details></div>
    <div class="card"><h3>Share of trades in profit</h3><div class="legend" id="lg-win"></div><div class="plot"><canvas id="c-win"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-win"></div></details></div>
  </div>
</section>

<section>
  <h2>The move against you grows faster than the best point in your favour</h2>
  <p class="sub">Inside each hold: the typical best point reached (median trade) beside how far the worst 10% of trades went against the fade.</p>
  <div class="pair">
    <div class="card"><h3>Short the up-spike</h3><div class="legend" id="lg-rr-up"></div><div class="plot"><canvas id="c-rr-up"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-rr-up"></div></details></div>
    <div class="card"><h3>Buy the down-spike</h3><div class="legend" id="lg-rr-down"></div><div class="plot"><canvas id="c-rr-down"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-rr-down"></div></details></div>
  </div>
</section>

<section>
  <h2>No coin group stands apart; majors are the weakest</h2>
  <p class="sub">Average per trade by liquidity group. Groups use each coin's dollar volume over the 30 days before the alert: majors are BTC, ETH, SOL; liquid alts rank 25 or better; mid alts 26 to 75; thin alts below that.</p>
  <div class="pair">
    <div class="card"><h3>Short the up-spike</h3><div class="legend" id="lg-grp-up"></div><div class="plot"><canvas id="c-grp-up"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-grp-up"></div></details></div>
    <div class="card"><h3>Buy the down-spike</h3><div class="legend" id="lg-grp-down"></div><div class="plot"><canvas id="c-grp-down"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-grp-down"></div></details></div>
  </div>
</section>

<section>
  <h2>A lone coin's spike fades better than a market-wide one, over the six months</h2>
  <p class="sub">Average per trade by how many coins had already spiked the same way in the same 15 minutes when the alert fired. Added after the first read; it reverses in December on both venues.</p>
  <div class="pair">
    <div class="card"><h3>Short the up-spike</h3><div class="legend" id="lg-now-up"></div><div class="plot"><canvas id="c-now-up"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-now-up"></div></details></div>
    <div class="card"><h3>Buy the down-spike</h3><div class="legend" id="lg-now-down"></div><div class="plot"><canvas id="c-now-down"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-now-down"></div></details></div>
  </div>
</section>

<section>
  <h2>Spike size, entered after the big minute</h2>
  <p class="sub">Average per trade by the spike's size at the alert minute, in multiples of the coin's normal 15-minute range. The entry is that minute's close, so the size is already known.</p>
  <div class="pair">
    <div class="card"><h3>Short the up-spike</h3><div class="legend" id="lg-size-up"></div><div class="plot"><canvas id="c-size-up"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-size-up"></div></details></div>
    <div class="card"><h3>Buy the down-spike</h3><div class="legend" id="lg-size-down"></div><div class="plot"><canvas id="c-size-down"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-size-down"></div></details></div>
  </div>
</section>

<section>
  <h2>The book by day: $1,000 on every alert</h2>
  <p class="sub">Running total of equal-size trades in time order, for three holds. A sum of trades, not an account balance. The cliff in the buy book is one minute on 22 August, when 124 coins alerted down together.</p>
  <div class="pair">
    <div class="card"><h3>Short the up-spike</h3><div class="legend" id="lg-book-up"></div><div class="plot"><canvas id="c-book-up"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-book-up"></div></details></div>
    <div class="card"><h3>Buy the down-spike</h3><div class="legend" id="lg-book-down"></div><div class="plot"><canvas id="c-book-down"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-book-down"></div></details></div>
  </div>
</section>

<section>
  <h2>After MyFundedPerps costs: shorts lose at every hold, buys keep a thin positive from 3 minutes</h2>
  <p class="sub">Only the 34 coins MyFundedPerps lists (<span class="num" id="m-mfp"></span> alerts; it fills them off the Binance book). Costs taken off: 0.02% commission a round trip with the Reduced Fees add-on, plus the spread crossed going in and out, estimated from the trade tape at each moment. The resting-limit line is an upper bound: it assumes a limit waiting at the alert line is always filled, and its advantage comes from wicks lasting a few seconds.</p>
  <div class="pair">
    <div class="card"><h3>Short the up-spike</h3><div class="legend" id="lg-mfp-up"></div><div class="plot"><canvas id="c-mfp-up"></canvas></div><details open><summary>Numbers</summary><div class="scroll" id="t-mfp-up"></div></details></div>
    <div class="card"><h3>Buy the down-spike</h3><div class="legend" id="lg-mfp-down"></div><div class="plot"><canvas id="c-mfp-down"></canvas></div><details open><summary>Numbers</summary><div class="scroll" id="t-mfp-down"></div></details></div>
  </div>
</section>

<section>
  <h2>Hyperliquid spot check: the last 3.5 days of 1-minute bars</h2>
  <p class="sub">Same trade on Hyperliquid's own bars. A short window, mostly coins trading about $0.1M a day; a large share of positions are unchanged after a minute because nothing traded.</p>
  <div class="pair">
    <div class="card"><h3>Average per trade</h3><div class="legend" id="lg-hl-mean"></div><div class="plot"><canvas id="c-hl-mean"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-hl-mean"></div></details></div>
    <div class="card"><h3>Share of positions unchanged</h3><div class="legend" id="lg-hl-flat"></div><div class="plot"><canvas id="c-hl-flat"></canvas></div><details><summary>Numbers</summary><div class="scroll" id="t-hl-flat"></div></details></div>
  </div>
</section>

<footer>Research view of an event study. The record, with definitions and what is not counted, is the spike-fade receipt in the repository. Nothing here is a recommendation.</footer>
</main>

<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script>
const D = __DATA__;
const SIDE = {up: "Short the up-spike", down: "Buy the down-spike"};
const holdLabels = D.holds.map(h => h + " min");
const charts = [];
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const fmtPct = (v, d = 3) => v == null ? "-" : (v > 0 ? "+" : "") + v.toFixed(d) + "%";
const fmtShare = v => v == null ? "-" : v.toFixed(0) + "%";
const fmtUsd = v => v == null ? "-" : (v < 0 ? "-$" : "+$") + Math.abs(Math.round(v)).toLocaleString("en-US");
const alpha = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };

function legend(id, items) {
  document.getElementById(id).innerHTML = items.map(([label, color]) => `<span><i style="background:${color}"></i>${label}</span>`).join("");
}
function table(id, head, rows) {
  document.getElementById(id).innerHTML = "<table><thead><tr>" + head.map(h => `<th>${h}</th>`).join("") + "</tr></thead><tbody>" +
    rows.map(r => "<tr>" + r.map(c => `<td>${c}</td>`).join("") + "</tr>").join("") + "</tbody></table>";
}

// names each line at its right end, nudged apart so labels never overlap
const endLabels = {
  id: "endLabels",
  afterDatasetsDraw(chart) {
    const {ctx, chartArea} = chart;
    const items = [];
    chart.data.datasets.forEach((ds, i) => {
      if (!ds.endLabel || !chart.isDatasetVisible(i)) return;
      const pts = chart.getDatasetMeta(i).data;
      const last = pts[pts.length - 1];
      if (last) items.push({y: last.y, x: last.x, text: ds.endLabel});
    });
    items.sort((a, b) => a.y - b.y);
    for (let i = 1; i < items.length; i++) if (items[i].y - items[i - 1].y < 13) items[i].y = items[i - 1].y + 13;
    const over = items.length ? items[items.length - 1].y - (chartArea.bottom - 2) : 0;
    if (over > 0) items.forEach(it => { it.y -= over; });
    ctx.save();
    ctx.font = "500 11.5px " + css("--sans");
    ctx.fillStyle = css("--ink");
    ctx.textBaseline = "middle";
    items.forEach(it => ctx.fillText(it.text, it.x + 7, it.y));
    ctx.restore();
  }
};

function baseOptions(yFmt, tipFmt, extra = {}) {
  const muted = css("--muted"), rule = css("--rule");
  return Object.assign({
    responsive: true, maintainAspectRatio: false, animation: false,
    interaction: {mode: "index", intersect: false},
    layout: {padding: {right: extra.rightPad ?? 78, top: 6}},
    plugins: {
      legend: {display: false},
      tooltip: {
        filter: item => !item.dataset.band,
        callbacks: {label: c => " " + (c.dataset.tipName || c.dataset.label) + ": " + tipFmt(c.parsed.y)}
      }
    },
    scales: {
      x: {grid: {display: false}, border: {color: rule}, ticks: {color: muted, font: {family: css("--sans"), size: 11.5}, maxRotation: 0, autoSkip: true, maxTicksLimit: extra.xTicks ?? 12}, title: {display: !!extra.xTitle, text: extra.xTitle, color: muted, font: {family: css("--sans"), size: 11.5}}},
      y: {grid: {color: c => c.tick.value === (extra.zeroAt ?? 0) ? muted : rule, lineWidth: c => c.tick.value === (extra.zeroAt ?? 0) ? 1.2 : 1}, border: {display: false}, ticks: {color: muted, font: {family: css("--mono"), size: 11}, callback: yFmt}, suggestedMin: extra.min, suggestedMax: extra.max}
    }
  }, extra.options || {});
}
function line(label, data, color, more = {}) {
  return Object.assign({label, endLabel: label, data, borderColor: color, backgroundColor: color, borderWidth: 2, pointRadius: 3, pointHoverRadius: 5, tension: 0}, more);
}
function make(id, config) {
  charts.push(new Chart(document.getElementById(id), Object.assign({plugins: [endLabels]}, config)));
}

function drawHold(prefix, src, colors) {
  const sides = ["up", "down"];
  const band = [];
  sides.forEach((s, i) => {
    if (src[s].lo.some(v => v != null)) {
      band.push({label: "lo" + s, band: true, data: src[s].lo, borderWidth: 0, pointRadius: 0, fill: false});
      band.push({label: "hi" + s, band: true, data: src[s].hi, borderWidth: 0, pointRadius: 0, fill: "-1", backgroundColor: alpha(colors[i], 0.14)});
    }
  });
  make("c-" + prefix + "mean", {type: "line", data: {labels: holdLabels, datasets: sides.map((s, i) => line(SIDE[s], src[s].mean, colors[i], {endLabel: i ? "Buy" : "Short"})).concat(band)},
    options: baseOptions(v => fmtPct(v, 2), v => fmtPct(v), {xTitle: "hold"})});
  legend("lg-" + prefix + "mean", sides.map((s, i) => [SIDE[s] + " (" + src[s].n.toLocaleString("en-US") + " alerts)", colors[i]]));
  table("t-" + prefix + "mean", ["hold", "short avg", "short 90% range", "buy avg", "buy 90% range"],
    D.holds.map((h, k) => [h + " min", fmtPct(src.up.mean[k]), fmtPct(src.up.lo[k]) + " to " + fmtPct(src.up.hi[k]), fmtPct(src.down.mean[k]), fmtPct(src.down.lo[k]) + " to " + fmtPct(src.down.hi[k])]));
}

function drawGrid(key, order, tag) {
  const colors = [css("--s1"), css("--s2"), css("--s3"), css("--s4")];
  ["up", "down"].forEach(s => {
    const g = D.bn[s][key];
    make(`c-${tag}-${s}`, {type: "line", data: {labels: holdLabels, datasets: order.map((name, i) => line(name, g[name].mean, colors[i]))},
      options: baseOptions(v => fmtPct(v, 2), v => fmtPct(v), {xTitle: "hold"})});
    legend(`lg-${tag}-${s}`, order.map((name, i) => [name + " (" + g[name].n.toLocaleString("en-US") + ")", colors[i]]));
    table(`t-${tag}-${s}`, [tag === "grp" ? "group" : tag === "now" ? "at the alert" : "size", "alerts"].concat(holdLabels),
      order.map(name => [name, g[name].n.toLocaleString("en-US")].concat(g[name].mean.map((m, k) => fmtShare(g[name].win[k]) + " / " + fmtPct(m)))));
  });
}

function build() {
  charts.splice(0).forEach(c => c.destroy());
  const c1 = css("--s1"), c2 = css("--s2"), c3 = css("--s3"), c4 = css("--s4");
  document.getElementById("m-alerts").textContent = D.alerts.toLocaleString("en-US");

  const up = D.bn.up, dn = D.bn.down;
  document.getElementById("facts").innerHTML = [
    [fmtShare(up.win[0]) + " / " + fmtPct(up.mean[0]), "shorts held 1 minute: in profit / average per trade"],
    [fmtShare(up.win[5]) + " / " + fmtPct(up.mean[5]), "shorts held 15 minutes"],
    [fmtShare(dn.win[0]) + " / " + fmtPct(dn.mean[0]), "buys held 1 minute"],
    [fmtShare(dn.win[5]) + " / " + fmtPct(dn.mean[5]), "buys held 15 minutes"]
  ].map(([b, s]) => `<div class="fact"><b>${b}</b><span>${s}</span></div>`).join("");

  drawHold("", D.bn, [c1, c2]);
  make("c-win", {type: "line", data: {labels: holdLabels, datasets: ["up", "down"].map((s, i) => line(SIDE[s], D.bn[s].win, [c1, c2][i], {endLabel: i ? "Buy" : "Short"}))},
    options: baseOptions(v => v + "%", v => v.toFixed(0) + "%", {xTitle: "hold", min: 48, max: 62, zeroAt: 50})});
  legend("lg-win", [[SIDE.up, c1], [SIDE.down, c2], ["heavier line = 50%", css("--muted")]]);
  table("t-win", ["hold", "short in profit", "buy in profit", "short unchanged", "buy unchanged"],
    D.holds.map((h, k) => [h + " min", fmtShare(up.win[k]), fmtShare(dn.win[k]), fmtShare(up.flat[k]), fmtShare(dn.flat[k])]));

  ["up", "down"].forEach(s => {
    const d = D.bn[s];
    make("c-rr-" + s, {type: "bar", data: {labels: holdLabels, datasets: [
      {label: "best point, median trade", data: d.best, backgroundColor: c3, borderColor: css("--surface"), borderWidth: 1, borderRadius: {topLeft: 4, topRight: 4}, maxBarThickness: 22},
      {label: "worst 10% went against by", data: d.worst10, backgroundColor: c4, borderColor: css("--surface"), borderWidth: 1, borderRadius: {topLeft: 4, topRight: 4}, maxBarThickness: 22}]},
      options: baseOptions(v => v.toFixed(1) + "%", v => v.toFixed(2) + "%", {xTitle: "hold", rightPad: 8, min: 0})});
    legend("lg-rr-" + s, [["best point, median trade", c3], ["worst 10% went against by", c4]]);
    table("t-rr-" + s, ["hold", "best point (median)", "worst 10% against"], D.holds.map((h, k) => [h + " min", d.best[k].toFixed(2) + "%", d.worst10[k].toFixed(2) + "%"]));
  });

  drawGrid("group", ["majors", "liquid alts", "mid alts", "thin alts"], "grp");
  drawGrid("now", ["first coin", "2-4 coins", "5+ coins"], "now");
  drawGrid("size", ["3-4x", "4-6x", "6x+"], "size");

  ["up", "down"].forEach(s => {
    const d = D.bn[s], cols = [c1, c2, c3];
    const days = d.series[D.bookHolds[0]].map(r => r[0]);
    const sets = D.bookHolds.map((h, i) => { let run = 0; return line(h + " min", d.series[h].map(r => Math.round(run += r[1])), cols[i], {pointRadius: 0, pointHoverRadius: 4}); });
    make("c-book-" + s, {type: "line", data: {labels: days, datasets: sets},
      options: baseOptions(v => fmtUsd(v).replace("+", ""), v => fmtUsd(v), {xTicks: 7, rightPad: 56})});
    legend("lg-book-" + s, D.bookHolds.map((h, i) => ["out after " + h + " min", cols[i]]));
    table("t-book-" + s, ["hold", "total", "days up", "middle day", "worst day", "worst minute"],
      D.bookHolds.map(h => { const x = d.day[h]; const total = d.series[h].reduce((a, r) => a + r[1], 0);
        return [h + " min", fmtUsd(total), fmtShare(x.days_up * 100), fmtUsd(x.median_day), fmtUsd(x.worst_day[1]) + " (" + x.worst_day[0] + ")", fmtUsd(x.worst_minute[1]) + " (" + x.worst_minute[0] + " UTC, " + x.worst_minute[2] + " alerts)"]; }));
  });

  document.getElementById("m-mfp").textContent = D.mfp.alerts.toLocaleString("en-US");
  ["up", "down"].forEach(s => {
    const d = D.mfp[s];
    make("c-mfp-" + s, {type: "line", data: {labels: holdLabels, datasets: [
      line("before costs", d.gross, c1, {borderDash: [5, 4]}),
      line("after costs", d.net, c2),
      line("limit at the line", d.limit, c3, {tipName: "after costs, limit resting at the line (upper bound)"})]},
      options: baseOptions(v => fmtPct(v, 2), v => fmtPct(v), {xTitle: "hold", rightPad: 104, min: -0.08, max: 0.1})});
    legend("lg-mfp-" + s, [["before costs, market entry (" + d.n.toLocaleString("en-US") + " alerts)", c1], ["after costs, market entry", c2], ["after costs, limit resting at the line (upper bound)", c3]]);
    table("t-mfp-" + s, ["hold", "before costs", "spread", "after costs", "in profit", "total at $1,000 a trade", "at the standard fee", "limit at the line"],
      D.holds.map((h, k) => [h + " min", fmtPct(d.gross[k]), fmtPct(-d.spread[k]), fmtPct(d.net[k]), fmtShare(d.win[k]), fmtUsd(d.total[k]), fmtPct(d.standard[k]), fmtPct(d.limit[k])]));
  });

  drawHold("hl-", D.hl, [c1, c2]);
  make("c-hl-flat", {type: "line", data: {labels: holdLabels, datasets: ["up", "down"].map((s, i) => line(SIDE[s], D.hl[s].flat, [c1, c2][i], {endLabel: i ? "Buy" : "Short"}))},
    options: baseOptions(v => v + "%", v => v.toFixed(0) + "%", {xTitle: "hold", min: 0})});
  legend("lg-hl-flat", [[SIDE.up, c1], [SIDE.down, c2]]);
  table("t-hl-flat", ["hold", "short unchanged", "buy unchanged", "short in profit", "buy in profit"],
    D.holds.map((h, k) => [h + " min", fmtShare(D.hl.up.flat[k]), fmtShare(D.hl.down.flat[k]), fmtShare(D.hl.up.win[k]), fmtShare(D.hl.down.win[k])]));
}

build();
new MutationObserver(build).observe(document.documentElement, {attributes: true, attributeFilter: ["data-theme"]});
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", build);
</script>
</body>
</html>
"""


def main() -> None:
    data = build_data()
    out = RESULTS / "tvb49_scalp_page.html"
    out.write_text(
        PAGE.replace("__DATA__", json.dumps(data, separators=(",", ":"))), encoding="utf-8"
    )
    print(f"{out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
