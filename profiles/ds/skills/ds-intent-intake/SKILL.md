---
name: ds-intent-intake
description: Launch Round 0 outcome-first CRISP-DM and data pipeline discovery in Lavish Editor for ds repositories. Use at the start of W2 grilling or whenever the user submits an initial analytics, ML, or data pipeline goal in terminal.
license: MIT
---

# Data Science Domain Intake (Round 0 - Outcome First)

When the user supplies an initial data/analytics/ML goal or invokes `/grill-me` in a `ds` repository, do NOT ask about Polars syntax, SQL dialects, or hyperparameters yet.
Immediately generate `.lavish/w2-grilling.html` following `lavish-workflow`, validate it with `lavish-lint --mode grilling`, open it in Lavish Editor, and start `lavish-axi poll`.

## Mandatory Round 0 Frontier Questions (Selectable Options at `#grilling-frontier`)

Frame 3-4 concise outcome-first questions with concrete selectable options (1 **Recommended** choice each):
1. **Decision or Research Objective:** What concrete decision, prediction, or insight must this analysis answer?
2. **Success Metric & Error Trade-off:** What outcome metric defines success, and which error hurts more (false positives vs missed cases)?
3. **Data Reality & Temporal Cutoff:** What data sources exist, what quality/missingness constraints apply, and what temporal cutoff prevents data leakage?
4. **Target Deliverable & Compute Ceiling:** What final artifact is needed (report, parquet dataset, scored table, model) and how urgently?

Once Round 0 is settled, refine the Middle Zone into a visual CRISP-DM pipeline SVG (ingest -> streaming transform -> anti-leakage validation -> semantic lineage card -> output) with compute budget bounds (`4G` RAM / DuckDB `4GB`), and advance `#grilling-frontier` until `Frontier = 0`.
