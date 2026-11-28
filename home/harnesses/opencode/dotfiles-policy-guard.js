// Managed by dotfiles Home Manager configuration (~/.config/opencode/plugins/dotfiles-policy-guard.js).
// Deterministic pre-tool safety gate bridging OpenCode 1 & 2 tool execution to shared policy guard.
import { spawnSync } from "node:child_process";
import os from "node:os";
import path from "node:path";

const GUARD_SCRIPT = path.join(
  os.homedir(),
  ".config",
  "agent-workflow",
  "guards",
  "agent_policy_guard.py",
);

export function evaluateToolCall(toolName, args, guardPath = GUARD_SCRIPT) {
  const payload = JSON.stringify({
    toolName: String(toolName || ""),
    toolArgs: args && typeof args === "object" ? args : {},
  });

  const res = spawnSync("python3", [guardPath, "--harness", "copilot"], {
    input: payload,
    encoding: "utf-8",
    timeout: 4000,
  });

  if (res.error) {
    throw new Error(`Policy guard failed to execute (${guardPath}): ${res.error.message}`);
  }

  const out = (res.stdout || "").trim();
  if (!out) return;

  let parsed;
  try {
    parsed = JSON.parse(out);
  } catch (err) {
    throw new Error(`Policy guard returned invalid JSON: ${err.message}`);
  }

  if (parsed && parsed.permissionDecision === "deny") {
    throw new Error(`Blocked by dotfiles policy guard: ${parsed.permissionDecisionReason || "denied"}`);
  }
}

export default {
  id: "dotfiles-policy-guard",
  async setup(ctx) {
    if (ctx?.tool?.hook) {
      await ctx.tool.hook("execute.before", async (event) => {
        evaluateToolCall(event?.tool, event?.input ?? event?.args);
      });
    }
  },
  async server() {
    return {
      "tool.execute.before": async (input, output) => {
        evaluateToolCall(input?.tool, output?.args ?? input?.args);
      },
    };
  },
};
