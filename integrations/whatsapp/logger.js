// JARVIS WhatsApp Logger
import { createWriteStream } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";

const __dir = dirname(fileURLToPath(import.meta.url));
const logPath = join(__dir, "../../logs/whatsapp.log");
const stream = createWriteStream(logPath, { flags: "a" });

function fmt(level, msg, data) {
  const line = JSON.stringify({
    ts: new Date().toISOString(),
    level,
    msg,
    ...(data && Object.keys(data).length ? { data } : {}),
  });
  stream.write(line + "\n");
  const color = { info: "\x1b[36m", warn: "\x1b[33m", error: "\x1b[31m", debug: "\x1b[90m" }[level] || "";
  const reset = "\x1b[0m";
  console.log(`${color}[JARVIS-WA] [${level.toUpperCase()}]${reset} ${msg}`, data ? JSON.stringify(data).slice(0, 200) : "");
}

export const logger = {
  info:  (msg, d) => fmt("info",  msg, d),
  warn:  (msg, d) => fmt("warn",  msg, d),
  error: (msg, d) => fmt("error", msg, d),
  debug: (msg, d) => fmt("debug", msg, d),
};
