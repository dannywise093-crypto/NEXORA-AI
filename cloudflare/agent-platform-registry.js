const PLATFORM_DEFINITIONS = [
  {
    id: "hermes",
    name: "Hermes Agent",
    kind: "assistant_runtime",
    responsibility: "Persistent assistant, skills, and delegated workflows",
    endpointEnv: "HERMES_AGENT_URL",
    tokenEnv: "HERMES_AGENT_TOKEN",
    runtime: "Termux or remote Linux service",
    integrationStage: "adapter_pending"
  },
  {
    id: "autogpt",
    name: "AutoGPT",
    kind: "task_execution_runtime",
    responsibility: "Goal decomposition and bounded task execution",
    endpointEnv: "AUTOGPT_AGENT_URL",
    tokenEnv: "AUTOGPT_AGENT_TOKEN",
    runtime: "Remote Linux service",
    integrationStage: "adapter_pending"
  },
  {
    id: "openclaw",
    name: "OpenClaw",
    kind: "computer_interaction_runtime",
    responsibility: "User-authorized browser and application interactions",
    endpointEnv: "OPENCLAW_AGENT_URL",
    tokenEnv: "OPENCLAW_AGENT_TOKEN",
    runtime: "Isolated remote service",
    integrationStage: "adapter_pending"
  },
  {
    id: "openhands",
    name: "OpenHands",
    kind: "software_engineering_runtime",
    responsibility: "Repository-aware software engineering in an isolated workspace",
    endpointEnv: "OPENHANDS_AGENT_URL",
    tokenEnv: "OPENHANDS_AGENT_TOKEN",
    runtime: "Remote Linux sandbox",
    integrationStage: "adapter_pending"
  },
  {
    id: "langgraph",
    name: "LangGraph",
    kind: "workflow_framework",
    responsibility: "Stateful, checkpointed agent workflows",
    endpointEnv: "LANGGRAPH_AGENT_URL",
    tokenEnv: "LANGGRAPH_AGENT_TOKEN",
    runtime: "Termux for compatible workloads or remote Linux",
    integrationStage: "adapter_pending"
  },
  {
    id: "crewai",
    name: "CrewAI",
    kind: "multi_agent_framework",
    responsibility: "Coordinating role-based specialist agent teams",
    endpointEnv: "CREWAI_AGENT_URL",
    tokenEnv: "CREWAI_AGENT_TOKEN",
    runtime: "Termux for compatible workloads or remote Linux",
    integrationStage: "adapter_pending"
  },
  {
    id: "deerflow",
    name: "DeerFlow",
    kind: "research_runtime",
    responsibility: "Multi-step research, evidence collection, and synthesis",
    endpointEnv: "DEERFLOW_AGENT_URL",
    tokenEnv: "DEERFLOW_AGENT_TOKEN",
    runtime: "Remote Linux service",
    integrationStage: "adapter_pending"
  }
];

function hasSecureServiceUrl(value) {
  if (typeof value !== "string" || !value.trim()) return false;
  try {
    const url = new URL(value);
    const host = url.hostname.toLowerCase();
    return url.protocol === "https:"
      && !url.username
      && !url.password
      && Boolean(host)
      && host.includes(".")
      && host !== "localhost"
      && !host.endsWith(".localhost")
      && !host.endsWith(".local")
      && !host.endsWith(".internal")
      && !/^\d{1,3}(?:\.\d{1,3}){3}$/.test(host)
      && !host.includes(":");
  } catch {
    return false;
  }
}

/**
 * Returns public-safe integration metadata. It never returns endpoint values,
 * credentials, or claims that a remote agent is online or executable.
 */
export function getAgentPlatformRegistry(env = {}) {
  const platforms = PLATFORM_DEFINITIONS.map((definition) => {
    const endpointConfigured = hasSecureServiceUrl(env[definition.endpointEnv]);
    const credentialConfigured = typeof env[definition.tokenEnv] === "string"
      && env[definition.tokenEnv].trim().length >= 16;
    const configured = endpointConfigured && credentialConfigured;
    return {
      id: definition.id,
      name: definition.name,
      kind: definition.kind,
      responsibility: definition.responsibility,
      runtime: definition.runtime,
      integrationStage: definition.integrationStage,
      configuration: {
        endpointConfigured,
        credentialConfigured,
        configured
      },
      connectionStatus: configured ? "configured_not_verified" : "not_configured",
      executionEnabled: false
    };
  });

  return {
    schemaVersion: 1,
    core: {
      id: "nexora-native",
      name: "NEXORA Native Orchestrator",
      status: "available",
      note: "The existing Cloudflare-native six-workstream agent workflow remains the active orchestration path."
    },
    platformCount: platforms.length,
    configuredCount: platforms.filter((item) => item.configuration.configured).length,
    connectedCount: 0,
    executionEnabledCount: 0,
    platforms
  };
}

export { PLATFORM_DEFINITIONS };
