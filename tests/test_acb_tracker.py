import io
import json
import unittest
from datetime import date
from unittest.mock import patch

from acb_tracker.engine import Transaction, compute_acb_schedule3, sample_canadian_transactions
from acb_tracker.lm_studio import query_lm_studio
from acb_tracker.report import render_html_report


class TestACBTracker(unittest.TestCase):
    def test_weighted_average_acb_and_capital_gain(self):
        txs = [
            Transaction(date(2026, 1, 10), "XEQT.TO", "BUY", 100, 30.0, 0.0, 1.0),
            Transaction(date(2026, 2, 10), "XEQT.TO", "BUY", 100, 34.0, 0.0, 1.0),
            Transaction(date(2026, 5, 10), "XEQT.TO", "SELL", 50, 40.0, 0.0, 1.0),
        ]
        res = compute_acb_schedule3(txs)
        # Avg ACB = $32/sh -> 50 sh sold @ $40 => $400 gain, $200 taxable
        self.assertAlmostEqual(res["total_net_capital_gain_cad"], 400.0, places=2)
        self.assertAlmostEqual(res["taxable_capital_gain_schedule3_cad"], 200.0, places=2)
        self.assertAlmostEqual(res["ending_positions"]["XEQT.TO"]["acb_per_share_cad"], 32.0, places=4)

    def test_superficial_loss_denied_and_added_back_to_acb(self):
        txs = [
            Transaction(date(2026, 1, 10), "SHOP.TO", "BUY", 100, 100.0, 0.0, 1.0),
            Transaction(date(2026, 3, 10), "SHOP.TO", "SELL", 100, 80.0, 0.0, 1.0),  # -$2000 raw loss
            Transaction(date(2026, 3, 25), "SHOP.TO", "BUY", 100, 82.0, 0.0, 1.0),   # rebuy in 15 days!
        ]
        res = compute_acb_schedule3(txs)
        self.assertAlmostEqual(res["total_superficial_denied_cad"], 2000.0, places=2)
        self.assertAlmostEqual(res["total_net_capital_gain_cad"], 0.0, places=2)
        # New ACB = $8200 + $2000 denied = $10,200 ($102/sh)
        self.assertAlmostEqual(res["ending_positions"]["SHOP.TO"]["total_acb_cad"], 10200.0, places=2)

    def test_rebuy_after_31_days_allows_loss(self):
        txs = [
            Transaction(date(2026, 1, 10), "SHOP.TO", "BUY", 100, 100.0, 0.0, 1.0),
            Transaction(date(2026, 3, 10), "SHOP.TO", "SELL", 100, 80.0, 0.0, 1.0),
            Transaction(date(2026, 4, 15), "SHOP.TO", "BUY", 100, 82.0, 0.0, 1.0),  # 36 days later!
        ]
        res = compute_acb_schedule3(txs)
        self.assertEqual(res["total_superficial_denied_cad"], 0.0)
        self.assertAlmostEqual(res["total_net_capital_gain_cad"], -2000.0, places=2)

    def test_return_of_capital_reduces_acb(self):
        txs = [
            Transaction(date(2026, 1, 1), "XRE.TO", "BUY", 100, 16.0, 0.0, 1.0),
            Transaction(date(2026, 6, 1), "XRE.TO", "ROC", 100, 0.50, 0.0, 1.0),
        ]
        res = compute_acb_schedule3(txs)
        self.assertAlmostEqual(res["ending_positions"]["XRE.TO"]["total_acb_cad"], 1550.0, places=2)

    def test_oversell_raises_value_error(self):
        with self.assertRaises(ValueError):
            compute_acb_schedule3([Transaction(date(2026, 1, 1), "ABC", "SELL", 10, 50.0)])

    def test_usd_fx_conversion_applied(self):
        txs = [
            Transaction(date(2026, 1, 1), "SPY", "BUY", 10, 500.0, 0.0, 1.35),
            Transaction(date(2026, 6, 1), "SPY", "SELL", 10, 500.0, 0.0, 1.40),
        ]
        res = compute_acb_schedule3(txs)
        # Pure FX gain: 5000 * (1.40 - 1.35) = C$250
        self.assertAlmostEqual(res["total_net_capital_gain_cad"], 250.0, places=2)

    def test_lm_studio_live_mocked_http(self):
        fake = {"model": "qwen2.5", "choices": [{"message": {"content": "Wait 31 days to avoid CRA superficial loss denial."}}]}
        class _Resp(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): pass
        with patch("urllib.request.urlopen", return_value=_Resp(json.dumps(fake).encode("utf-8"))):
            res = query_lm_studio("sys", "usr", "fallback")
        self.assertEqual(res["mode"], "lm_studio_live")
        self.assertIn("31 days", res["commentary"])

    def test_offline_fallback_and_html_report(self):
        with patch("urllib.request.urlopen", side_effect=OSError("offline")):
            ai = query_lm_studio("sys", "usr", "Offline CRA Schedule 3 brief")
        res = compute_acb_schedule3(sample_canadian_transactions())
        html = render_html_report(res, ai)
        self.assertIn("<svg", html)
        self.assertIn("Offline CRA Schedule 3 brief", html)


if __name__ == "__main__":
    unittest.main()
