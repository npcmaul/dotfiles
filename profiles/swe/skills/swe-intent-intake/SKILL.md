---
name: swe-intent-intake
description: Launch Round 0 outcome-first product discovery in Lavish Editor for swe repositories. Use at the start of W2 grilling or whenever the user submits an initial software idea in terminal.
license: MIT
---

# SWE Domain Intake (Round 0 - Outcome First)

When the user supplies an initial software idea or invokes `/grill-me` in a `swe` repository, do NOT ask about frameworks, databases, or code structure yet.
Immediately generate `.lavish/w2-grilling.html` following `lavish-workflow`, validate it with `lavish-lint --mode grilling`, open it in Lavish Editor, and start `lavish-axi poll`.

## Mandatory Round 0 Frontier Questions (Selectable Options at `#grilling-frontier`)

Frame 3-4 concise outcome-first questions with concrete selectable options (1 **Recommended** choice each):
1. **Core Problem & Pain Point:** What specific workflow bottleneck or failure hurts the user most today?
2. **Target User & Daily Flow:** Who uses this first, and what end-to-end journey should feel effortless?
3. **MVP Slice 1 Urgency:** Which single deliverable outcome must work first vs defer to later slices?
4. **Product Experience & Constraints:** Local/offline-first vs cloud-synced, speed expectations, and visual feel?

Once Round 0 is settled, refine the Middle Zone into a visual system architecture + user-flow SVG and advance `#grilling-frontier` to scope/UX trade-offs until `Frontier = 0`.
