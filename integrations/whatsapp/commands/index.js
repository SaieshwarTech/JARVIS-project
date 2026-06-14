// User-facing JARVIS WhatsApp commands
import {
  getSystemStats,
  getMemoryStats,
  searchVault,
  getDockerStatus,
  getGitRepos,
  getModels,
  reindexVault,
} from "../handlers/jarvis_api.js";
import axios from "axios";
import { CONFIG } from "../config.js";

const api = axios.create({ baseURL: CONFIG.JARVIS_API, timeout: 30000 });

export async function handleCommand(cmd, args, sock, msg) {
  const jid = msg.key.remoteJid;

  switch (cmd) {
    case "/status": {
      try {
        const text = await getSystemStats();
        await sock.sendMessage(jid, { text });
      } catch {
        await sock.sendMessage(jid, { text: "⚠ JARVIS API offline. Start with: `bash ~/Desktop/JARVIS/scripts/start.sh`" });
      }
      return true;
    }

    case "/memory": {
      try {
        const text = await getMemoryStats();
        await sock.sendMessage(jid, { text });
      } catch (e) {
        await sock.sendMessage(jid, { text: `⚠ Memory error: ${e.message}` });
      }
      return true;
    }

    case "/brain": {
      const query = args.join(" ").trim();
      if (!query) {
        await sock.sendMessage(jid, { text: "Usage: `/brain <search query>`\n\nSearches your Obsidian Brain vault." });
        return true;
      }
      await sock.sendMessage(jid, { text: `🔍 Searching brain vault for: _${query}_...` });
      try {
        const text = await searchVault(query);
        await sock.sendMessage(jid, { text });
      } catch (e) {
        await sock.sendMessage(jid, { text: `⚠ Vault search error: ${e.message}` });
      }
      return true;
    }

    case "/vault": {
      const sub = args[0]?.toLowerCase();
      if (sub === "reindex") {
        await sock.sendMessage(jid, { text: "⟳ Re-indexing vault..." });
        try {
          const text = await reindexVault();
          await sock.sendMessage(jid, { text });
        } catch (e) {
          await sock.sendMessage(jid, { text: `⚠ ${e.message}` });
        }
      } else {
        await sock.sendMessage(jid, { text: "*📔 Vault Commands*\n\n`/vault reindex` — Re-index Obsidian vault\n`/brain <query>` — Search vault" });
      }
      return true;
    }

    case "/projects": {
      try {
        const { data } = await api.get("/memory/search?q=project&n=10");
        if (!data.results?.length) {
          await sock.sendMessage(jid, { text: "No projects found in memory." });
          return true;
        }
        const lines = ["*📁 Recent Projects*\n"];
        for (const r of data.results.slice(0, 8)) {
          lines.push(`• ${r.content.slice(0, 100)}`);
        }
        await sock.sendMessage(jid, { text: lines.join("\n") });
      } catch (e) {
        await sock.sendMessage(jid, { text: `⚠ ${e.message}` });
      }
      return true;
    }

    case "/models": {
      try {
        const text = await getModels();
        await sock.sendMessage(jid, { text });
      } catch (e) {
        await sock.sendMessage(jid, { text: `⚠ ${e.message}` });
      }
      return true;
    }

    case "/recent": {
      try {
        const { data } = await api.get("/memory/recent?limit=5");
        if (!data.messages?.length) {
          await sock.sendMessage(jid, { text: "No recent messages in memory." });
          return true;
        }
        const lines = ["*💬 Recent Memory*\n"];
        for (const m of data.messages) {
          const role = m.role === "user" ? "You" : "JARVIS";
          lines.push(`*${role}:* ${m.content.slice(0, 100)}`);
        }
        await sock.sendMessage(jid, { text: lines.join("\n") });
      } catch (e) {
        await sock.sendMessage(jid, { text: `⚠ ${e.message}` });
      }
      return true;
    }

    case "/help": {
      await sock.sendMessage(jid, {
        text:
          `*🤖 JARVIS WhatsApp Commands*\n\n` +
          `*General:*\n` +
          `• /status — System stats (CPU, RAM, disk, battery)\n` +
          `• /memory — Memory & vault stats\n` +
          `• /brain <query> — Search Obsidian Brain vault\n` +
          `• /vault reindex — Re-index vault\n` +
          `• /projects — Recent projects\n` +
          `• /recent — Recent chat memory\n` +
          `• /models — List AI models\n` +
          `• /help — This menu\n\n` +
          `*Admin only:*\n` +
          `• /shell <cmd> — Run shell command\n` +
          `• /docker <subcmd> — Docker operations\n` +
          `• /git <path> — Git repos\n` +
          `• /open <path> — Open file/folder\n\n` +
          `💡 _Or just chat naturally — JARVIS will understand!_`,
      });
      return true;
    }

    default:
      return false;
  }
}
