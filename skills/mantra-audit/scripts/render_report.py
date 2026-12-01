#!/usr/bin/env python3
"""Render audit/report.html: a self-contained dashboard from results.json, findings.json and site-check.json.

Usage: python3 render_report.py audit
"""
import argparse
from html import escape
from pathlib import Path

from common import engine_label, fail, load_json

TAGS = {
    "competitor": ("Competitor named", True),
    "absent": ("Absent", True),
    "inaccurate": ("Inaccurate", False),
    "content-gap": ("Content gap", False),
    "citation-gap": ("Citation gap", False),
    "technical": ("Technical", False),
}
ORDER = {"P1": 0, "P2": 1, "P3": 2}

CSS = """
:root{--paper:#edebe5;--ink:#0e0e0c;--muted:#6e6c66;--signal:#ff4a1c;--rl:rgba(237,235,229,.12);--rm:#8c8a83;--soft:#c9c6be}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 Geist,ui-sans-serif,system-ui,-apple-system,"Helvetica Neue",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1240px;margin:0 auto;padding:40px 20px 64px}
.mono{font-family:"Geist Mono",ui-monospace,SFMono-Regular,monospace;font-size:11px;letter-spacing:.05em;text-transform:uppercase}
.muted{color:var(--muted)}
.top{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:28px}
.brandmark{display:flex;align-items:center;gap:10px;font-weight:500;letter-spacing:-.04em;font-size:18px}
.brandmark svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:2.6;stroke-linecap:round}
h1{font-size:clamp(2.2rem,5vw,4rem);line-height:.98;letter-spacing:-.05em;font-weight:400;margin:0 0 14px}
h1 em,.verdict em{font-family:"Instrument Serif",serif;font-style:italic;font-weight:400}
.verdict{font-size:clamp(1.1rem,1.6vw,1.35rem);letter-spacing:-.02em;max-width:62ch;margin:0 0 32px}
.report{background:var(--ink);color:var(--paper);border-radius:24px;padding:clamp(14px,2vw,26px);display:flex;flex-direction:column;gap:16px}
.report .muted{color:var(--rm)}
.flag{align-self:flex-start;display:inline-flex;gap:8px;align-items:center;padding:7px 12px;border-radius:999px;border:1px solid rgba(255,74,28,.55);color:var(--signal)}
.dot{width:7px;height:7px;border-radius:50%;background:var(--signal);display:inline-block}
.bar-head{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px 28px;padding:4px}
.title{font-size:clamp(1.4rem,2.4vw,2rem);letter-spacing:-.04em;margin:6px 0 0}
dl{display:flex;gap:26px;flex-wrap:wrap;margin:0}dl div{display:flex;flex-direction:column;gap:4px}dt{color:var(--rm)}dd{margin:0;text-transform:none;letter-spacing:.01em}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:1px;background:var(--rl);border:1px solid var(--rl);border-radius:16px;overflow:hidden}
.kpi{background:var(--ink);padding:18px;display:flex;flex-direction:column;gap:8px}
.kpi-n{font-size:clamp(2.2rem,3.6vw,3.4rem);line-height:.95;letter-spacing:-.06em;font-weight:300;margin:0}
.kpi-n small{font-size:.45em;color:var(--rm);margin-left:2px}.you .kpi-n{color:var(--signal)}
.kpi p{margin:0}.kpi-s{font-size:13px;color:var(--soft);margin-top:auto!important}
.meter{height:4px;border-radius:4px;background:var(--rl);overflow:hidden}.meter span{display:block;height:100%;background:var(--signal)}.meter.ink span{background:var(--paper)}
.grid{display:grid;grid-template-columns:1fr 1.15fr;gap:16px}
.card{border:1px solid var(--rl);border-radius:16px;padding:18px 20px 20px;min-width:0}
.card h2{font:400 11px "Geist Mono",ui-monospace,monospace;letter-spacing:.05em;text-transform:uppercase;margin:0;color:var(--paper)}
.card-head{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px}
.legend{display:inline-flex;align-items:center;gap:6px;color:var(--rm)}.lg{width:9px;height:9px;border-radius:2px;display:inline-block}
table{width:100%;border-collapse:collapse}
.bars tr{display:grid;grid-template-columns:30% 1fr;column-gap:12px;row-gap:5px;padding:10px 0;border-top:1px solid var(--rl)}
.bars tr:first-child{border-top:0}.bars th{grid-row:1/span 2;align-self:center;text-align:left;font-weight:400;color:var(--soft);font-size:13px}
.bars td{display:flex;align-items:center;gap:8px;padding:0}.bars b{font:400 11px "Geist Mono",monospace;color:var(--soft)}
.b{display:block;height:7px;border-radius:4px}
ul{list-style:none;margin:0;padding:0}
.findings li{display:flex;flex-direction:column;gap:6px;padding:12px 0;border-top:1px solid var(--rl)}.findings li:first-child{border-top:0;padding-top:0}
.findings p{margin:0;font-size:14px;color:#dedbd3}.findings .ev{font-size:10.5px;color:var(--rm)}
.tag{align-self:flex-start;font:400 10px "Geist Mono",monospace;letter-spacing:.05em;text-transform:uppercase;padding:3px 8px;border-radius:999px;border:1px solid var(--rl);color:var(--soft)}
.tag.hot{border-color:rgba(255,74,28,.6);color:var(--signal)}
.recs th,.recs td{text-align:left;padding:12px 10px 12px 0;border-top:1px solid var(--rl);font-size:14px;vertical-align:top}
.recs thead th{border-top:0;color:var(--rm);font:400 10.5px "Geist Mono",monospace;letter-spacing:.05em;text-transform:uppercase}
.recs .m{font:400 11px "Geist Mono",monospace;text-transform:uppercase;letter-spacing:.04em}.recs .hi{color:var(--signal)}
.recs .ev{display:block;margin-top:4px;font-size:12px;color:var(--rm)}
.prio{display:inline-grid;place-items:center;width:34px;height:22px;border-radius:6px;font:400 11px "Geist Mono",monospace;border:1px solid var(--rl);color:var(--soft)}
.prio.P1{background:var(--signal);border-color:var(--signal);color:var(--ink)}.prio.P2{border-color:var(--paper);color:var(--paper)}
.rows li{display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-top:1px solid var(--rl);font-size:14px;color:#dedbd3}.rows li:first-child{border-top:0}
.rows .m{font:400 11px "Geist Mono",monospace;color:var(--soft);white-space:nowrap}
.rows li.chk{justify-content:flex-start;gap:10px;align-items:baseline}.chk .s{font:400 10px "Geist Mono",monospace;text-transform:uppercase;padding:2px 7px;border-radius:999px;border:1px solid var(--rl);flex:none}
.chk .fail{color:var(--signal);border-color:rgba(255,74,28,.6)}.chk .warn{color:var(--paper)}
.limits{margin-top:24px;font-size:13px;color:var(--muted);max-width:80ch}
.foot{margin-top:28px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
a{color:inherit}
@media(max-width:1000px){.kpis{grid-template-columns:repeat(3,1fr)}.grid{grid-template-columns:1fr}}
@media(max-width:620px){.kpis{grid-template-columns:1fr 1fr}.kpis .kpi:first-child{grid-column:1/-1}.recs .hide{display:none}.wrap{padding:24px 12px 48px}}
"""

