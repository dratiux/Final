// Final plugin for OpenCode (P25 modernization).
//
// Thin registration plugin: it exposes the Final command/agent surface
// when (and only when) those registrations are missing, and contains no
// capability logic. Final remains the parent ecosystem router; FinalCode
// remains the coding/artifact capability and verdict authority. This
// plugin grants no verdict, approval, or certification authority of any
// kind, never touches Security Proof or the protected TCB, and its
// absence never disables any capability (repo-local `.opencode/` files
// and standalone Skills remain the primary, verified path).
//
// Runtime evidence (OpenCode v2.5.1, installed 2026-12-18):
//   - The installed binary contains no `Plugin.define` and no legacy
//     `chat.message` hook name; the V2 define/transform API is therefore
//     NOT available on this runtime and is intentionally not used.
//   - The supported live shape on v2.5.1 is the server-plugin wrapper
//     `export default { id, server, setup }` (matching the installed
//     herdr.opencode plugin on this machine); the server factory returns
//     hooks, of which this plugin registers exactly one: `config`.
//   - Project plugin files are imported by the v2.5.1 server ("loading
//     plugin" log evidence in scratch configs). Live factory invocation
//     could not be triggered in the P25 sandbox environment (free-usage
//     limit blocks session execution; `run`/`serve`/`debug` paths import
//     but do not instantiate) — see plugin/README.md limitations. The
//     config-hook semantics are unit-tested with mock configs instead.
//
// Registration rules (deterministic, collision-safe, idempotent):
//   - Register agent `final` only if no `final` agent already exists in
//     the merged config (e.g. from repo-local `.opencode/agent/final.md`).
//   - Register commands `final` (`/final`) and `finalcode` (`/finalcode`)
//     only if absent; existing user/repo-local definitions always win.
//   - Repeated initialization is a no-op for anything already present.
//   - A malformed/absent config object is a no-op, never a startup error.

const FINAL_AGENT = {
  description:
    "Final parent agent — routes work to installed capabilities and presents their verdicts unchanged",
  mode: "primary",
  prompt:
    "You are Final, the parent routing agent. Follow `skills/final/SKILL.md`: " +
    "discover installed sibling capabilities by presence, route execution to " +
    "them through their own canonical sequences, preserve each capability's " +
    "verdict of record byte-for-byte, and emit the routing envelope. Never " +
    "reinterpret a capability verdict and never fabricate results for absent " +
    "capabilities.",
};

const FINAL_COMMANDS = {
  final: {
    description: "Route the current repository through Final (parent skill) to FinalCode",
    template:
      "Use the Final skill to route the current repository to FinalCode and present\n" +
      "its verdict unchanged.\n\n" +
      'If an argument is provided, use it as the routing mode:\n' +
      '- "inspect" → Inspect Mode\n' +
      '- "certify" → Certify Mode\n' +
      '- "repair" → Repair Mode\n' +
      '- "refactor" → Refactor Mode\n\n' +
      "Argument: $ARGUMENTS",
  },
  finalcode: {
    description: "Run FinalCode coding and artifact-development audit on the current repository",
    template:
      "Use the FinalCode skill to audit the current repository.\n\n" +
      "If no arguments are provided, run Inspect Mode (the default).\n\n" +
      "If an argument is provided, detect the mode:\n" +
      '- "inspect" → Run FinalCode in Inspect Mode\n' +
      '- "repair" → Run FinalCode in Repair Mode\n' +
      '- "refactor" → Run FinalCode in Refactor Mode\n' +
      '- "certify" → Run FinalCode in Certify Mode\n\n' +
      "Argument: $ARGUMENTS",
  },
};

function registerMissing(cfg) {
  if (!cfg || typeof cfg !== "object") return;
  if (!cfg.agent || typeof cfg.agent !== "object") cfg.agent = {};
  if (!cfg.agent.final) cfg.agent.final = { ...FINAL_AGENT };
  if (!cfg.command || typeof cfg.command !== "object") cfg.command = {};
  for (const [name, def] of Object.entries(FINAL_COMMANDS)) {
    if (!cfg.command[name]) cfg.command[name] = { ...def };
  }
}

export const FinalPlugin = async () => {
  return {
    config: async (cfg) => {
      try {
        registerMissing(cfg);
      } catch {
        // Registration is optional sugar: never break host startup.
      }
    },
  };
};

export default {
  id: "final.opencode",
  server: FinalPlugin,
  setup() {},
};
