// Unit tests for plugin/final.js (mock host objects; no runtime).
// Run: node --test plugin/final.test.mjs   (Node >= 18)
import assert from "node:assert/strict";
import test from "node:test";
import PluginModule, { FINAL_COMMANDS, FinalPlugin, setupFinal } from "./final.js";

const STAGE_NAMES = ["discovery", "requirements", "architecture", "design",
  "planning", "development", "verification", "delivery"];
const EXPECTED_COMMANDS = ["final", ...STAGE_NAMES.map((n) => `final-${n}`)];

test("wrapper shape: id, server factory, setup entrypoint", async () => {
  assert.equal(PluginModule.id, "final.opencode");
  assert.equal(typeof PluginModule.server, "function");
  assert.equal(typeof PluginModule.setup, "function");
  PluginModule.setup();
});

test("factory returns exactly the config hook (thin plugin)", async () => {
  const hooks = await FinalPlugin();
  assert.deepEqual(Object.keys(hooks), ["config"]);
  assert.equal(typeof hooks.config, "function");
});

test("command table matches the nine current commands", () => {
  assert.deepEqual(Object.keys(FINAL_COMMANDS).sort(), [...EXPECTED_COMMANDS].sort());
  for (const name of STAGE_NAMES) {
    assert.ok(FINAL_COMMANDS[`final-${name}`], name);
  }
  // Each stage command points at the stage skill; nothing references
  // retired machinery (project state, stage runner, specs contracts).
  for (const [name, def] of Object.entries(FINAL_COMMANDS)) {
    assert.ok(def.template.includes(".agents/skills/"), name);
    assert.ok(def.template.includes("skills/"), name);
    assert.ok(def.template.includes("global skills directory"), name);
    assert.ok(!/project_state|stage_runner|specs\/|governance|approval/.test(def.template), name);
  }
  assert.match(FINAL_COMMANDS["final-verification"].template, /\.agents\/skills\/final-verification\/SKILL\.md/);
  assert.match(FINAL_COMMANDS["final-delivery"].template, /\.agents\/skills\/final-delivery\/SKILL\.md/);
});

test("registers missing final agent and all nine commands", async () => {
  const { config } = await FinalPlugin();
  const cfg = {};
  await config(cfg);
  assert.equal(cfg.agent.final.mode, "primary");
  assert.match(cfg.agent.final.description, /Final parent agent/);
  assert.match(cfg.agent.final.prompt, /workflow orchestrator/);
  assert.deepEqual(Object.keys(cfg.command).sort(), [...EXPECTED_COMMANDS].sort());
});

test("collisions: existing user/repo-local definitions always win", async () => {
  const { config } = await FinalPlugin();
  const mine = { description: "mine", template: "custom $ARGUMENTS" };
  const cfg = {
    agent: { final: { description: "user agent" } },
    command: { final: mine },
  };
  await config(cfg);
  assert.equal(cfg.agent.final.description, "user agent");
  assert.equal(cfg.command.final, mine);
  assert.ok(cfg.command["final-delivery"], "missing sibling still registered");
});

test("repeated initialization is idempotent (no duplication)", async () => {
  const { config } = await FinalPlugin();
  const cfg = {};
  await config(cfg);
  const snapshot = JSON.stringify(cfg);
  await config(cfg);
  await config(cfg);
  assert.equal(JSON.stringify(cfg), snapshot);
});

test("malformed config objects are a no-op, never a throw", async () => {
  const { config } = await FinalPlugin();
  for (const bad of [undefined, null, 42, "nope"]) {
    await config(bad);
  }
  const cfg = { agent: "not-an-object", command: 7 };
  await config(cfg);
  assert.equal(typeof cfg.agent, "object");
  assert.equal(typeof cfg.command, "object");
  assert.ok(cfg.agent.final && cfg.command["final-discovery"]);
});

