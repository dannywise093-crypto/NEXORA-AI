import test from "node:test";
import assert from "node:assert/strict";
import { runNexoraAgentTeam } from "./agent-orchestrator.js";


function mockPageFetch(status = 200, body = "<html><body><h1>Example research source</h1><p>" + "Verified page text with meaningful source details and technical context. ".repeat(5) + "</p></body></html>") {
  return async () => new Response(body, {
    status,
    headers: { "content-type": "text/html; charset=utf-8" }
  });
}

function mockEnvironment({ reviewComplete = true } = {}) {
  const calls = [];
  return {
    calls,
    env: {
      AI: {
        async run(_model, input) {
          const system = input.messages[0].content;
          const prompt = input.messages.at(-1).content;
          calls.push({ system, prompt });
          if (system.includes("Chief Agent")) {
            return { response: "Chief execution strategy: prioritize the task, split architecture, implementation, testing, research and source discovery into independent workstreams, require evidence for factual claims, identify dependencies, and direct the Writer to consolidate results and the Reviewer to audit correctness, security, completeness and citations." };
          }
          if (system.includes("Reviewer Agent")) {
            return { response: JSON.stringify({ complete: reviewComplete, issues: reviewComplete ? [] : ["Add an explicit rollback plan."], revision_instructions: "Add rollback guidance." }) };
          }
          if (system.includes("final revision")) return { response: "Complete revised report. Rollback plan included." };
          if (system.includes("Writer Agent")) return { response: "Complete technical report. See https://example.com/source for the source." };
          return { response: "Assessment for " + system + ". The analysis identifies the primary design constraints, operational assumptions, likely failure modes, and the evidence needed to validate the approach. Recommended actions are to establish explicit acceptance criteria, add focused automated tests, record measurable outcomes, review access boundaries, and document rollback procedures. Remaining uncertainty should be tracked as an open question rather than presented as a verified fact." };
        }
      }
    }
  };
}

test("Chief Agent supervises five specialists, Writer and Reviewer, then audits citations", async () => {
  const mock = mockEnvironment();
  const result = await runNexoraAgentTeam({
    prompt: "Design a secure research platform",
    evidence: "Evidence excerpt",
    sources: [{ provider: "test", title: "Example source", url: "https://example.com/source" }],
    env: mock.env,
    fetchImpl: mockPageFetch()
  });
  assert.equal(result.answer.includes("Complete technical report"), true);
  assert.equal(result.orchestration, "completed");
  assert.equal(result.executionSummary.completedSpecialists, 5);
  assert.equal(result.executionSummary.invalidSpecialists, 0);
  assert.equal(result.agents.every(agent => agent.status === "completed" && agent.durationMs >= 0), true);
  assert.equal(result.plan.length, 5);
  assert.equal(result.agents.length, 5);
  assert.equal(result.reviewer.complete, true);
  assert.equal(result.reviewer.revisionStatus, "disabled_for_latency");
  assert.equal(result.sourceAudit.matchedCitationCount, 1);
  assert.equal(result.sourceAudit.unmatchedCitationCount, 0);
  assert.equal(result.sourceAudit.pageContentsFetched, true);
  assert.equal(result.sourceAudit.verifiedPageCount, 1);
  assert.equal(result.sourceAudit.verifiedCitationCount, 1);
  assert.equal(result.sourceVerification.verified, 1);
  assert.equal(mock.calls.length, 8);
});

test("Reviewer findings do not block delivery with a slow revision pass", async () => {
  const mock = mockEnvironment({ reviewComplete: false });
  const result = await runNexoraAgentTeam({ prompt: "Plan a deployment", env: mock.env });
  assert.equal(result.reviewer.complete, false);
  assert.equal(result.reviewer.revisionStatus, "disabled_for_latency");
  assert.equal(result.answer, "Complete technical report. See https://example.com/source for the source.");
  assert.equal(mock.calls.length, 8);
});

test("Source audit flags citations that are not in the retrieved source manifest", async () => {
  const mock = mockEnvironment();
  const result = await runNexoraAgentTeam({
    prompt: "Design a platform",
    sources: [{ provider: "test", title: "Allowed", url: "https://example.com/source" }],
    fetchImpl: mockPageFetch(),
    env: {
      AI: {
        async run(_model, input) {
          const system = input.messages[0].content;
          if (system.includes("Chief Agent")) return { response: JSON.stringify({ tasks: [
            { id: "architecture", focus: "Architecture", question: "Architecture" },
            { id: "security", focus: "Security", question: "Security" },
            { id: "implementation", focus: "Implementation", question: "Implementation" }
          ] }) };
          if (system.includes("Reviewer Agent")) return { response: JSON.stringify({ complete: true, issues: [] }) };
          if (system.includes("Writer Agent")) return { response: "Report cites https://not-in-manifest.example/page." };
          return { response: "Findings." };
        }
      }
    }
  });
  assert.equal(result.sourceAudit.unmatchedCitationCount, 1);
  assert.equal(result.sourceAudit.unmatched[0], "https://not-in-manifest.example/page");
});


