// Final plugin for OpenCode: a thin registration plugin.
//
// It exposes the Final command/agent surface when (and only when) those
// registrations are missing, and contains no capability logic. Final is
// the parent workflow for the eight-stage project lifecycle; the stage
// skills under skills/ hold their own instructions. This plugin grants
// no verdict, approval, or certification authority of any kind, and its
// absence never disables any capability (repo-local `.opencode/`
// files and standalone Skills remain the primary, verified path).
//
// Registration rules (deterministic, collision-safe, idempotent):
//   - Register agent `final` only if no `final` agent already exists.
//   - Register the Final commands (/final and the eight stage commands)
//     only if absent; existing user/repo-local definitions always win.
//   - Repeated initialization is a no-op for anything already present.
//   - A malformed/absent host API is a no-op, never a startup error.

function skillLookupInstruction(skillPath) {
  return (
    `Load \`${skillPath}\` from the first path that exists: ` +
    `\`./.agents/${skillPath}\`, \`./${skillPath}\`, ` +
    `or the host's global skills directory (\`${skillPath}\`)`
  );
}

const FINAL_AGENT = {
  description:
    "Final parent agent - orchestrates the eight-stage project workflow",
  mode: "primary",
  prompt:
    "You are Final, the parent product and workflow orchestrator. " +
    skillLookupInstruction("skills/final/SKILL.md") + ": establish intent, " +
    "select the starting stage, run one stage at a time, and stop after " +
    "each stage for the owner to decide. Never auto-advance; never start " +
    "the next stage on your own.",
};

// [command, order (null for the product), display name, skill path, recommended next stage text]
const STAGE_COMMANDS = [
  ["final", null, "Final", "skills/final/SKILL.md",
   "the recommended next stage after each stage; the owner decides whether to continue"],
  ["final-discovery", 1, "Discovery", "skills/final-discovery/SKILL.md", "**Requirements**"],
  ["final-requirements", 2, "Requirements", "skills/final-requirements/SKILL.md", "**Architecture**"],
  ["final-architecture", 3, "Architecture", "skills/final-architecture/SKILL.md", "**Design**"],
  ["final-design", 4, "Design", "skills/final-design/SKILL.md", "**Planning**"],
  ["final-planning", 5, "Planning", "skills/final-planning/SKILL.md", "**Development**"],
  ["final-development", 6, "Development", "skills/final-development/SKILL.md", "**Verification**"],
  ["final-verification", 7, "Verification", "skills/final-verification/SKILL.md", "**Delivery**"],
  ["final-delivery", 8, "Delivery", "skills/final-delivery/SKILL.md",
   "the end of the eight stages"],
];

function step3(nextText) {
  if (nextText === "the end of the eight stages") {
    return "Report the result and the outputs; this is the end of the eight stages";
  }
  return `Report the result and the outputs; the recommended next stage is ${nextText}`;
}

function stageCommandTemplate(entry) {
  const [, order, display, skillPath, nextText] = entry;
  if (order === null) {
    return (
      `You are Final, the parent workflow. ${skillLookupInstruction("skills/final/SKILL.md")}.\n\n` +
      "1. Read the parent skill's instructions and the request.\n" +
      "2. Establish intent from the request and the repository context.\n" +
      "3. Select the starting stage from the project context.\n" +
      "4. Run one stage at a time; after each stage, report the result and the recommended next stage, then stop for the owner to decide.\n" +
      "5. Never auto-advance; never start the next stage on your own.\n\n" +
      "User request: $ARGUMENTS"
    );
  }
  return (
    `Run only the Final ${display} stage for this request.\n\n` +
    `1. ${skillLookupInstruction(skillPath)}.\n` +
    `2. Do the ${display.toLowerCase()} process as written there.\n` +
    `3. ${step3(nextText)}\n` +
    "4. Stop. Never start the next stage on your own.\n\n" +
    "User request: $ARGUMENTS"
  );
}

function stageCommandDescription(entry) {
  const [command, order, display] = entry;
  if (order === null) {
    return "Final - the eight-stage project workflow entry point";
  }
  return `Final ${display} stage (${order} of 8) - run only this stage, then stop for the owner to decide`;
}

export const FINAL_COMMANDS = Object.fromEntries(
  STAGE_COMMANDS.map((entry) => [entry[0], {
    description: stageCommandDescription(entry),
    template: stageCommandTemplate(entry),
  }])
);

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
      try {
        if (command === registeredCommandRegistry) return; // once per registry
        registeredCommandRegistry = command;
        for (const [name, def] of Object.entries(FINAL_COMMANDS)) {
          try {
            command.add({ name, ...def });
          } catch {
            // Never break the host for an optional registration.
          }
        }
      } catch {
        // Missing/foreign host API: no-op.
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
