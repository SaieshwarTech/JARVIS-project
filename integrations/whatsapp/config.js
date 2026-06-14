// JARVIS WhatsApp Gateway Config
export const CONFIG = {
  // JARVIS API
  JARVIS_API: "http://localhost:8765",

  // Your WhatsApp number (add yours after setup)
  ADMIN_NUMBERS: [
    // Add your number: "91XXXXXXXXXX@s.whatsapp.net"
    // Will be auto-set after first message
  ],

  // Session
  SESSION_DIR: "./session",
  SESSION_NAME: "jarvis-whatsapp",

  // Rate limiting
  RATE_LIMIT_MESSAGES: 30,    // per minute
  RATE_LIMIT_WINDOW: 60000,

  // Voice
  VOICE_TRANSCRIBE: true,
  WHISPER_CMD: "python3",

  // Logging
  LOG_FILE: "../../logs/whatsapp.log",
  LOG_LEVEL: "info",

  // Reconnect
  MAX_RECONNECT: 10,
  RECONNECT_DELAY: 3000,

  // Vault
  VAULT_PATH: "/home/saieshwar/Documents/Brain/sai-brain",

  // Bot identity
  BOT_NAME: "JARVIS",
  OWNER_NAME: "Sai",
};
