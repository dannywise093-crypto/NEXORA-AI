import test from "node:test";
import assert from "node:assert/strict";
import { handleNexoraModelApi } from "./nexora-model-api.js";

const apiKey = "nx_free_abcdefghijklmnopqrstuvwxyz123456";
async function hash(value) {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return [...new Uint8Array(bytes)].map((x) => x.toString(16).padStart(2, "0")).join("");
}
function makeDb(row = { id: "key-1", user_id: "user-1", tier: "free", status: "active", email_verified_at: "2026-12-01T00:00:00Z" }) {
  const calls = [];
  return {
    calls,
    prepare(sql) {
      return {
        bind(...values) {
          return {
            async first() {
              calls.push({ sql, values });
              if (sql.includes("SELECT k.id")) return row;
              if (sql.includes("INSERT INTO nexora_api_usage_daily")) return { request_count: 1 };
              return null;
            },
            async run() { calls.push({ sql, values }); return { success: true }; },
          };
        },
      };
    },
  };
}
function request(path, { method = "GET", body } = {}) {
  return new Request("https://api.nexora.test" + path, {
    method,
    headers: { authorization: "Bearer " + apiKey, ...(body ? { "content-type": "application/json" } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });
}
test("model catalogue requires a valid key and returns NEXORA model IDs", async () => {
  const keyHash = await hash(apiKey);
  const db = makeDb();
  db.prepare = (sql) => ({ bind: (...values) => ({ first: async () => {
    if (sql.includes("SELECT k.id")) { assert.equal(values[0], keyHash); return { id: "key-1", tier: "free", status: "active", email_verified_at: "yes" }; }
    return null;
  } }) });
  const result = await handleNexoraModelApi(request("/v1/models"), { KNOWLEDGE_DB: db }, new URL("https://api.nexora.test/v1/models"));
  assert.equal(result.status, 200);
  const body = await result.json();
  assert.equal(body.data[0].id, "nexora-free");
  assert.equal(body.data.length, 4);
  assert.equal(body.data.find((item) => item.id === "nexora-max").enabled, false);
});

test("free API key invokes only the authenticated NEXORA native runtime", async () => {
  const db = makeDb();
  const originalFetch = globalThis.fetch;
  let called;
  globalThis.fetch = async (url, options) => {
    called = { url: String(url), options };
    return new Response(JSON.stringify({
      model: "nexora-free",
      choices: [{ message: { role: "assistant", content: "Native NEXORA response" } }],
      usage: { prompt_tokens: 3, completion_tokens: 4, total_tokens: 7 },
    }), { status: 200, headers: { "content-type": "application/json" } });
  };
  try {
    const env = {
      KNOWLEDGE_DB: db,
      NEXORA_MODEL_RUNTIME_URL: "https://native-runtime.nexora.test",
      NEXORA_MODEL_RUNTIME_TOKEN: "runtime-secret",
      AI: { run: async () => { throw new Error("External Workers AI must never be called"); } },
    };
    const result = await handleNexoraModelApi(request("/v1/chat/completions", {
      method: "POST",
      body: { model: "nexora-free", messages: [{ role: "user", content: "Hello NEXORA" }] },
    }), env, new URL("https://api.nexora.test/v1/chat/completions"));
    assert.equal(result.status, 200);
    const body = await result.json();
    assert.equal(body.object, "chat.completion");
    assert.equal(body.model, "nexora-free");
    assert.equal(body.choices[0].message.content, "Native NEXORA response");
    assert.equal(body.nexora.runtime, "nexora-native");
    assert.equal(called.url, "https://native-runtime.nexora.test/v1/chat/completions");
    assert.equal(called.options.headers.authorization, "Bearer runtime-secret");
    assert.equal(JSON.parse(called.options.body).model, "nexora-free");
    assert.ok(db.calls.some((call) => call.sql.includes("nexora_api_usage_daily")));
    assert.ok(db.calls.some((call) => call.sql.includes("UPDATE nexora_api_keys")));
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("native API returns unavailable without a configured runtime and never falls back to Workers AI", async () => {
  const db = makeDb();
  let externalCalls = 0;
  const result = await handleNexoraModelApi(request("/v1/chat/completions", {
    method: "POST",
    body: { model: "nexora-free", messages: [{ role: "user", content: "Hello" }] },
  }), {
    KNOWLEDGE_DB: db,
    AI: { run: async () => { externalCalls += 1; return { response: "must not run" }; } },
  }, new URL("https://api.nexora.test/v1/chat/completions"));
  assert.equal(result.status, 503);
  assert.equal(externalCalls, 0);
  assert.equal(db.calls.some((call) => call.sql.includes("nexora_api_usage_daily")), false);
});

test("provider-specific model aliases are rejected by the NEXORA API", async () => {
  const db = makeDb();
  const result = await handleNexoraModelApi(request("/v1/chat/completions", {
    method: "POST",
    body: { model: "@cf/meta/llama-3.1-8b-instruct-fast", messages: [{ role: "user", content: "Hello" }] },
  }), {
    KNOWLEDGE_DB: db,
    NEXORA_MODEL_RUNTIME_URL: "https://native-runtime.nexora.test",
    NEXORA_MODEL_RUNTIME_TOKEN: "runtime-secret",
  }, new URL("https://api.nexora.test/v1/chat/completions"));
  assert.equal(result.status, 403);
});

test("native runtime URL must use HTTPS and cannot contain embedded credentials", async () => {
  const db = makeDb();
  const result = await handleNexoraModelApi(request("/v1/chat/completions", {
    method: "POST",
    body: { model: "nexora-free", messages: [{ role: "user", content: "Hello" }] },
  }), {
    KNOWLEDGE_DB: db,
    NEXORA_MODEL_RUNTIME_URL: "http://native-runtime.nexora.test",
    NEXORA_MODEL_RUNTIME_TOKEN: "runtime-secret",
  }, new URL("https://api.nexora.test/v1/chat/completions"));
  assert.equal(result.status, 503);
});

test("a free API key cannot request a higher model tier", async () => {
  const db = makeDb();
  const result = await handleNexoraModelApi(request("/v1/chat/completions", {
    method: "POST",
    body: { model: "nexora-max", messages: [{ role: "user", content: "Try max" }] },
  }), { KNOWLEDGE_DB: db, AI: { run: async () => ({ response: "should not run" }) } }, new URL("https://api.nexora.test/v1/chat/completions"));
  assert.equal(result.status, 403);
});

test("invalid or revoked API keys are rejected", async () => {
  const db = makeDb({ id: "key-1", tier: "free", status: "revoked", email_verified_at: "yes" });
  const result = await handleNexoraModelApi(request("/v1/models"), { KNOWLEDGE_DB: db }, new URL("https://api.nexora.test/v1/models"));
  assert.equal(result.status, 401);
});
