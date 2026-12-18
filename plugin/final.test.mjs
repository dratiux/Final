// P25 unit tests for plugin/final.js (mock config objects; no runtime).
// Run: node --test plugin/final.test.mjs   (Node >= 18)
import assert from "node:assert/strict";
import test from "node:test";
import PluginModule, { FinalPlugin } from "./final.js";

test("wrapper shape: id, server factory, setup no-op", async () => {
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

test("registers missing final agent and /final + /finalcode commands", async () => {
  const { config } = await FinalPlugin();
  const cfg = {};
  await config(cfg);
  assert.equal(cfg.agent.final.mode, "primary");
  assert.match(cfg.agent.final.description, /Final parent agent/);
  assert.match(cfg.command.final.template, /Final skill/);
  assert.match(cfg.command.finalcode.template, /FinalCode skill/);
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
  assert.ok(cfg.command.finalcode, "missing sibling still registered");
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
  assert.ok(cfg.agent.final && cfg.command.finalcode);
});

test("no authority surface: no tool/chat/permission hooks", async () => {
  const hooks = await FinalPlugin();
  for (const forbidden of ["tool", "chat.message", "chat.params", "permission", "event"]) {
    assert.equal(hooks[forbidden], undefined, forbidden);
  }
});
