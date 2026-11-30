---
name: agent-intent-intake
description: Launch Round 0 outcome-first agent discovery in Lavish Editor for agent repositories. Use at the start of W2 grilling or whenever the user submits an initial AI agent or harness goal in terminal.
license: MIT
---

# AI Agent Domain Intake (Round 0 - Outcome First)

When the user supplies an initial agent/harness goal or invokes `/grill-me` in an `agent` repository, do NOT ask about SDKs, prompt syntax, or vector stores yet.
Immediately generate `.lavish/w2-grilling.html` following `lavish-workflow`, validate it with `lavish-lint --mode grilling`, open it in Lavish Editor, and start `lavish-axi poll`.

## Mandatory Round 0 Frontier Questions (Selectable Options at `#grilling-frontier`)

Frame 3-4 concise outcome-first questions with concrete selectable options (1 **Recommended** choice each):
1. **Mission & Autonomy Boundary:** Which decisions can the agent take autonomously vs require explicit human approval?
2. **Input & Deliverable Quality:** What inputs does the user provide, and what exact output proves the task succeeded?
3. **Unacceptable Failure Modes:** Which failure is most costly (hallucinated citations, missed contradictions, high latency, token burn)?
4. **Evaluation Bar:** How will the user verify reliable behavior across multi-turn or multi-agent runs?

Once Round 0 is settled, refine the Middle Zone into an inline SVG agent-loop diagram + AXI-compliant tool contract table (`axi-tool-design`) + 4-pattern eval matrix, and advance `#grilling-frontier` until `Frontier = 0`.
