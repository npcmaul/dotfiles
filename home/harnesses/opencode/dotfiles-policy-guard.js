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

  const res = spawnSync("python3", [guardPath, "--harness", "copilot", "--payload", payload], {
    // OpenCode hooks are synchronous. Passing the small hook envelope as an
    // argument avoids depending on pipe-EOF behavior in Node's spawnSync.
    // The guard still supports stdin for other native hook adapters.
    encoding: "utf-8",
    timeout: 4000,
  });

  // Some sandboxed Node runtimes report EPERM while still returning a complete
  // successful child result. A real spawn failure has no exit status.
  if (res.error && res.status === null) {
    throw new Error(`Policy guard failed to execute (${guardPath}): ${res.error.message}`);
  }

  const out = (res.stdout || "").trim();
  if (res.status !== 0) {
    const errDetail = (res.stderr || "").trim() || `exit code ${res.status}`;
    throw new Error(`Blocked by dotfiles policy guard (fail-closed): ${errDetail}`);
  }
  if (!out) {
    throw new Error(`Blocked by dotfiles policy guard (fail-closed): empty guard response (${guardPath})`);
  }

  let parsed;
  try {
    parsed = JSON.parse(out);
  } catch (err) {
    throw new Error(`Blocked by dotfiles policy guard (fail-closed): invalid JSON: ${err.message}`);
  }

  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new Error("Blocked by dotfiles policy guard (fail-closed): non-object JSON decision");
  }

  if (parsed.permissionDecision === "deny") {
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
