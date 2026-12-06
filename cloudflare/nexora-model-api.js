const MODEL_TIERS = {
  free: {
    id: "nexora-free",
    name: "NEXORA Free",
    description: "The first NEXORA-native model tier. Availability requires a trained NEXORA checkpoint.",
    maxTokens: 128,
    dailyRequests: 50,
    enabled: true,
  },
  medium: {
    id: "nexora-medium",
    name: "NEXORA Medium",
    description: "Planned larger NEXORA-native model for stronger reasoning and programming.",
    maxTokens: 2048,
    dailyRequests: 0,
    enabled: false,
  },
  high: {
    id: "nexora-high",
    name: "NEXORA High",
    description: "Planned NEXORA-native model for advanced coding and analysis.",
    maxTokens: 4096,
    dailyRequests: 0,
    enabled: false,
  },
  max: {
    id: "nexora-max",
    name: "NEXORA Max",
    description: "Planned highest-capacity NEXORA-native model tier.",
    maxTokens: 4096,
    dailyRequests: 0,
    enabled: false,
  },
};

const TIER_QUOTAS = { free: 50, medium: 0, high: 0, max: 0 };

function response(body, status = 200, headers = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "x-content-type-options": "nosniff",
      ...headers,
    },
  });
}

function extractBearer(request) {
  const value = request.headers.get("authorization") || "";
  return value.startsWith("Bearer ") ? value.slice(7).trim() : "";
}

async function sha256(value) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

function estimateTokens(messages) {
  const characters = messages.reduce((total, item) => total + item.content.length, 0);
  return Math.max(1, Math.ceil(characters / 4));
}

async function authenticateApiKey(request, env) {
  const rawKey = extractBearer(request);
  if (!rawKey || rawKey.length > 160 || !/^nx_(free|pulse|apex|omega)_[A-Za-z0-9_-]{24,}$/.test(rawKey)) {
    return { error: response({ error: { message: "A valid NEXORA API key is required.", type: "authentication_error" } }, 401) };
  }
  if (!env.KNOWLEDGE_DB) {
    return { error: response({ error: { message: "NEXORA developer API storage is not configured.", type: "configuration_error" } }, 503) };
  }
  let result;
  try {
    const keyHash = await sha256(rawKey);
    result = await env.KNOWLEDGE_DB.prepare(
      "SELECT k.id, k.user_id, k.tier, k.status, u.email_verified_at FROM nexora_api_keys k JOIN nexora_users u ON u.id = k.user_id WHERE k.key_hash = ? LIMIT 1"
    ).bind(keyHash).first();
  } catch (error) {
    console.error("NEXORA API key lookup failed", String(error?.message || "database error").slice(0, 120));
    return { error: response({ error: { message: "NEXORA developer API storage is temporarily unavailable.", type: "service_unavailable" } }, 503, { "retry-after": "5" }) };
  }
  if (!result || result.status !== "active" || !result.email_verified_at) {
    return { error: response({ error: { message: "The NEXORA API key is invalid, revoked, or not authorized.", type: "authentication_error" } }, 401) };
  }
  if (!Object.hasOwn(MODEL_TIERS, result.tier)) {
    return { error: response({ error: { message: "The API key has an unsupported model tier.", type: "invalid_api_key_tier" } }, 403) };
  }
  return { key: result };
}

function openAiModelList() {
  return {
    object: "list",
    data: Object.values(MODEL_TIERS).map((tier) => ({
      id: tier.id,
      object: "model",
      created: 0,
      owned_by: "nexora",
      description: tier.description,
      tier: tier.id.replace("nexora-", ""),
      enabled: tier.enabled,
    })),
  };
}

function getNativeRuntimeEndpoint(env) {
  const rawUrl = typeof env.NEXORA_MODEL_RUNTIME_URL === "string" ? env.NEXORA_MODEL_RUNTIME_URL.trim() : "";
  const token = typeof env.NEXORA_MODEL_RUNTIME_TOKEN === "string" ? env.NEXORA_MODEL_RUNTIME_TOKEN.trim() : "";
  if (!rawUrl || !token) return null;
  try {
    const base = new URL(rawUrl);
    if (base.protocol !== "https:" || base.username || base.password || base.search || base.hash) return null;
    return { url: new URL("/v1/chat/completions", base).toString(), token };
  } catch {
    return null;
  }
}

