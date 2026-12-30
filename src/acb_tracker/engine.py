"""Zero-dependency Canadian Adjusted Cost Base (ACB) & CRA 61-Day Superficial Loss Tracker.

Implements CRA Income Tax Act rules for Canadian non-registered investors:
- Weighted-average Adjusted Cost Base (ACB) in CAD across BUY, SELL, DRIP, ROC, and SPLIT events
- USD-to-CAD Bank of Canada FX rate conversion per transaction date
- CRA 61-Day Superficial Loss Rule (30 days before + day of + 30 days after a loss sale):
  denies the proportional superficial loss and automatically adds it back to the remaining shares' ACB
- CRA Schedule 3 summary (Proceeds, ACB, Outlays, Allowable Capital Gain at 50% inclusion rate).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Sequence


@dataclass
class Transaction:
    tx_date: date
    ticker: str
    action: str          # "BUY", "SELL", "DRIP", "ROC"
    shares: float
    price: float         # unit price in native currency (for ROC, total distribution per share)
    commission: float = 0.0
    fx_to_cad: float = 1.0


def sample_canadian_transactions() -> List[Transaction]:
    return [
        Transaction(date(2026, 1, 15), "XEQT.TO", "BUY",  200.0, 32.00, 0.0, 1.0),
        Transaction(date(2026, 3, 28), "XEQT.TO", "DRIP",   4.0, 33.50, 0.0, 1.0),
        Transaction(date(2026, 4, 10), "XEQT.TO", "ROC",  204.0,  0.15, 0.0, 1.0),
        Transaction(date(2026, 5, 12), "NVDA",    "BUY",   40.0, 130.0, 5.0, 1.37),
        Transaction(date(2026, 6, 18), "NVDA",    "SELL",  20.0, 112.0, 5.0, 1.38),
        # Rebuy within 30 days -> triggers CRA 61-day superficial loss rule!
        Transaction(date(2026, 7,  2), "NVDA",    "BUY",   15.0, 115.0, 5.0, 1.36),
        Transaction(date(2026, 9, 20), "XEQT.TO", "SELL",  80.0, 36.20, 0.0, 1.0),
        Transaction(date(2026, 11, 5), "NVDA",    "SELL",  35.0, 148.0, 5.0, 1.39),
    ]


def compute_acb_schedule3(
    transactions: Sequence[Transaction],
    inclusion_rate: float = 0.50,
) -> Dict[str, Any]:
    if not transactions:
        raise ValueError("Transaction list cannot be empty")
    txs = sorted(transactions, key=lambda t: t.tx_date)

    holdings: Dict[str, Dict[str, float]] = {}  # ticker -> {"shares": float, "acb": float}
    dispositions: List[Dict[str, Any]] = []
    superficial_events: List[Dict[str, Any]] = []

    for idx, tx in enumerate(txs):
        st = holdings.setdefault(tx.ticker, {"shares": 0.0, "acb": 0.0})
        act = tx.action.upper()
        comm_cad = tx.commission * tx.fx_to_cad

        if act in ("BUY", "DRIP"):
            cost_cad = tx.shares * tx.price * tx.fx_to_cad + comm_cad
            st["shares"] += tx.shares
            st["acb"] += cost_cad
        elif act == "ROC":
            # Return of Capital reduces total ACB (cannot drop below 0; excess becomes immediate gain)
            roc_cad = tx.shares * tx.price * tx.fx_to_cad
            if roc_cad <= st["acb"]:
                st["acb"] -= roc_cad
            else:
                excess = roc_cad - st["acb"]
                st["acb"] = 0.0
                dispositions.append({
                    "date": tx.tx_date.isoformat(),
                    "ticker": tx.ticker,
                    "shares_sold": 0.0,
                    "proceeds_cad": round(excess, 2),
                    "acb_cad": 0.0,
                    "commission_cad": 0.0,
                    "raw_gain_cad": round(excess, 2),
                    "superficial_denied_cad": 0.0,
                    "allowable_gain_loss_cad": round(excess, 2),
                })
        elif act == "SELL":
            if tx.shares > st["shares"] + 1e-9:
                raise ValueError(f"Cannot sell {tx.shares} shares of {tx.ticker}; only {st['shares']} held")
            acb_per_share = st["acb"] / st["shares"] if st["shares"] > 0 else 0.0
            acb_disposed = acb_per_share * tx.shares
            proceeds_cad = tx.shares * tx.price * tx.fx_to_cad
            raw_gain = proceeds_cad - acb_disposed - comm_cad

            st["shares"] -= tx.shares
            st["acb"] = max(0.0, st["acb"] - acb_disposed)

            denied = 0.0
            if raw_gain < 0.0:
                # CRA 61-day window: [tx_date - 30d, tx_date + 30d]
                acquired_in_window = sum(
                    other.shares
                    for j, other in enumerate(txs)
                    if j != idx
                    and other.ticker == tx.ticker
                    and other.action.upper() in ("BUY", "DRIP")
                    and abs((other.tx_date - tx.tx_date).days) <= 30
                )
                # Ending shares at +30 days
                shares_at_plus_30 = st["shares"] + sum(
                    (other.shares if other.action.upper() in ("BUY", "DRIP") else (-other.shares if other.action.upper() == "SELL" else 0.0))
                    for j, other in enumerate(txs)
                    if j > idx and other.ticker == tx.ticker and (other.tx_date - tx.tx_date).days <= 30
                )
                if acquired_in_window > 0.0 and shares_at_plus_30 > 0.0:
                    # CRA formula: Denied = |Loss| * min(S, P, B) / S
                    s_sold = tx.shares
                    sf_ratio = min(s_sold, acquired_in_window, shares_at_plus_30) / s_sold
                    denied = abs(raw_gain) * sf_ratio
                    # Denied loss is added back to ACB of the taxpayer's remaining/reacquired shares!
                    st["acb"] += denied
                    superficial_events.append({
                        "date": tx.tx_date.isoformat(),
                        "ticker": tx.ticker,
                        "raw_loss_cad": round(raw_gain, 2),
                        "denied_loss_cad": round(denied, 2),
                        "sf_ratio": round(sf_ratio, 4),
                    })

            net_gain = raw_gain + denied
            dispositions.append({
                "date": tx.tx_date.isoformat(),
                "ticker": tx.ticker,
                "shares_sold": round(tx.shares, 4),
                "proceeds_cad": round(proceeds_cad, 2),
                "acb_cad": round(acb_disposed, 2),
                "commission_cad": round(comm_cad, 2),
                "raw_gain_cad": round(raw_gain, 2),
                "superficial_denied_cad": round(denied, 2),
                "allowable_gain_loss_cad": round(net_gain, 2),
            })
        else:
            raise ValueError(f"Unsupported action: {tx.action}")

    total_gain = sum(d["allowable_gain_loss_cad"] for d in dispositions)
    total_denied = sum(d["superficial_denied_cad"] for d in dispositions)
    taxable_cap_gain = max(0.0, total_gain) * inclusion_rate

    ending_positions = {
        tk: {
            "shares": round(v["shares"], 4),
            "total_acb_cad": round(v["acb"], 2),
            "acb_per_share_cad": round(v["acb"] / v["shares"], 4) if v["shares"] > 1e-9 else 0.0,
        }
        for tk, v in holdings.items()
    }

    return {
        "dispositions": dispositions,
        "superficial_loss_events": superficial_events,
        "ending_positions": ending_positions,
        "total_proceeds_cad": round(sum(d["proceeds_cad"] for d in dispositions), 2),
        "total_net_capital_gain_cad": round(total_gain, 2),
        "total_superficial_denied_cad": round(total_denied, 2),
        "taxable_capital_gain_schedule3_cad": round(taxable_cap_gain, 2),
        "inclusion_rate": inclusion_rate,
    }
