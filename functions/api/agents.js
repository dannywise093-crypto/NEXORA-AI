import { getAgentPlatformRegistry } from "../../cloudflare/agent-platform-registry.js";

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff"
    }
  });
}

export async function onRequestGet({ env }) {
  return json(getAgentPlatformRegistry(env));
}

export async function onRequest({ request }) {
  if (request.method !== "GET") {
    return json({ error: "Method not allowed." }, 405);
  }
  return json({ error: "Not found." }, 404);
}
