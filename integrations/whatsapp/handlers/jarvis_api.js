// JARVIS API Client — bridges WhatsApp to JARVIS backend
import axios from "axios";
import { CONFIG } from "../config.js";
import { logger } from "../logger.js";

const api = axios.create({
  baseURL: CONFIG.JARVIS_API,
  timeout: 120000,
  headers: { "Content-Type": "application/json" },
});

export async function askJarvis(message, useVault = true) {
  try {
    const { data } = await api.post("/chat", {
      message,
      use_vault: useVault,
    });
    return data.response || "I processed your request, Sai.";
  } catch (err) {
    logger.error("JARVIS API error", { msg: err.message });
    if (err.code === "ECONNREFUSED") {
      return "⚠ JARVIS API is offline. Start it with: `bash ~/Desktop/JARVIS/scripts/start.sh`";
    }
    return `⚠ Error: ${err.message}`;
  }
}

export async function getSystemStats() {
  const { data } = await api.get("/system/stats");
  const bat = data.battery;
  return (
    `*⬡ JARVIS System Status*\n\n` +
    `🔧 CPU: \`${data.cpu}%\`\n` +
    `🧠 RAM: \`${data.ram}%\` (${data.ram_available_gb}GB free)\n` +
    `💾 Disk: \`${data.disk}%\` (${data.disk_free_gb}GB free)\n` +
    `🔋 Battery: \`${bat?.percent ?? "N/A"}%\`${bat?.charging ? " ⚡" : ""}\n` +
    `📡 Net Recv: \`${data.net_recv_mb}MB\``
  );
}

export async function getMemoryStats() {
  const { data } = await api.get("/memory/stats");
  const vault = data.vault || {};
  return (
    `*🧠 JARVIS Memory*\n\n` +
    `💬 Messages: \`${data.total_messages}\`\n` +
    `📌 Facts: \`${data.facts}\`\n` +
    `📔 Brain Vault: \`${vault.indexed_chunks ?? 0}\` chunks from \`${vault.vault_files ?? 0}\` notes\n` +
    `🔍 Vector search: ${data.vector_search ? "✅" : "❌"}`
  );
}

export async function searchVault(query) {
  const { data } = await api.get(`/memory/vault/search?q=${encodeURIComponent(query)}&n=5`);
  if (!data.results?.length) return `No results found for: _${query}_`;
  const lines = [`*📔 Brain Vault: "${query}"*\n`];
  for (const r of data.results) {
    lines.push(`*${r.title}* (${r.folder}) — ${Math.round(r.relevance * 100)}% match`);
    lines.push(`_${r.content.slice(0, 200).replace(/\n/g, " ")}_\n`);
  }
  return lines.join("\n");
}

export async function runCommand(cmd) {
  const { data } = await api.post("/system/command", { command: cmd });
  return {
    success: data.success,
    output: (data.stdout || data.stderr || data.error || "No output").slice(0, 1500),
  };
}

export async function getDockerStatus() {
  const { data } = await api.get("/docker/ps");
  return `*🐳 Docker Containers*\n\`\`\`\n${data.output || "No containers"}\n\`\`\``;
}

export async function getGitRepos() {
  const { data } = await api.get("/git/repos");
  if (!data.repos?.length) return "No git repos found.";
  const lines = ["*🐙 Git Repositories*\n"];
  for (const repo of data.repos.slice(0, 8)) {
    lines.push(`📁 \`${repo.split("/").slice(-2).join("/")}\``);
  }
  return lines.join("\n");
}

export async function analyzeScreenshot(imageBuffer) {
  const { data } = await api.get("/vision/analyze?question=" + encodeURIComponent("Describe what's in this image"));
  return data.analysis || "Could not analyze image.";
}

export async function reindexVault() {
  await api.post("/memory/vault/index");
  return "⟳ Brain vault re-indexing started in background.";
}

export async function getModels() {
  const { data } = await api.get("/models");
  const list = data.models?.map(m => `  • ${m}${m === data.current ? " ✅" : ""}`).join("\n") || "No models";
  return `*🤖 AI Models*\n\nCurrent: \`${data.current}\`\n\n${list}`;
}
