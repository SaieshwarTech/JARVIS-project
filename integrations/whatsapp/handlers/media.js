// Media handler — voice notes, images, documents
import { writeFile, unlink, mkdir } from "fs/promises";
import { join, dirname } from "path";
import { fileURLToPath } from "url";
import { execSync } from "child_process";
import { downloadMediaMessage } from "@whiskeysockets/baileys";
import { askJarvis } from "./jarvis_api.js";
import { logger } from "../logger.js";
import axios from "axios";
import FormData from "form-data";
import { createReadStream } from "fs";

const __dir = dirname(fileURLToPath(import.meta.url));
const TMP = join(__dir, "../media/tmp");

// Ensure tmp dir exists
await mkdir(TMP, { recursive: true });

export async function handleAudio(sock, msg) {
  const jid = msg.key.remoteJid;

  try {
    await sock.sendMessage(jid, { text: "🎙 Transcribing voice note..." });

    const buffer = await downloadMediaMessage(msg, "buffer", {});
    const audioPath = join(TMP, `voice_${Date.now()}.ogg`);
    const wavPath = audioPath.replace(".ogg", ".wav");

    await writeFile(audioPath, buffer);

    // Convert ogg to wav for whisper
    try {
      execSync(`ffmpeg -y -i "${audioPath}" -ar 16000 -ac 1 "${wavPath}" 2>/dev/null`);
    } catch {
      // ffmpeg might not be installed — try with original
      await unlink(audioPath).catch(() => {});
      await sock.sendMessage(jid, { text: "⚠ Voice transcription requires ffmpeg. Install: `sudo apt install ffmpeg`" });
      return;
    }

    // Whisper transcription
    let transcript = "";
    try {
      transcript = execSync(
        `python3 -c "import whisper; m=whisper.load_model('base'); r=m.transcribe('${wavPath}'); print(r['text'])"`,
        { timeout: 60000, encoding: "utf8" }
      ).trim();
    } catch (e) {
      logger.error("Whisper transcription failed", { err: e.message });
      await sock.sendMessage(jid, { text: "⚠ Transcription failed. Try text instead." });
      return;
    } finally {
      await unlink(audioPath).catch(() => {});
      await unlink(wavPath).catch(() => {});
    }

    if (!transcript) {
      await sock.sendMessage(jid, { text: "⚠ Could not transcribe voice note (empty result)." });
      return;
    }

    await sock.sendMessage(jid, { text: `📝 _"${transcript}"_` });

    // Send to JARVIS
    const response = await askJarvis(transcript);
    await sock.sendMessage(jid, { text: response });
  } catch (err) {
    logger.error("Audio handler error", { err: err.message });
    await sock.sendMessage(jid, { text: `⚠ Audio processing error: ${err.message}` });
  }
}

export async function handleImage(sock, msg, caption) {
  const jid = msg.key.remoteJid;

  try {
    await sock.sendMessage(jid, { text: "🔍 Analyzing image..." });

    const buffer = await downloadMediaMessage(msg, "buffer", {});
    const imgPath = join(TMP, `img_${Date.now()}.jpg`);
    await writeFile(imgPath, buffer);

    let analysisText;
    try {
      // Use JARVIS vision API with the image
      const form = new FormData();
      form.append("image", createReadStream(imgPath), { filename: "image.jpg", contentType: "image/jpeg" });

      // Try the vision endpoint (uses OCR + analysis)
      const question = caption || "Describe this image in detail. What do you see? Any text, code, or important information?";

      // First do OCR on it
      let ocrText = "";
      try {
        ocrText = execSync(
          `python3 -c "from PIL import Image; import pytesseract; img=Image.open('${imgPath}'); print(pytesseract.image_to_string(img))"`,
          { encoding: "utf8", timeout: 30000 }
        ).trim();
      } catch {
        // pytesseract not available, skip OCR
      }

      if (ocrText && ocrText.length > 20) {
        analysisText = await askJarvis(
          `I'm looking at an image. The text extracted from it reads:\n\n${ocrText}\n\nUser's question: ${question}`
        );
      } else {
        analysisText = await askJarvis(
          `The user shared an image${caption ? ` with caption: "${caption}"` : ""}. ` +
          `I cannot directly see it, but please acknowledge the image and ask them to describe what they need help with regarding it.`
        );
      }
    } finally {
      await unlink(imgPath).catch(() => {});
    }

    await sock.sendMessage(jid, { text: analysisText });
  } catch (err) {
    logger.error("Image handler error", { err: err.message });
    await sock.sendMessage(jid, { text: `⚠ Image analysis error: ${err.message}` });
  }
}

export async function handleDocument(sock, msg, caption) {
  const jid = msg.key.remoteJid;
  const msgContent = msg.message?.documentMessage;
  const fileName = msgContent?.fileName || "document";
  const mimeType = msgContent?.mimetype || "";

  await sock.sendMessage(jid, { text: `📄 Received: \`${fileName}\`\n\nProcessing...` });

  try {
    const buffer = await downloadMediaMessage(msg, "buffer", {});
    const docPath = join(TMP, `doc_${Date.now()}_${fileName}`);
    await writeFile(docPath, buffer);

    let content = "";

    if (mimeType.includes("pdf") || fileName.endsWith(".pdf")) {
      try {
        content = execSync(`python3 -c "
import sys
try:
    import pdfplumber
    with pdfplumber.open('${docPath}') as pdf:
        text = '\\n'.join(p.extract_text() or '' for p in pdf.pages[:5])
    print(text[:3000])
except ImportError:
    try:
        import PyPDF2
        with open('${docPath}', 'rb') as f:
            r = PyPDF2.PdfReader(f)
            print('\\n'.join(p.extract_text() or '' for p in r.pages[:5]))
    except:
        print('')
"`, { encoding: "utf8", timeout: 30000 }).trim();
      } catch {
        content = "";
      }
    } else if (fileName.match(/\.(txt|md|py|js|ts|json|yaml|yml|sh|css|html)$/)) {
      content = buffer.toString("utf8").slice(0, 3000);
    }

    await unlink(docPath).catch(() => {});

    if (content) {
      const question = caption || `Analyze this ${fileName}. Summarize the key points.`;
      const response = await askJarvis(`File: ${fileName}\n\nContent:\n${content}\n\nUser request: ${question}`);
      await sock.sendMessage(jid, { text: response });
    } else {
      await sock.sendMessage(jid, {
        text: `📄 \`${fileName}\` received. I can analyze: .txt, .md, .py, .js, .json, .pdf files.\n\nWhat would you like to know about it?`,
      });
    }
  } catch (err) {
    logger.error("Document handler error", { err: err.message });
    await sock.sendMessage(jid, { text: `⚠ Document error: ${err.message}` });
  }
}
