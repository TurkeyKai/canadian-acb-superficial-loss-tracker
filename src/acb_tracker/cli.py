"""CLI entrypoint for Canadian ACB & Superficial Loss Tracker."""

from __future__ import annotations

import argparse
import os
from acb_tracker.engine import compute_acb_schedule3, sample_canadian_transactions
from acb_tracker.lm_studio import DEFAULT_LM_STUDIO_URL, DEFAULT_MODEL, query_lm_studio
from acb_tracker.report import render_html_report


def build_offline_memo(res: dict) -> str:
    return (
        f"[Deterministic CRA Schedule 3 Tax Review]\n"
        f"1. Total net capital gain is C${res['total_net_capital_gain_cad']:,.2f} -> CRA Schedule 3 taxable capital gain "
        f"(at {res['inclusion_rate']*100:.0f}% inclusion) = C${res['taxable_capital_gain_schedule3_cad']:,.2f}.\n"
        f"2. Detected {len(res['superficial_loss_events'])} superficial-loss event(s) totaling C${res['total_superficial_denied_cad']:,.2f}; "
        f"denied losses were automatically added back to the remaining shares' ACB.\n"
        f"3. Tax-Loss Harvesting Tip: Wait at least 31 calendar days before repurchasing identical securities (including across TFSA/RRSP/spousal accounts)."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Canadian ACB & CRA 61-Day Superficial Loss Tracker")
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", default=DEFAULT_LM_STUDIO_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--out-html", default="docs/sample_report.html")
    args = parser.parse_args()

    res = compute_acb_schedule3(sample_canadian_transactions())
    fallback = build_offline_memo(res)
    if args.lm_studio:
        ai_memo = query_lm_studio(
            system_prompt="You are a Canadian CPA reviewing a non-registered investor's CRA Schedule 3 ACB and superficial loss ledger.",
            user_prompt=f"Give 3 concise CRA compliance and tax-loss harvesting takeaways for this ledger: {res}",
            fallback_text=fallback,
            base_url=args.lm_studio_url,
            model=args.model,
        )
    else:
        ai_memo = {"mode": "offline_deterministic", "commentary": fallback}

    os.makedirs(os.path.dirname(args.out_html) or ".", exist_ok=True)
    with open(args.out_html, "w", encoding="utf-8") as f:
        f.write(render_html_report(res, ai_memo))
    print(f"ACB Schedule 3 complete: NetGain=C${res['total_net_capital_gain_cad']:,.2f}, DeniedSF=C${res['total_superficial_denied_cad']:,.2f}")


if __name__ == "__main__":
    main()
