import test from "node:test";
import assert from "node:assert/strict";
import { NEXORA_MODEL_PROFILES, resolveNexoraModelProfile, isSelfHostedOnly } from "./nexora-model-registry.js";

test("NEXORA exposes all four official model identities", () => {
  assert.deepEqual(Object.keys(NEXORA_MODEL_PROFILES), ["free", "medium", "high", "max"]);
  assert.equal(NEXORA_MODEL_PROFILES.free.name, "NEXORA SPARK");
  assert.equal(NEXORA_MODEL_PROFILES.medium.name, "NEXORA PULSE");
  assert.equal(NEXORA_MODEL_PROFILES.high.name, "NEXORA APEX");
  assert.equal(NEXORA_MODEL_PROFILES.max.name, "NEXORA OMEGA MAX");
});

test("each tier can map to its own local checkpoint ID", () => {
  assert.equal(resolveNexoraModelProfile({ NEXORA_OMEGA_MAX_MODEL: "nexora/omega-q4" }, "max").model, "nexora/omega-q4");
});

test("unknown tiers are rejected", () => {
  assert.throws(() => resolveNexoraModelProfile({}, "premium"), /Unsupported NEXORA model tier/);
});

test("self-hosted-only mode requires an explicit true setting", () => {
  assert.equal(isSelfHostedOnly({}), false);
  assert.equal(isSelfHostedOnly({ NEXORA_SELF_HOSTED_ONLY: "true" }), true);
});
