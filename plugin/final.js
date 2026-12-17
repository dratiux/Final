// Final plugin (P8, local scaffold — not published).
//
// Registers no verdict authority of any kind: the plugin is optional sugar
// that (once the registration APIs below are confirmed against the target
// OpenCode version) registers the `final` agent and `/final` command.
// Capabilities remain fully usable as standalone Skills without it
// (plugin-absent operation is the P3b-proven path). Approval-gated APIs
// are intentionally not hooked in this scaffold: the server factory below
// registers no hooks and is safe to load on any supported version.
//
// Compatibility: OpenCode v2.4.5 (locally verified during D8 blueprinting);
// Node >= 18 (ESM). Distribution channel: npm (approved direction G);
// publication is an explicit owner operation and is NOT performed here.

const FinalPlugin = async () => {
  // Intentionally hook-free in this scaffold: agent/command registration
  // lands only after the registration API is verified against the target
  // OpenCode version at implementation time (see plugin/README.md).
  return {};
};

export default {
  id: "final.opencode",
  server: FinalPlugin,
  setup() {},
};
