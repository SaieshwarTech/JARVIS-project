// Main message router — text, commands, rate limiting
import { CONFIG } from "../config.js";
import { logger } from "../logger.js";
import { askJarvis } from "./jarvis_api.js";
import { handleCommand } from "../commands/index.js";
import { handleAdminCommand, isPendingConfirm, resolvePending } from "../commands/admin.js";
import { handleAudio, handleImage, handleDocument } from "./media.js";

// Rate limiting: jid → { count, windowStart }
const rateLimits = new Map();

function isRateLimited(jid) {
  const now = Date.now();
  const state = rateLimits.get(jid) || { count: 0, windowStart: now };

  if (now - state.windowStart > CONFIG.RATE_LIMIT_WINDOW) {
    rateLimits.set(jid, { count: 1, windowStart: now });
    return false;
  }

  if (state.count >= CONFIG.RATE_LIMIT_MESSAGES) return true;

  state.count++;
  rateLimits.set(jid, state);
  return false;
}

function isAdmin(jid) {
  if (!CONFIG.ADMIN_NUMBERS.length) return true; // No admins configured = allow all (first-run mode)
  return CONFIG.ADMIN_NUMBERS.includes(jid) || CONFIG.ADMIN_NUMBERS.some(n => jid.startsWith(n.replace("@s.whatsapp.net", "")));
}

function extractText(msg) {
  return (
    msg.message?.conversation ||
    msg.message?.extendedTextMessage?.text ||
    msg.message?.imageMessage?.caption ||
    msg.message?.documentMessage?.caption ||
    ""
  );
}

function getMessageType(msg) {
  if (msg.message?.audioMessage || msg.message?.pttMessage) return "audio";
  if (msg.message?.imageMessage) return "image";
  if (msg.message?.documentMessage) return "document";
  if (msg.message?.conversation || msg.message?.extendedTextMessage) return "text";
  return "unknown";
}

export async function handleMessage(sock, msg) {
  const jid = msg.key.remoteJid;
  const fromMe = msg.key.fromMe;

  // Skip own messages and status broadcasts
  if (fromMe || jid === "status@broadcast") return;

  const text = extractText(msg).trim();
  const msgType = getMessageType(msg);
  const admin = isAdmin(jid);

  logger.info("Message received", { jid, type: msgType, textPreview: text.slice(0, 50), admin });

  // Rate limiting
  if (isRateLimited(jid)) {
    await sock.sendMessage(jid, {
      text: "⚠ You're sending too many messages. Please wait a moment.",
    });
    return;
  }

  // Check for pending admin confirmation (yes/no)
  if (admin && isPendingConfirm(jid, text.toLowerCase())) {
    await resolvePending(jid, text.toLowerCase(), sock);
    return;
  }

  // Route by message type
  if (msgType === "audio") {
    await handleAudio(sock, msg);
    return;
  }

  if (msgType === "image") {
    await handleImage(sock, msg, text);
    return;
  }

  if (msgType === "document") {
    await handleDocument(sock, msg, text);
    return;
  }

  if (!text) return;

  // Command routing (starts with /)
  if (text.startsWith("/")) {
    const parts = text.split(/\s+/);
    const cmd = parts[0].toLowerCase();
    const args = parts.slice(1);

    // Admin commands
    const adminCmds = ["/shell", "/docker", "/git", "/open"];
    if (adminCmds.includes(cmd)) {
      if (!admin) {
        await sock.sendMessage(jid, { text: "🚫 Admin access required." });
        logger.warn("Unauthorized admin command attempt", { jid, cmd });
        return;
      }
      await handleAdminCommand(cmd, args, sock, msg);
      return;
    }

    // User commands
    const handled = await handleCommand(cmd, args, sock, msg);
    if (!handled) {
      await sock.sendMessage(jid, { text: `Unknown command: \`${cmd}\`\n\nType \`/help\` to see available commands.` });
    }
    return;
  }

  // Natural language → JARVIS
  await sock.sendMessage(jid, { react: { text: "🤔", key: msg.key } });

  try {
    const response = await askJarvis(text);
    await sock.sendMessage(jid, { text: response });
    await sock.sendMessage(jid, { react: { text: "✅", key: msg.key } });
  } catch (err) {
    logger.error("JARVIS processing error", { err: err.message });
    await sock.sendMessage(jid, { react: { text: "❌", key: msg.key } });
    await sock.sendMessage(jid, { text: `⚠ Error: ${err.message}` });
  }
}