test("no authority surface: no tool/chat/permission hooks", async () => {
  const hooks = await FinalPlugin();
  for (const forbidden of ["tool", "chat.message", "chat.params", "permission", "event"]) {
    assert.equal(hooks[forbidden], undefined, forbidden);
  }
});

// The v2.5.1 TUI invokes setup(app), not the server factory. These mocks follow
// the observed host registries: agent.transform -> { get, update }, and
// command.transform -> { add }.
function mockHost() {
  const agents = new Map();
  const commands = new Map();
  let addCalls = 0;
  const agentRegistry = {
    get: (id) => agents.get(id),
    list: () => [...agents.values()],
    update: (id, updater) => {
      const draft = agents.get(id) ?? { id, name: id };
      const result = updater(draft);
      agents.set(id, result === undefined ? draft : result);
    },
  };
  const commandRegistry = {
    add: (def) => {
      addCalls += 1;
      commands.set(def.name, def);
    },
  };
  let agentTransform;
  let commandTransform;
  const app = {
    agent: { transform: (fn) => { agentTransform = fn; } },
    command: { transform: (fn) => { commandTransform = fn; } },
  };
  return {
    app,
    agents,
    commands,
    addCalls: () => addCalls,
    runAgentTransform: () => agentTransform(agentRegistry),
    runCommandTransform: () => commandTransform(commandRegistry),
  };
}

test("setup(app): registers final agent and all nine commands when missing", () => {
  const host = mockHost();
  setupFinal(host.app);
  host.runAgentTransform();
  host.runCommandTransform();
  const agent = host.agents.get("final");
  assert.equal(agent.mode, "primary");
  assert.match(agent.description, /Final parent agent/);
  assert.match(agent.prompt, /workflow orchestrator/);
  assert.deepEqual([...host.commands.keys()].sort(), [...EXPECTED_COMMANDS].sort());
  assert.match(host.commands.get("final").template, /\.agents\/skills\/final\/SKILL\.md/);
  assert.match(host.commands.get("final-verification").template, /\.agents\/skills\/final-verification\/SKILL\.md/);
});

test("setup(app): an existing final agent always wins", () => {
  const host = mockHost();
  host.agents.set("final", { id: "final", description: "user agent", prompt: "user prompt" });
  setupFinal(host.app);
  host.runAgentTransform();
  assert.equal(host.agents.get("final").description, "user agent");
  assert.equal(host.agents.get("final").prompt, "user prompt");
});

test("setup(app): commands are added once per registry", () => {
  const host = mockHost();
  setupFinal(host.app);
  host.runCommandTransform();
  host.runCommandTransform();
  host.runCommandTransform();
  assert.equal(host.addCalls(), EXPECTED_COMMANDS.length);
  assert.equal(host.commands.size, EXPECTED_COMMANDS.length);
});

test("setup(app): repeated agent transforms are idempotent", () => {
  const host = mockHost();
  setupFinal(host.app);
  host.runAgentTransform();
  const snapshot = JSON.stringify(host.agents.get("final"));
  host.runAgentTransform();
  host.runAgentTransform();
  assert.equal(JSON.stringify(host.agents.get("final")), snapshot);
});

test("setup(app): malformed or foreign host API is a no-op, never a throw", () => {
  for (const bad of [undefined, null, {}, { agent: {} }, { command: {} }]) {
    assert.doesNotThrow(() => setupFinal(bad));
  }
  assert.doesNotThrow(() => setupFinal({ agent: { transform: () => { throw new Error("host"); } } }));
  assert.doesNotThrow(() => setupFinal({ command: { transform: () => { throw new Error("host"); } } }));
});

test("default setup delegates to the setup(app) registration", () => {
  const host = mockHost();
  PluginModule.setup(host.app);
  host.runAgentTransform();
  host.runCommandTransform();
  assert.ok(host.agents.get("final"));
  assert.ok(host.commands.get("final"));
  for (const name of STAGE_NAMES) {
    assert.ok(host.commands.get(`final-${name}`), name);
  }
});
