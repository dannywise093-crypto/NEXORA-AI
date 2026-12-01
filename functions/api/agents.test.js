import test from "node:test";
import assert from "node:assert/strict";
import { onRequestGet, onRequest } from "./agents.js";

test("GET /api/agents returns the seven-platform registry without secrets", async () => {
  const response = await onRequestGet({
    env: {
      HERMES_AGENT_URL: "https://hermes.example.net",
      HERMES_AGENT_TOKEN: "a-test-token-long-enough"
    }
  });
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.platformCount, 7);
  assert.equal(body.configuredCount, 1);
  assert.equal(body.platforms.find((item) => item.id === "hermes").connectionStatus, "configured_not_verified");
  assert.equal(JSON.stringify(body).includes("a-test-token-long-enough"), false);
  assert.equal(JSON.stringify(body).includes("https://hermes.example.net"), false);
  assert.equal(response.headers.get("cache-control"), "no-store");
});

test("non-GET /api/agents requests are rejected", async () => {
  const response = await onRequest({ request: new Request("https://nexora.test/api/agents", { method: "POST" }) });
  assert.equal(response.status, 405);
});
