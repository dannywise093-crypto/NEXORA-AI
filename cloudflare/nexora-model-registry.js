export const NEXORA_MODEL_PROFILES = Object.freeze({
  free: Object.freeze({ id: "nexora-spark", name: "NEXORA SPARK", designation: "Everyday intelligence", modelEnv: "NEXORA_SPARK_MODEL", defaultModel: "nexora-spark" }),
  medium: Object.freeze({ id: "nexora-pulse", name: "NEXORA PULSE", designation: "Enhanced reasoning", modelEnv: "NEXORA_PULSE_MODEL", defaultModel: "nexora-pulse" }),
  high: Object.freeze({ id: "nexora-apex", name: "NEXORA APEX", designation: "Advanced research and engineering", modelEnv: "NEXORA_APEX_MODEL", defaultModel: "nexora-apex" }),
  max: Object.freeze({ id: "nexora-omega-max", name: "NEXORA OMEGA MAX", designation: "Ultimate intelligence flagship", modelEnv: "NEXORA_OMEGA_MAX_MODEL", defaultModel: "nexora-omega-max" })
});

export function resolveNexoraModelProfile(env = {}, tier = "free") {
  const profile = NEXORA_MODEL_PROFILES[String(tier || "free").toLowerCase()];
  if (!profile) throw new Error("Unsupported NEXORA model tier.");
  return { ...profile, model: String(env[profile.modelEnv] || profile.defaultModel).trim() };
}

export function isSelfHostedOnly(env = {}) {
  return String(env.NEXORA_SELF_HOSTED_ONLY || "").toLowerCase() === "true";
}