test("Acknowledgement-only specialist responses are rejected and reported as partial execution", async () => {
  const result = await runNexoraAgentTeam({
    prompt: "Perform a five-agent coding and research assessment",
    env: {
      AI: {
        async run(_model, input) {
          const system = input.messages[0].content;
          if (system.includes("Reviewer Agent")) return { response: JSON.stringify({ complete: true, issues: [] }) };
          if (system.includes("Writer Agent")) return { response: "The report is incomplete because specialist outputs failed validation. No specialist findings are asserted as completed." };
          return { response: "NEXORA CONNECTION TEST SUCCESSFUL" };
        }
      }
    }
  });
  assert.equal(result.orchestration, "partial");
  assert.equal(result.executionSummary.completedSpecialists, 0);
  assert.equal(result.executionSummary.invalidSpecialists, 5);
  assert.equal(result.agents.every(agent => agent.status === "invalid_output"), true);
});


test("Source page fetch rejects non-HTTPS and does not follow redirects", async () => {
  const calls = [];
  const result = await runNexoraAgentTeam({
    prompt: "Assess source verification controls",
    sources: [
      { provider: "test", title: "Insecure", url: "http://example.com/article" },
      { provider: "test", title: "Redirect", url: "https://example.com/redirect" }
    ],
    fetchImpl: async (url, options) => {
      calls.push({ url, redirect: options.redirect });
      return new Response("", { status: 302, headers: { location: "https://example.com/final" } });
    },
    env: {
      AI: { async run(_model, input) {
        const system = input.messages[0].content;
        if (system.includes("Reviewer Agent")) return { response: JSON.stringify({ complete: true, issues: [] }) };
        if (system.includes("Writer Agent")) return { response: "Source verification report. No page was verified, and these sources remain unverified." };
        return { response: "Assessment: the source controls require validation. This report identifies security boundaries, evidence gaps, failure handling, and tests. Recommendations include HTTPS enforcement, redirect review, response-size limits, content-type checks, and explicit citation status. Additional acceptance criteria include bounded request duration and rejection of local network addresses." };
      }}
    }
  });
  assert.equal(calls.length, 1);
  assert.equal(calls[0].redirect, "manual");
  assert.equal(result.sourceVerification.results[0].fetchStatus, "rejected_url");
  assert.equal(result.sourceVerification.results[1].fetchStatus, "redirect_not_followed");
  assert.equal(result.sourceVerification.verified, 0);
  assert.equal(result.sourceAudit.pageContentsFetched, false);
});

test("Exhausted Workers AI free allocation is surfaced instead of hidden as a generic timeout", async () => {
  const result = await runNexoraAgentTeam({
    prompt: "Verify provider failure reporting",
    env: {
      AI: {
        async run() {
          throw new Error("AiError: you have used up your daily free allocation of 10,000 neurons (4006)");
        }
      }
    }
  });
  assert.equal(result.executionSummary.completedSpecialists, 0);
  assert.equal(result.executionSummary.unavailableSpecialists, 5);
  assert.equal(result.writer.status, "unavailable");
  assert.equal(result.reviewer.status, "unavailable");
  assert.equal(result.reportComplete, false);
  assert.equal(result.agents.every(agent => /daily free allocation/i.test(agent.findings)), true);
  assert.equal(result.modelStrategy.providerStrategy, "sequential-model-and-key-failover");
});


