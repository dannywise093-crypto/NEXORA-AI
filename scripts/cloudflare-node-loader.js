const durableObjectStub = "export const env = {};\nexport class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }";
const durableObjectUrl = "data:text/javascript," + encodeURIComponent(durableObjectStub);
const playwrightStub = "export async function acquire() { throw new Error('Browser Rendering is unavailable in Node unit tests.'); } export async function connect() { throw new Error('Browser Rendering is unavailable in Node unit tests.'); }";
const playwrightUrl = "data:text/javascript," + encodeURIComponent(playwrightStub);

export async function resolve(specifier, context, nextResolve) {
  if (specifier === "cloudflare:workers") {
    return { url: durableObjectUrl, shortCircuit: true };
  }
  return nextResolve(specifier, context);
}
