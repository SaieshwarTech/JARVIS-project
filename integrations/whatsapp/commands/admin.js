// Admin-only JARVIS commands — /shell /docker /git /open
import { runCommand, getDockerStatus, getGitRepos } from "../handlers/jarvis_api.js";
import { logger } from "../logger.js";
import axios from "axios";
import { CONFIG } from "../config.js";

const api = axios.create({ baseURL: CONFIG.JARVIS_API, timeout: 60000 });

// Pending confirmations: jid → { cmd, resolve }
const pendingConfirm = new Map();

const DANGEROUS = /\b(rm\s+-rf|mkfs|dd\s+if|fdisk|shred|:()\{:|fork\s+bomb|chmod\s+777\s+\/)\b/i;

export function isPendingConfirm(jid, text) {
  return pendingConfirm.has(jid) && (text === "yes" || text === "no");
}

export async function resolvePending(jid, answer, sock) {
  const pending = pendingConfirm.get(jid);
  pendingConfirm.delete(jid);
  if (!pending) return;

  if (answer === "yes") {
    await sock.sendMessage(jid, { text: `⚡ Running: \`${pending.cmd}\`` });
    const result = await runCommand(pending.cmd);
    const icon = result.success ? "✅" : "❌";
    await sock.sendMessage(jid, {
      text: `${icon} *Result*\n\`\`\`\n${result.output}\n\`\`\``,
    });
  } else {
    await sock.sendMessage(jid, { text: "❌ Cancelled." });
  }
}

export async function handleAdminCommand(cmd, args, sock, msg) {
  const jid = msg.key.remoteJid;

  switch (cmd) {
    case "/shell": {
      const command = args.join(" ").trim();
      if (!command) {
        await sock.sendMessage(jid, { text: "Usage: `/shell <command>`\nExample: `/shell ls ~/Desktop`" });
        return true;
      }

      if (DANGEROUS.test(command)) {
        await sock.sendMessage(jid, { text: "🚫 Blocked: Potentially destructive command. Refused for safety." });
        logger.warn("Blocked dangerous command", { command });
        return true;
      }

      // Require confirmation for non-trivial write commands
      const needsConfirm = /\b(sudo|apt|pip|npm|rm|mv|cp|chmod|chown|kill|systemctl|docker\s+rm|docker\s+stop)\b/.test(command);
      if (needsConfirm) {
        pendingConfirm.set(jid, { cmd: command });
        await sock.sendMessage(jid, {
          text: `⚠ *Confirm command*\n\n\`${command}\`\n\nReply *yes* to run or *no* to cancel.`,
        });
        return true;
      }

      await sock.sendMessage(jid, { text: `⚡ Running...` });
      const result = await runCommand(command);
      const icon = result.success ? "✅" : "❌";
      await sock.sendMessage(jid, {
        text: `${icon} *Shell Output*\n\`\`\`\n${result.output || "(no output)"}\n\`\`\``,
      });
      return true;
    }

    case "/docker": {
      const sub = args[0]?.toLowerCase();

      if (!sub || sub === "ps") {
        const text = await getDockerStatus();
        await sock.sendMessage(jid, { text });
        return true;
      }

      if (sub === "images") {
        const { data } = await api.get("/docker/images");
        await sock.sendMessage(jid, { text: `*🐳 Docker Images*\n\`\`\`\n${data.output || "None"}\n\`\`\`` });
        return true;
      }

      if (sub === "logs" && args[1]) {
        const { data } = await api.get(`/docker/logs/${args[1]}?lines=30`);
        await sock.sendMessage(jid, { text: `*📋 Logs: ${args[1]}*\n\`\`\`\n${(data.output || "No logs").slice(0, 1200)}\n\`\`\`` });
        return true;
      }

      if ((sub === "start" || sub === "stop") && args[1]) {
        pendingConfirm.set(jid, { cmd: `docker ${sub} ${args[1]}` });
        await sock.sendMessage(jid, {
          text: `⚠ *Confirm* docker ${sub} \`${args[1]}\`?\n\nReply *yes* to proceed or *no* to cancel.`,
        });
        return true;
      }

      await sock.sendMessage(jid, {
        text: `*🐳 Docker Commands*\n\n• \`/docker ps\` — Container list\n• \`/docker images\` — Image list\n• \`/docker logs <name>\` — Container logs\n• \`/docker start <name>\` — Start container\n• \`/docker stop <name>\` — Stop container`,
      });
      return true;
    }

    case "/git": {
      if (!args[0]) {
        const text = await getGitRepos();
        await sock.sendMessage(jid, { text });
        return true;
      }

      const repoPath = args[0];
      const { data } = await api.get(`/git/status?path=${encodeURIComponent(repoPath)}`);
      await sock.sendMessage(jid, {
        text: `*🐙 Git Status: ${repoPath.split("/").pop()}*\n\`\`\`\n${data.output || "Clean"}\n\`\`\``,
      });
      return true;
    }

    case "/open": {
      const path = args.join(" ").trim();
      if (!path) {
        await sock.sendMessage(jid, { text: "Usage: `/open <path>`\nExample: `/open ~/Desktop/JARVIS`" });
        return true;
      }
      const result = await runCommand(`xdg-open "${path}" 2>/dev/null &`);
      await sock.sendMessage(jid, {
        text: result.success ? `✅ Opened: \`${path}\`` : `⚠ Could not open: \`${path}\``,
      });
      return true;
    }

    default:
      return false;
  }
}
