import test from "node:test";
import assert from "node:assert/strict";
import { getAgentPlatformRegistry } from "./agent-platform-registry.js";

test("registry lists all seven requested platforms without claiming they are connected", () => {
  const registry = getAgentPlatformRegistry({});
  assert.equal(registry.platformCount, 7);
  assert.deepEqual(registry.platforms.map((item) => item.id), [
    "hermes", "autogpt", "openclaw", "openhands", "langgraph", "crewai", "deerflow"
  ]);
  assert.equal(registry.core.status, "available");
  assert.equal(registry.connectedCount, 0);
  assert.equal(registry.executionEnabledCount, 0);
  assert.equal(registry.platforms.every((item) => item.connectionStatus === "not_configured"), true);
  assert.equal(registry.platforms.every((item) => item.executionEnabled === false), true);
});

test("registry marks an HTTPS endpoint and sufficiently long token as configured without exposing either", () => {
  const registry = getAgentPlatformRegistry({
    HERMES_AGENT_URL: "https://hermes.example.net",
    HERMES_AGENT_TOKEN: "a-test-token-long-enough"
  });
  const hermes = registry.platforms.find((item) => item.id === "hermes");
  assert.equal(hermes.configuration.configured, true);
  assert.equal(hermes.connectionStatus, "configured_not_verified");
  assert.equal(hermes.executionEnabled, false);
  assert.equal(JSON.stringify(registry).includes("a-test-token-long-enough"), false);
  assert.equal(JSON.stringify(registry).includes("https://hermes.example.net"), false);
});

test("registry rejects insecure, local, credential-bearing, and short-token configuration", () => {
  const cases = [
    { url: "http://agent.example.net", token: "a-test-token-long-enough" },
    { url: "https://localhost", token: "a-test-token-long-enough" },
    { url: "https://agent.local", token: "a-test-token-long-enough" },
    { url: "https://user:pass@agent.example.net", token: "a-test-token-long-enough" },
    { url: "https://agent.example.net", token: "short" }
  ];
  for (const item of cases) {
    const registry = getAgentPlatformRegistry({
      AUTOGPT_AGENT_URL: item.url,
      AUTOGPT_AGENT_TOKEN: item.token
    });
    const autogpt = registry.platforms.find((platform) => platform.id === "autogpt");
    assert.equal(autogpt.configuration.configured, false);
    assert.equal(autogpt.executionEnabled, false);
  }
});
