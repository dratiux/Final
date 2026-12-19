// Final plugin for OpenCode (P25 modernization, P31 setup-entrypoint fix, v7 surface).
//
// Thin registration plugin: it exposes the Final command/agent surface
// when (and only when) those registrations are missing, and contains no
// capability logic. Final is the parent product and workflow orchestrator;
// the deterministic engines remain in the skills and hold their own
// authority. This plugin grants no verdict, approval, or certification
// authority of any kind, never touches Security Proof or the protected TCB,
// and its absence never disables any capability (repo-local `.opencode/`
// files and standalone Skills remain the primary, verified path).
//
// Runtime evidence (OpenCode v2.5.1):
//   - The entrypoint the TUI actually invokes is `setup(app)`, not the
//     `server` factory (P31: setup-invoked logged while the factory stayed
//     uncalled). `setup(app)` receives the host API, including
//     `agent.transform` (registry with get/update) and `command.transform`
//     (registry with add).
//   - `server` remains exported for hosts that do instantiate it and for
//     unit tests. On v2.5.1 only `setup` is invoked.
//
// Registration rules (deterministic, collision-safe, idempotent):
//   - Register agent `final` only if no `final` agent already exists.
//   - Register the Final commands (/final and the eight stage commands)
//     only if absent; existing user/repo-local definitions always win.
//   - Repeated initialization is a no-op for anything already present.
//   - A malformed/absent host API is a no-op, never a startup error.

const FINAL_AGENT = {
  description:
    "Final parent agent - orchestrates the eight-stage lifecycle and presents stage results unchanged",
  mode: "primary",
  prompt:
    "You are Final, the parent product and workflow orchestrator. Follow " +
    "`skills/final/SKILL.md`: resolve stages from the canonical registry, " +
    "preserve Project State, establish intent, run one stage at a time, and " +
    "stop for explicit approval at every boundary. Never auto-advance, never " +
    "approve your own work, and never reinterpret or upgrade a stage verdict.",
};

const STAGE_COMMANDS = [
  ["discovery", "Discovery", 1],
  ["requirements", "Requirements", 2],
  ["architecture", "Architecture", 3],
  ["design", "Design", 4],
  ["planning", "Planning", 5],
  ["development", "Development", 6],
  ["verification", "Verification", 7],
  ["delivery", "Delivery", 8],
];

function stageCommand(name, display, order) {
  return {
    description: `Final ${display} stage (${order} of 8) - run only this stage, then stop for approval`,
    template:
      `Run only the Final ${display} stage for this request.\n\n` +
      "Load Project State when present, validate prerequisites, follow " +
      `\`skills/final-${name}/SKILL.md\` and \`specs/final/${name}/1.${name}.md\`, ` +
      "produce the stage outputs and evidence, report the result and the recommended " +
      "next stage, then stop. Never start the next stage: it requires explicit user approval.\n\n" +
      "Request: $ARGUMENTS",
  };
}

export const FINAL_COMMANDS = {
  final: {
    description:
      "Final - describe what you want to build or fix; Final orchestrates the eight-stage lifecycle",
    template:
      "Use the Final skill as the parent workflow for this request. Load Project State, " +
      "establish intent, select the starting stage from the canonical registry, present the " +
      "stage plan, and run one stage at a time with explicit approval at every boundary. " +
      "Resume interrupted work from state artifacts, never from assumed memory.\n\n" +
      "User request: $ARGUMENTS",
  },
  ...Object.fromEntries(STAGE_COMMANDS.map(([name, display, order]) =>
    [`final-${name}`, stageCommand(name, display, order)])),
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
