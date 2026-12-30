# Canadian ACB & CRA 61-Day Superficial Loss Tracker (`canadian-acb-superficial-loss-tracker`)

> **Zero-dependency Python tax tool for Canadian non-registered investors**: tracks exact weighted-average **Adjusted Cost Base (ACB)** in CAD across `BUY`, `SELL`, `DRIP`, and `ROC` (Return of Capital) events with USD/CAD FX conversion, automatically enforces the **CRA 61-day Superficial Loss Rule** (denying & adding back superficial losses to remaining shares' ACB), produces **CRA Schedule 3** totals, and supports local **LM Studio (`http://localhost:1234/v1`)** tax-loss harvesting review.
>
> **加拿大非注册账户调整成本基础（ACB）与 CRA 61 天表面亏损自动追踪器**：精确核算加元加权平均成本（含 DRIP 股息再投资、ROC 资本返还与美元汇率换算）、自动识别 30 天前后买回触发的表面亏损并加回剩余持股成本，输出 CRA Schedule 3 应税资本利得汇总，支持本地 **LM Studio** 隐私报税复盘。

---

## Quick Start / 分步上手
```bash
PYTHONPATH=src python3 -m acb_tracker.cli --out-html docs/sample_report.html
# With local LM Studio CPA advisor:
PYTHONPATH=src python3 -m acb_tracker.cli --lm-studio --lm-studio-url http://localhost:1234/v1
# Run unit tests (8/8):
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
