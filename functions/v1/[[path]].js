const GATEWAY_URL = "https://atlas-model-gateway.dannywise093.workers.dev";

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" },
  });
}

export async function onRequest({ request, env }) {
  const url = new URL(request.url);
  const path = url.pathname.replace(/^\/v1/, "") || "/";
  if (!["/models", "/chat/completions"].includes(path)) return json({ error: { message: "NEXORA API route not found." } }, 404);
  if (!["GET", "POST"].includes(request.method)) return json({ error: { message: "Method not allowed." } }, 405);
  let rawBody = "";
  if (request.method === "POST") {
    const raw = await request.text();
    rawBody = raw;
    if (raw.length > 64 * 1024) return json({ error: { message: "Request body exceeds 64 KB." } }, 413);
    let body;
    try { body = JSON.parse(raw); } catch { return json({ error: { message: "A valid JSON request body is required." } }, 400); }
    if (!body || typeof body !== "object" || Array.isArray(body)) return json({ error: { message: "A JSON object is required." } }, 400);
  }
  try {
    const headers = new Headers({ accept: "application/json" });
    const authorization = request.headers.get("authorization");
    if (authorization) headers.set("authorization", authorization);
    if (request.method === "POST") headers.set("content-type", "application/json");
    const upstream = await fetch(GATEWAY_URL + "/v1" + path, {
      method: request.method,
      headers,
      ...(request.method === "POST" ? { body: rawBody } : {}),
    });
    return new Response(upstream.body, {
      status: upstream.status,
      headers: { "content-type": upstream.headers.get("content-type") || "application/json", "cache-control": "no-store", "x-content-type-options": "nosniff" },
    });
  } catch {
    return json({ error: { message: "NEXORA API gateway is temporarily unreachable." } }, 502);
  }
}