export async function handleNexoraModelApi(request, env, url) {
  if (url.pathname === "/v1/models") {
    if (request.method !== "GET") return response({ error: { message: "Method not allowed." } }, 405, { allow: "GET" });
    const auth = await authenticateApiKey(request, env);
    if (auth.error) return auth.error;
    return response(openAiModelList());
  }

  if (url.pathname !== "/v1/chat/completions") {
    return response({ error: { message: "NEXORA API route not found." } }, 404);
  }
  if (request.method !== "POST") return response({ error: { message: "Method not allowed." } }, 405, { allow: "POST" });

  const auth = await authenticateApiKey(request, env);
  if (auth.error) return auth.error;
  const tierName = auth.key.tier;
  const tier = MODEL_TIERS[tierName];
  if (!tier.enabled || TIER_QUOTAS[tierName] <= 0) {
    return response({ error: { message: "This NEXORA model tier is not enabled yet.", type: "model_not_available", tier: tierName } }, 403);
  }

  const length = Number(request.headers.get("content-length") || 0);
  if (length > 64 * 1024) return response({ error: { message: "Request body exceeds 64 KB." } }, 413);
  let body;
  try { body = await request.json(); } catch { return response({ error: { message: "A valid JSON request body is required." } }, 400); }
  if (!body || !Array.isArray(body.messages) || body.messages.length < 1 || body.messages.length > 24) {
    return response({ error: { message: "Provide between 1 and 24 messages." } }, 400);
  }
  const messages = [];
  for (const item of body.messages) {
    if (!item || !["system", "user", "assistant"].includes(item.role) || typeof item.content !== "string" ||
        !item.content.trim() || item.content.length > 12000) {
      return response({ error: { message: "Each message must have a supported role and non-empty content up to 12,000 characters." } }, 400);
    }
    messages.push({ role: item.role, content: item.content.trim() });
  }
  if (messages.at(-1).role !== "user") return response({ error: { message: "The latest message must be from the user." } }, 400);

  const requestedModel = typeof body.model === "string" ? body.model : tier.id;
  if (requestedModel !== tier.id) {
    return response({ error: { message: "Your API key can only use its assigned NEXORA-native model.", type: "model_access_denied" } }, 403);
  }
  const runtime = getNativeRuntimeEndpoint(env);
  if (!runtime) {
    return response({ error: { message: "NEXORA native inference is not deployed or configured yet. No external model fallback is permitted.", type: "native_runtime_unavailable" } }, 503, { "retry-after": "60" });
  }

  const maxTokens = Number.isInteger(body.max_tokens) ? Math.min(Math.max(body.max_tokens, 1), tier.maxTokens) : Math.min(64, tier.maxTokens);
  const temperature = typeof body.temperature === "number" && Number.isFinite(body.temperature)
    ? Math.min(Math.max(body.temperature, 0.01), 2) : 0.8;
  const estimatedTokens = estimateTokens(messages);
  const usageDate = new Date().toISOString().slice(0, 10);
  const quota = TIER_QUOTAS[tierName];

  try {
    const usage = await env.KNOWLEDGE_DB.prepare(
      "INSERT INTO nexora_api_usage_daily (key_id, usage_date, request_count, input_tokens_estimate) VALUES (?, ?, 1, ?) ON CONFLICT(key_id, usage_date) DO UPDATE SET request_count = request_count + 1, input_tokens_estimate = input_tokens_estimate + excluded.input_tokens_estimate WHERE request_count < ? RETURNING request_count"
    ).bind(auth.key.id, usageDate, estimatedTokens, quota).first();
    if (!usage) {
      return response({ error: { message: "Your daily NEXORA API request allowance has been reached.", type: "rate_limit_error" } }, 429, { "retry-after": "3600" });
    }

    const runtimeResponse = await fetch(runtime.url, {
      method: "POST",
      headers: {
        authorization: "Bearer " + runtime.token,
        "content-type": "application/json",
      },
      body: JSON.stringify({ model: tier.id, messages, max_tokens: maxTokens, temperature }),
      signal: AbortSignal.timeout(45_000),
    });
    if (!runtimeResponse.ok) {
      console.error("NEXORA native runtime returned status", runtimeResponse.status);
      return response({ error: { message: "NEXORA native runtime could not complete this request.", type: "native_inference_error" } }, 503, { "retry-after": "10" });
    }
    const result = await runtimeResponse.json();
    const answer = typeof result?.choices?.[0]?.message?.content === "string"
      ? result.choices[0].message.content.trim()
      : "";
    if (!answer) {
      return response({ error: { message: "NEXORA native runtime returned an empty completion.", type: "native_inference_error" } }, 502);
    }
    await env.KNOWLEDGE_DB.prepare(
      "UPDATE nexora_api_keys SET last_used_at = ? WHERE id = ?"
    ).bind(new Date().toISOString(), auth.key.id).run();

    return response({
      id: "chatcmpl_nexora_" + crypto.randomUUID(),
      object: "chat.completion",
      created: Math.floor(Date.now() / 1000),
      model: tier.id,
      choices: [{ index: 0, message: { role: "assistant", content: answer }, finish_reason: "stop" }],
      usage: {
        prompt_tokens: Number.isInteger(result?.usage?.prompt_tokens) ? result.usage.prompt_tokens : estimatedTokens,
        completion_tokens: Number.isInteger(result?.usage?.completion_tokens) ? result.usage.completion_tokens : Math.ceil(answer.length / 4),
        total_tokens: Number.isInteger(result?.usage?.total_tokens) ? result.usage.total_tokens : estimatedTokens + Math.ceil(answer.length / 4),
      },
      nexora: { tier: tierName, runtime: "nexora-native", requests_remaining_today: Math.max(0, quota - usage.request_count) },
    });
  } catch (error) {
    console.error("NEXORA native API inference failed", String(error?.message || "unknown").slice(0, 160));
    return response({ error: { message: "NEXORA native inference is temporarily unavailable. No external model fallback was attempted.", type: "native_inference_error" } }, 503, { "retry-after": "5" });
  }
}
