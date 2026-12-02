const durableObjectStub = "export const env = {};\nexport class DurableObject { constructor(ctx, env) { this.ctx = ctx; this.env = env; } }";
const durableObjectUrl = "data:text/javascript," + encodeURIComponent(durableObjectStub);

export async function resolve(specifier, context, nextResolve) {
  if (specifier === "cloudflare:workers") {
    return { url: durableObjectUrl, shortCircuit: true };
  }
  return nextResolve(specifier, context);
}
