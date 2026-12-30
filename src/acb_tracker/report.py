"""Warm editorial SVG HTML report generator for Canadian ACB & Superficial Loss Tracker."""

from __future__ import annotations

from typing import Any, Dict

SHELL = '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8" />\n<meta name="viewport" content="width=device-width, initial-scale=1.0" />\n<title>{title}</title>\n<style>\n  :root {{\n    --bg: #fbf7f0;\n    --card: #fffdf8;\n    --ink: #241f1a;\n    --muted: #6c6258;\n    --accent: #b85d2b;\n    --accent2: #2d6a4f;\n    --border: #e6dccf;\n  }}\n  * {{ box-sizing: border-box; }}\n  body {{\n    margin: 0; padding: 32px 18px;\n    background: var(--bg); color: var(--ink);\n    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Georgia, serif;\n    line-height: 1.6;\n  }}\n  .wrap {{ max-width: 980px; margin: 0 auto; }}\n  header {{ border-bottom: 2px solid var(--border); padding-bottom: 18px; margin-bottom: 24px; }}\n  .eyebrow {{ text-transform: uppercase; letter-spacing: 0.12em; font-size: 12px; color: var(--accent); font-weight: 700; }}\n  h1 {{ margin: 6px 0 8px; font-size: 30px; }}\n  .sub {{ color: var(--muted); margin: 0; font-size: 15px; }}\n  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 14px; margin: 22px 0; }}\n  .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; }}\n  .kpi .lbl {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }}\n  .kpi .val {{ font-size: 24px; font-weight: 700; margin-top: 4px; color: var(--ink); }}\n  .kpi .note {{ font-size: 12px; color: var(--accent2); margin-top: 2px; }}\n  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 22px; margin-bottom: 20px; }}\n  h2 {{ margin: 0 0 12px; font-size: 19px; color: var(--accent); }}\n  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}\n  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); }}\n  th {{ color: var(--muted); font-size: 12px; text-transform: uppercase; }}\n  .memo {{ white-space: pre-wrap; background: #f6efe4; padding: 16px; border-left: 4px solid var(--accent); border-radius: 8px; font-size: 14px; }}\n  footer {{ text-align: center; color: var(--muted); font-size: 12px; margin-top: 28px; }}\n</style>\n</head>\n<body>\n<div class="wrap">\n  <header>\n    <div class="eyebrow">{eyebrow}</div>\n    <h1>{title}</h1>\n    <p class="sub">{subtitle}</p>\n  </header>\n  <section class="kpis">{kpi_html}</section>\n  {body_html}\n  <footer>Generated with zero-dependency Python · Kai Teng (TurkeyKai) Quantitative &amp; Actuarial Portfolio</footer>\n</div>\n</body>\n</html>\n'


def build_gains_svg(dispositions: list[dict]) -> str:
    w, h = 860, 220
    pad_l, pad_b = 58, 38
    vals = [d["allowable_gain_loss_cad"] for d in dispositions] or [0.0]
    max_abs = max(abs(v) for v in vals) or 1.0
    mid_y = (h - pad_b) / 2.0 + 10
    bw = (w - pad_l - 24) / max(1, len(dispositions))
    parts = [f'<line x1="{pad_l}" y1="{mid_y:.1f}" x2="{w-18}" y2="{mid_y:.1f}" stroke="#cbbba7" stroke-width="1.5"/>']
    for i, d in enumerate(dispositions):
        v = d["allowable_gain_loss_cad"]
        bh = (abs(v) / max_abs) * 72.0
        x = pad_l + i * bw + 14
        y = mid_y - bh if v >= 0 else mid_y
        col = "#2d6a4f" if v >= 0 else "#c04b2d"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(18.0, bw-28):.1f}" height="{max(3.0, bh):.1f}" rx="5" fill="{col}"/>')
        lbl_y = y - 6 if v >= 0 else y + bh + 13
        parts.append(f'<text x="{x+max(18.0,bw-28)/2:.1f}" y="{lbl_y:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="{col}">${v:,.0f}</text>')
        parts.append(f'<text x="{x+max(18.0,bw-28)/2:.1f}" y="{h-12}" text-anchor="middle" font-size="11" fill="#6c6258">{d["ticker"]} ({d["date"][5:]})</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%" style="background:#f9f4eb;border-radius:10px">' + "".join(parts) + "</svg>"


def render_html_report(res: Dict[str, Any], ai_memo: Dict[str, Any]) -> str:
    kpis = [
        ("Net Capital Gain", f"C${res['total_net_capital_gain_cad']:,.2f}", "After CRA superficial loss add-back"),
        ("Schedule 3 Taxable", f"C${res['taxable_capital_gain_schedule3_cad']:,.2f}", f"{res['inclusion_rate']*100:.0f}% CRA inclusion rate"),
        ("Denied Superficial Loss", f"C${res['total_superficial_denied_cad']:,.2f}", f"{len(res['superficial_loss_events'])} 61-day violation(s)"),
        ("Total Proceeds", f"C${res['total_proceeds_cad']:,.2f}", f"{len(res['dispositions'])} realized dispositions"),
    ]
    kpi_html = "".join(
        f'<div class="kpi"><div class="lbl">{a}</div><div class="val">{b}</div><div class="note">{c}</div></div>'
        for a, b, c in kpis
    )
    rows = "".join(
        f"<tr><td>{d['date']}</td><td><b>{d['ticker']}</b></td><td>{d['shares_sold']}</td><td>C${d['proceeds_cad']:,.2f}</td><td>C${d['acb_cad']:,.2f}</td><td>C${d['superficial_denied_cad']:,.2f}</td><td><b>C${d['allowable_gain_loss_cad']:,.2f}</b></td></tr>"
        for d in res["dispositions"]
    )
    body = f"""
  <div class="card">
    <h2>Realized Capital Gains &amp; Losses by Disposition (CAD)</h2>
    {build_gains_svg(res["dispositions"])}
  </div>
  <div class="card">
    <h2>CRA Schedule 3 Disposition Ledger</h2>
    <table>
      <tr><th>Date</th><th>Ticker</th><th>Shares</th><th>Proceeds</th><th>Disposed ACB</th><th>Denied SF Loss</th><th>Net Gain/Loss</th></tr>
      {rows}
    </table>
  </div>
  <div class="card">
    <h2>Local LM Studio Canadian Tax-Loss Harvesting Review ({ai_memo['mode']})</h2>
    <div class="memo">{ai_memo['commentary']}</div>
  </div>
"""
    return SHELL.format(
        eyebrow="Canadian Investor Tax · CRA Adjusted Cost Base &amp; 61-Day Superficial Loss",
        title="Canadian ACB &amp; Schedule 3 Tax Report",
        subtitle="Weighted-average CAD cost tracking across BUY/SELL/DRIP/ROC events with automatic CRA superficial loss add-back.",
        kpi_html=kpi_html,
        body_html=body,
    )
