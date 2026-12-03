import test from "node:test";
import assert from "node:assert/strict";
import { NEXORA_DIVISIONS, routeNexoraDivisions, runNexoraCore } from "./nexora-core.js";

test("NEXORA registers exactly eight technology divisions", () => {
  assert.equal(NEXORA_DIVISIONS.length, 8);
  assert.equal(new Set(NEXORA_DIVISIONS.map((item) => item.id)).size, 8);
});

test("router selects relevant independent division brains and caps fan-out", () => {
  const selected = routeNexoraDivisions("Build a robotics simulation with machine learning and GPU computing");
  assert.ok(selected.length <= 3);
  assert.ok(selected.some((item) => item.id === "robotics-automation"));
  assert.ok(selected.some((item) => item.id === "ai-machine-intelligence"));
  assert.ok(selected.some((item) => item.id === "advanced-computing"));
});

test("router uses a safe default for an unmatched technical request", () => {
  const selected = routeNexoraDivisions("Help me think through a difficult problem");
  assert.equal(selected.length, 1);
  assert.equal(selected[0].routingReason, "default_general_technical_route");
});

test("Core executes selected brains independently and synthesizes their findings", async () => {
  const calls = [];
  const modelCall = async (_env, system, prompt) => {
    calls.push({ system, prompt });
    if (system.includes("NEXORA CORE")) {
      return { answer: "Integrated result: the robotics architecture should use a validated simulation layer, a documented model interface, measurable safety checks, and staged integration. The AI and computing workstreams must agree on data contracts and performance budgets.", provider: "test-provider", model: "test-synthesis" };
    }
    const division = system.match(/Your division is: (.+?)\./)?.[1] || "unknown";
    return { answer: ("Assessment for " + division + ": define interfaces, assumptions, technical constraints, operational risks, measurable acceptance criteria, and test coverage. Validate performance and document unresolved questions before integration. ").repeat(5), provider: "test-provider", model: "test-specialist" };
  };
  const result = await runNexoraCore({
    prompt: "Build a robotics simulation with machine learning and GPU computing",
    env: {},
    modelCall
  });
  assert.equal(result.orchestration, "completed");
  assert.equal(result.selectedBrainCount, 3);
  assert.equal(result.completedBrainCount, 3);
  assert.equal(result.brains.every((brain) => brain.status === "completed"), true);
  assert.equal(calls.length, 4);
  assert.match(result.answer, /Integrated result/);
});

test("Core reports partial execution when a specialist is unavailable", async () => {
  let specialistCalls = 0;
  const modelCall = async (_env, system) => {
    if (system.includes("NEXORA CORE")) {
      return { answer: "Partial integrated result. One specialist was unavailable; verify the missing assessment before implementation.", provider: "test", model: "synthesis" };
    }
    specialistCalls += 1;
    if (specialistCalls === 2) throw new Error("provider unavailable");
    return { answer: ("Substantive domain assessment with assumptions, risks, validation, recommendations, and implementation boundaries. ").repeat(8), provider: "test", model: "specialist" };
  };
  const result = await runNexoraCore({
    prompt: "Build a robotics simulation with machine learning and GPU computing",
    env: {},
    modelCall
  });
  assert.equal(result.orchestration, "partial");
  assert.equal(result.completedBrainCount, 2);
  assert.equal(result.brains.filter((brain) => brain.status === "unavailable").length, 1);
});

test("Core rejects empty prompts and refuses to synthesize when all brains fail", async () => {
  await assert.rejects(() => runNexoraCore({ prompt: "  ", env: {}, modelCall: async () => ({}) }), /non-empty prompt/);
  await assert.rejects(() => runNexoraCore({
    prompt: "Build robotics software",
    env: {},
    modelCall: async (_env, system) => {
      if (system.includes("NEXORA CORE")) throw new Error("must not synthesize");
      throw new Error("offline");
    }
  }), /No selected NEXORA specialist brain/);
});
