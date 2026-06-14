// JARVIS WhatsApp Gateway — main entry point (Baileys ESM)
import makeWASocket, {
  useMultiFileAuthState,
  DisconnectReason,
  fetchLatestBaileysVersion,
  Browsers,
} from "@whiskeysockets/baileys";
import { Boom } from "@hapi/boom";
import qrcode from "qrcode-terminal";
import { mkdir } from "fs/promises";
import { join, dirname } from "path";
import { fileURLToPath } from "url";
import { CONFIG } from "./config.js";
import { logger } from "./logger.js";
import { handleMessage } from "./handlers/message.js";

const __dir = dirname(fileURLToPath(import.meta.url));
const SESSION_DIR = join(__dir, "session");
const LOGS_DIR = join(__dir, "../../logs");

// Ensure dirs exist
await mkdir(SESSION_DIR, { recursive: true });
await mkdir(LOGS_DIR, { recursive: true });
await mkdir(join(__dir, "media/tmp"), { recursive: true });

let reconnectCount = 0;
let sock = null;

async function connectToWhatsApp() {
  const { version, isLatest } = await fetchLatestBaileysVersion();
  logger.info(`Baileys v${version.join(".")}${isLatest ? " (latest)" : " (update available)"}`);

  const { state, saveCreds } = await useMultiFileAuthState(SESSION_DIR);

  const msgCache = new Map();

  sock = makeWASocket({
    version,
    auth: state,
    printQRInTerminal: false,
    browser: Browsers.ubuntu("JARVIS"),
    logger: { level: "silent", trace: () => {}, debug: () => {}, info: () => {}, warn: () => {}, error: () => {}, fatal: () => {}, child: () => ({ level: "silent", trace: () => {}, debug: () => {}, info: () => {}, warn: () => {}, error: () => {}, fatal: () => {} }) },
    getMessage: async (key) => msgCache.get(`${key.remoteJid}:${key.id}`)?.message || undefined,
    syncFullHistory: false,
    markOnlineOnConnect: true,
    connectTimeoutMs: 60000,
    keepAliveIntervalMs: 10000,
    retryRequestDelayMs: 250,
  });


  // QR code
  sock.ev.on("connection.update", async (update) => {
    const { connection, lastDisconnect, qr } = update;

    if (qr) {
      console.log("\n\n");
      console.log("════════════════════════════════════════════");
      console.log("         JARVIS WhatsApp Gateway");
      console.log("════════════════════════════════════════════");
      console.log("  Scan this QR code with WhatsApp:");
      console.log("");
      qrcode.generate(qr, { small: true });
      console.log("════════════════════════════════════════════\n");
      logger.info("QR code displayed — waiting for scan");
    }

    if (connection === "close") {
      const statusCode = (lastDisconnect?.error instanceof Boom)
        ? lastDisconnect.error.output.statusCode
        : null;

      const shouldReconnect = statusCode !== DisconnectReason.loggedOut;
      logger.warn("Connection closed", { statusCode, shouldReconnect });

      if (shouldReconnect && reconnectCount < CONFIG.MAX_RECONNECT) {
        reconnectCount++;
        const delay = CONFIG.RECONNECT_DELAY * Math.min(reconnectCount, 5);
        logger.info(`Reconnecting in ${delay}ms (attempt ${reconnectCount}/${CONFIG.MAX_RECONNECT})`);
        setTimeout(connectToWhatsApp, delay);
      } else if (statusCode === DisconnectReason.loggedOut) {
        logger.error("Logged out — delete session folder and restart to re-scan QR");
        console.log("\n⚠ Logged out! Delete session folder and restart:\n  rm -rf integrations/whatsapp/session && node integrations/whatsapp/index.js\n");
        process.exit(1);
      } else {
        logger.error("Max reconnect attempts reached. Exiting.");
        process.exit(1);
      }
    }

    if (connection === "open") {
      reconnectCount = 0;
      const me = sock.user;
      logger.info("Connected to WhatsApp", { jid: me?.id, name: me?.name });
      console.log(`\n✅ JARVIS WhatsApp connected as: ${me?.name} (${me?.id?.split(":")[0]})\n`);
      console.log("JARVIS is listening for messages...\n");
    }
  });

  // Save credentials on update
  sock.ev.on("creds.update", saveCreds);

  // Message handling + cache
  sock.ev.on("messages.upsert", async ({ messages, type }) => {
    for (const m of messages) {
      msgCache.set(`${m.key.remoteJid}:${m.key.id}`, m);
    }
    if (msgCache.size > 500) {
      const oldest = [...msgCache.keys()].slice(0, 100);
      oldest.forEach(k => msgCache.delete(k));
    }

    if (type !== "notify") return;
    for (const msg of messages) {
      try {
        await handleMessage(sock, msg);
      } catch (err) {
        logger.error("Unhandled message error", { err: err.message, stack: err.stack });
      }
    }
  });

  return sock;
}

// Graceful shutdown
process.on("SIGINT", async () => {
  logger.info("Shutting down JARVIS WhatsApp...");
  try {
    await sock?.end();
  } catch {}
  process.exit(0);
});

process.on("SIGTERM", async () => {
  logger.info("SIGTERM received, shutting down...");
  try {
    await sock?.end();
  } catch {}
  process.exit(0);
});

process.on("uncaughtException", (err) => {
  logger.error("Uncaught exception", { err: err.message, stack: err.stack });
});

process.on("unhandledRejection", (reason) => {
  logger.error("Unhandled rejection", { reason: String(reason) });
});

// Start
logger.info("Starting JARVIS WhatsApp Gateway...");
await connectToWhatsApp();