test("All eight agent stages use the OpenRouter free-only fallback when NVIDIA is unavailable", async () => {
  const originalFetch = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (_url, options) => {
    const body = JSON.parse(options.body);
    calls.push(body);
    const system = body.messages[0].content;
    let content;
    if (system.includes("Reviewer Agent")) {
      content = JSON.stringify({ complete: true, issues: [], revision_instructions: "" });
    } else if (system.includes("Writer Agent")) {
      content = "# Complete free-tier report\\n\\nExecutive summary, architecture, implementation, operations, risks, validation, and conclusion are included.";
    } else if (system.includes("Chief Agent")) {
      content = "Chief execution strategy: prioritize the task, split architecture, implementation, testing, research and source discovery into independent workstreams, require evidence for factual claims, identify dependencies, and direct the Writer to consolidate results and the Reviewer to audit correctness, security, completeness and citations.";
    } else {
      const focus = system.match(/You are the NEXORA (.+?) Specialist\\./)?.[1] || "Specialist";
      content = `Assessment for ${focus}: ${(`The ${focus} workstream evaluates concrete design constraints, evidence provenance, operational assumptions, failure modes, dependencies, security boundaries, measurable acceptance criteria, and implementation sequencing. Recommendations include documenting interfaces, validating each assumption, creating focused automated tests, tracking unresolved risks, measuring actual outcomes, and preserving a tested rollback path. `).repeat(3)}`;
    }
    return new Response(JSON.stringify({
      model: "nvidia/nemotron-3-ultra-550b-a55b",
      choices: [{ message: { role: "assistant", content }, finish_reason: "stop" }]
    }), { status: 200, headers: { "content-type": "application/json" } });
  };
  try {
    const result = await runNexoraAgentTeam({
      prompt: "Build a resilient free-tier multi-agent research platform",
      env: { OPENROUTER_API_KEY: "test-only-openrouter-key" }
    });
    assert.equal(result.chief.status, "completed");
    assert.equal(result.chief.provider, "OpenRouter Free Models Router");
    assert.equal(result.executionSummary.completedSpecialists, 5);
    assert.equal(result.agents.every(agent => agent.provider === "OpenRouter Free Models Router"), true);
    assert.equal(result.writer.provider, "OpenRouter Free Models Router");
    assert.equal(result.reviewer.provider, "OpenRouter Free Models Router");
    assert.equal(result.reportComplete, true);
    assert.equal(calls.length, 8);
    assert.equal(calls.every(call => call.model === "openrouter/free"), true);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("All eight agent stages execute through NVIDIA with Nemotron thinking disabled", async () => {
  const originalFetch = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (_url, options) => {
    const body = JSON.parse(options.body);
    calls.push(body);
    const system = body.messages[0].content;
    let content;
    if (system.includes("Reviewer Agent")) {
      content = JSON.stringify({ complete: true, issues: [], revision_instructions: "" });
    } else if (system.includes("Writer Agent")) {
      content = "# Complete technical report\\n\\nExecutive summary, architecture, implementation phases, operations, risks, validation plan, and conclusion are included.";
    } else if (system.includes("Chief Agent")) {
      content = "Chief execution strategy: prioritize the task, split architecture, implementation, testing, research and source discovery into independent workstreams, require evidence for factual claims, identify dependencies, and direct the Writer to consolidate results and the Reviewer to audit correctness, security, completeness and citations.";
    } else {
      const focus = system.match(/You are the NEXORA (.+?) Specialist\./)?.[1] || "Specialist";
      const distinctWork = {
        "Coding Agent 1 · Software Architecture": "Define bounded contexts, service contracts, dependency direction, data ownership, and versioned API boundaries. Map deployment topology, failure isolation, and migration sequencing.",
        "Coding Agent 2 · Full-Stack Implementation": "Specify React components, server handlers, request validation, persistence operations, typed interfaces, and end-to-end integration steps. Identify exact modules and implementation order.",
        "Coding Agent 3 · Debugging and Test Engineering": "Build unit, integration, concurrency, timeout, retry, and regression coverage. Track reproducible failures, race conditions, resource cleanup, and measurable acceptance thresholds.",
        "Deep Research Agent": "Separate primary-source evidence from secondary commentary, record publication dates, reconcile conflicting findings, and mark unsupported claims. Maintain provenance and confidence for each conclusion.",
        "Deep Search Agent": "Design query expansion, source discovery, deduplication, ranking, retrieval coverage, and freshness checks. Measure precision, recall, and source diversity across search providers."
      };
      const specialistDetail = distinctWork[focus] || `Apply the ${focus} workstream's domain-specific methods, evidence standards, risks, and validation criteria.`;
      content = `Assessment for ${focus}: ${specialistDetail} The principal risks include integration failures, missing dependencies, weak validation, inconsistent interfaces, and unsupported conclusions. Recommended actions are to document the implementation boundary, prioritize high-impact issues, add automated tests, record expected and actual outcomes, verify security controls, review operational observability, and maintain a rollback procedure. Remaining unknowns must be reported rather than guessed.`;
    }
    return new Response(JSON.stringify({
      model: body.model,
      choices: [{ message: { role: "assistant", content }, finish_reason: "stop" }]
    }), { status: 200, headers: { "content-type": "application/json" } });
  };
  try {
    const result = await runNexoraAgentTeam({
      prompt: "Build a secure multi-agent research and engineering platform",
      env: { NVIDIA_API_KEY: "test-nvidia-primary", NVIDIA_API_KEY_2: "test-nvidia-backup" }
    });
    assert.equal(result.chief.status, "completed");
    assert.equal(result.executionSummary.completedSpecialists, 5);
    assert.equal(result.writer.status, "completed");
    assert.equal(result.reviewer.status, "completed");
    assert.equal(result.reportComplete, true);
    assert.equal(calls.length, 8);
    assert.equal(calls.every(call => call.chat_template_kwargs?.enable_thinking === false), true);
    assert.equal(calls.every(call => call.model === "nvidia/nemotron-3.5-lightning-30b-a3b"), true);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
