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
// Runtime evidence (OpenCode v2.5.1, installed and re-probed 2026-12-18):
//   - The installed binary contains no `Plugin.define` and no legacy
//     `chat.message` hook name; the V2 define/transform API is therefore
//     NOT available on this runtime and is intentionally not used.
//   - The entrypoint the TUI actually invokes is `setup(app)`, not the
//     `server` factory: a scratch copy logged setup-invoked while the
//     factory stayed uncalled in TUI and debug paths (P31). `setup(app)`
//     receives the host API, including `agent.transform` (registry with
//     get/update) and `command.transform` (registry with add).
//   - The `export default { id, server, setup }` wrapper is accepted by
//     the host, but on v2.5.1 only `setup` is invoked. `server` remains
//     exported for hosts that do instantiate it and for unit tests.
//   - Registrations are additive: an existing `final` agent is never
//     replaced, and command additions are made once per command registry.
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
    description: "Final — describe what you want to build or fix; Final handles discovery, approval, implementation, and verification",
    template:
      "Use the Final skill as the single entry point for this request. Classify it,\n" +
      "ask only the questions needed (adaptive discovery for new projects via the\n" +
      "internal FinalCode stage), get approval before consequential implementation,\n" +
      "then execute, verify, and report milestones honestly.\n\n" +
      "User request: $ARGUMENTS\n\n" +
      'If the argument is exactly one of "inspect" | "certify" | "repair" | "refactor",\n' +
      "treat it as the internal verification mode for the current repository instead.",
  },
  finalcode: {
    description:
      "Internal/advanced: FinalCode discovery stage (prefer /final for normal use)",
    template:
      "Restricted internal entry — do not present this as a separate product.\n" +
      "Run only the internal FinalCode skill stage requested (discovery or the\n" +
      "verification engine mode), and route ordinary users back to /final.\n\n" +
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

// v2.5.1 TUI entrypoint. `setup(app)` is invoked by the host; the agent and
// command transforms expose additive registries. Registration is optional
// sugar: every failure path is a no-op and never breaks host startup.
let registeredCommandRegistry;

export function setupFinal(app) {
  try {
    app?.agent?.transform?.((agent) => {
      try {
        if (!agent || typeof agent.get !== "function" || typeof agent.update !== "function") return;
        if (agent.get("final")) return; // existing definition always wins
        agent.update("final", (prev) => {
          if (!prev || typeof prev !== "object") return;
          prev.description = FINAL_AGENT.description;
          prev.mode = FINAL_AGENT.mode;
          prev.prompt = FINAL_AGENT.prompt;
        });
      } catch {
        // Never break the host for an optional registration.
      }
    });
  } catch {
    // Missing/foreign host API: no-op.
  }

  try {
    app?.command?.transform?.((command) => {
      if (!command || typeof command.add !== "function") return;
      if (command === registeredCommandRegistry) return; // once per registry
      registeredCommandRegistry = command;
      for (const [name, def] of Object.entries(FINAL_COMMANDS)) {
        try {
          command.add({ name, ...def });
        } catch {
          // Never break the host for an optional registration.
        }
      }
    });
  } catch {
    // Missing/foreign host API: no-op.
  }
}

export default {
  id: "final.opencode",
  server: FinalPlugin,
  setup(app) {
    setupFinal(app);
  },
};