LOGO = '<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M27.5 12.5A12 12 0 1 1 21 5.2"/></svg>'


def e(x):
    return escape(str(x if x is not None else ""))


def kpi(label, n, unit="", sub="", meter=None, you=False, ink=False):
    m = f'<div class="meter{" ink" if ink else ""}" aria-hidden="true"><span style="width:{min(100, meter)}%"></span></div>' if meter is not None else ""
    return (f'<div class="kpi{" you" if you else ""}"><p class="mono muted">{e(label)}</p>'
            f'<p class="kpi-n">{e(n)}<small>{e(unit)}</small></p>{m}<p class="kpi-s">{e(sub)}</p></div>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audit", type=Path)
    a = ap.parse_args()
    res = load_json(a.audit / "results.json")
    brand = load_json(a.audit / "brand.json")
    fnd = load_json(a.audit / "findings.json", {})
    site = load_json(a.audit / "site-check.json", {})
    s = res.get("summary") or fail("results.json has no summary; run score.py first")

    you, top = s["brand"], s["top_competitor"]
    yb = s["brands"][you]
    tb = s["brands"].get(top, {"named": 0, "rate": 0})
    n = s["answers"]
    acc = fnd.get("accuracy") or {}
    mode = fnd.get("mode", "full")
    comps = " · ".join(c["name"] if isinstance(c, dict) else c for c in brand.get("competitors", []))

    verdict = e(fnd["verdict"]) if fnd.get("verdict") else (
        f"Across {n} AI answers, {e(top)} was named in {tb['named']} and {e(you)} in {yb['named']}."
        if top else f"{e(you)} was named in {yb['named']} of {n} AI answers.")

    kpis = "".join([
        kpi("Prompts tested", s["prompts"], sub="Discovery, comparison, trust and how-to"),
        kpi("AI platforms", len(s["engines"]), sub=", ".join(engine_label(x) for x in s["engines"])),
        kpi("Brand visibility", round(yb["rate"]), "%", f"Named in {yb['named']} of {n} answers", yb["rate"], you=True),
        kpi("Top competitor visibility", round(tb["rate"]), "%", f"{top}, named in {tb['named']} of {n}" if top else "No competitors tracked", tb["rate"], ink=True),
        kpi("Positioning accuracy", acc.get("score", "–"), f"/{acc['of']}" if acc.get("of") else "",
            acc.get("note", "Branded answers without a material error") if acc else "Not assessed yet"),
    ])

    bars = "".join(
        f'<tr><th scope="row">{e(engine_label(eng))}</th>'
        f'<td><span class="b" style="width:{v["you"] * .86}%;background:var(--signal)"></span><b>{v["you"]:g}%</b></td>'
        f'<td><span class="b" style="width:{v["top_competitor"] * .86}%;background:var(--paper);opacity:.85"></span><b>{v["top_competitor"]:g}%</b></td></tr>'
        for eng, v in s["by_engine"].items())

    findings = fnd.get("findings", [])
    flist = "".join(
        f'<li><span class="tag{" hot" if TAGS.get(f.get("tag"), ("", False))[1] else ""}">{e(TAGS.get(f.get("tag"), (f.get("tag", "Finding"),))[0])}</span>'
        f'<p>{"<q>" + e(f["title"]) + "</q> " if f.get("title") else ""}{e(f.get("detail", ""))}</p>'
        + (f'<span class="ev mono">{e(f["evidence"])}</span>' if f.get("evidence") else "") + "</li>"
        for f in findings) or '<li><p class="muted">Add findings to findings.json (Step 7).</p></li>'

    recs = sorted(fnd.get("recommendations", []), key=lambda r: ORDER.get(r.get("priority"), 9))
    rrows = "".join(
        f'<tr><td><span class="prio {e(r.get("priority", ""))}">{e(r.get("priority", "–"))}</span></td>'
        f'<td>{e(r.get("action", ""))}' + (f'<span class="ev">{e(r["evidence"])}</span>' if r.get("evidence") else "") + "</td>"
        f'<td class="m muted hide">{e(r.get("area", ""))}</td><td class="m hide">{e(r.get("effort", ""))}</td>'
        f'<td class="m{" hi" if str(r.get("impact", "")).lower() == "high" else ""}">{e(r.get("impact", ""))}</td></tr>'
        for r in recs) or '<tr><td colspan="5" class="muted">Add recommendations to findings.json (Step 7).</td></tr>'

    srcs = s.get("top_domains_on_lost") or s.get("top_domains") or []
    src_list = "".join(f'<li><span>{e(d)}</span><span class="m">{c} answer{"s" if c != 1 else ""}</span></li>' for d, c in srcs[:8]) or '<li class="muted">No citations recorded.</li>'
    prompts = {p["id"]: p for p in s.get("by_prompt", [])}
    grabs = "".join(f'<li><span>{e(prompts[p]["text"])}</span><span class="m">{e(p)}</span></li>' for p in s.get("up_for_grabs", [])[:8] if p in prompts)
    checks = [c for c in site.get("checks", []) if c.get("status") in ("fail", "warn")]
    chk = "".join(f'<li class="chk"><span class="s {e(c["status"])}">{e(c["status"])}</span><span>{e(c["message"])}</span></li>' for c in checks[:10])

    sources_card = (f'<section class="card"><div class="card-head"><h2 class="mono">Sources cited where you lost</h2></div><ul class="rows">{src_list}</ul></section>')
    side_card = (f'<section class="card"><div class="card-head"><h2 class="mono">Site checks</h2><span class="mono muted">{e(site.get("site", ""))}</span></div><ul class="rows">{chk or "<li>No failures or warnings.</li>"}</ul></section>'
                 if site else f'<section class="card"><div class="card-head"><h2 class="mono">Up for grabs</h2><span class="mono muted">No tracked brand named</span></div><ul class="rows">{grabs or "<li>None.</li>"}</ul></section>')

    flag = "Quick mode · directional only" if mode == "quick" else f"AI visibility audit · {e(res.get('date', ''))}"
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI visibility audit: {e(you)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@300;400;500&family=Geist+Mono&family=Instrument+Serif:ital@1&display=swap" rel="stylesheet">
<style>{CSS}</style></head>
<body><main class="wrap">
<div class="top"><span class="brandmark">{LOGO}Mantra Audit</span><span class="mono muted">{e(res.get('date', ''))}</span></div>
<h1>Where AI <em>names</em> {e(you)}.</h1>
<p class="verdict">{verdict}</p>
<article class="report" aria-label="Audit results">
  <p class="flag mono"><span class="dot"></span> {flag}</p>
  <header class="bar-head">
    <div><p class="mono muted" style="margin:0">AI visibility audit</p><p class="title">{e(brand.get('domain', you))}</p></div>
    <dl class="mono"><div><dt>Category</dt><dd>{e(brand.get('category', brand.get('sector', '')))}</dd></div><div><dt>Competitors</dt><dd>{e(comps)}</dd></div></dl>
  </header>
  <div class="kpis">{kpis}</div>
  <div class="grid">
    <section class="card"><div class="card-head"><h2 class="mono">Share of answers naming you</h2>
      <p class="legend mono"><span class="lg" style="background:var(--signal)"></span>You <span class="lg" style="background:var(--paper);margin-left:8px"></span>{e(top or 'Top competitor')}</p></div>
      <table class="bars"><caption class="mono muted" style="text-align:left;caption-side:bottom;padding-top:8px">By platform, % of {n} answers</caption><tbody>{bars}</tbody></table></section>
    <section class="card"><div class="card-head"><h2 class="mono">Key findings</h2><span class="mono muted">{len(findings)} findings</span></div><ul class="findings">{flist}</ul></section>
  </div>
  <section class="card"><div class="card-head"><h2 class="mono">Prioritised recommendations</h2><span class="mono muted">Ranked by impact and effort</span></div>
    <table class="recs"><thead><tr><th>Priority</th><th>Action</th><th class="hide">Area</th><th class="hide">Effort</th><th>Impact</th></tr></thead><tbody>{rrows}</tbody></table></section>
  <div class="grid">{sources_card}{side_card}</div>
</article>
<p class="limits">Limits: {n} answers from {len(s['engines'])} platforms, collected on {e(res.get('date', ''))}. AI answers vary between runs and by country and account; treat differences of one or two answers as noise. Rates exclude branded prompts. Average position when named: {s.get('avg_position') or '–'}. Own site cited in {s.get('own_cited_rate', 0)}% of answers.</p>
<div class="foot mono muted"><span>Generated with Mantra Audit, open source (MIT)</span><a href="https://www.mantrastudio.tech/audit">mantrastudio.tech</a></div>
</main></body></html>
"""
    out = a.audit / "report.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
