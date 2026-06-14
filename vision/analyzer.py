"""JARVIS Vision Analyzer — screen understanding, OCR, and 'What am I looking at?'"""
from __future__ import annotations
import base64
import logging
import os
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger("jarvis.vision")


class VisionAnalyzer:
    def __init__(self) -> None:
        self._mss_ok = self._check("mss")
        self._pil_ok = self._check("PIL")
        self._ocr_ok = self._check_tesseract()

    def _check(self, module: str) -> bool:
        try:
            __import__(module)
            return True
        except ImportError:
            return False

    def _check_tesseract(self) -> bool:
        return subprocess.run(["which", "tesseract"], capture_output=True).returncode == 0

    def screenshot(self, monitor: int = 1) -> bytes | None:
        if not self._mss_ok:
            return None
        try:
            import mss
            import mss.tools
            with mss.mss() as sct:
                mon = sct.monitors[monitor] if monitor < len(sct.monitors) else sct.monitors[0]
                img = sct.grab(mon)
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                    mss.tools.to_png(img.rgb, img.size, output=f.name)
                    data = Path(f.name).read_bytes()
                    os.unlink(f.name)
                    return data
        except Exception as exc:
            logger.error("Screenshot error: %s", exc)
            return None

    def screenshot_b64(self, monitor: int = 1) -> str | None:
        data = self.screenshot(monitor)
        return base64.b64encode(data).decode() if data else None

    def save_screenshot(self, path: str, monitor: int = 1) -> bool:
        data = self.screenshot(monitor)
        if data:
            Path(path).write_bytes(data)
            return True
        return False

    def ocr_screenshot(self) -> str:
        data = self.screenshot()
        return self._ocr_bytes(data) if data else ""

    def ocr_file(self, path: str) -> str:
        try:
            data = Path(path).read_bytes()
            return self._ocr_bytes(data)
        except Exception as exc:
            return f"OCR error: {exc}"

    def _ocr_bytes(self, data: bytes) -> str:
        if not self._ocr_ok:
            return self._fallback_ocr(data)
        try:
            import pytesseract
            from PIL import Image
            import io
            img = Image.open(io.BytesIO(data))
            # Upscale small images for better OCR
            if img.width < 1000:
                img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
            text = pytesseract.image_to_string(img, config="--psm 11")
            return text.strip()
        except ImportError:
            return self._fallback_ocr(data)
        except Exception as exc:
            return f"OCR error: {exc}"

    def _fallback_ocr(self, data: bytes) -> str:
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                f.write(data)
                png = f.name
            out_base = png.replace(".png", "_out")
            subprocess.run(["tesseract", png, out_base], capture_output=True, timeout=30)
            txt_path = out_base + ".txt"
            if Path(txt_path).exists():
                text = Path(txt_path).read_text()
                os.unlink(png)
                os.unlink(txt_path)
                return text.strip()
        except Exception:
            pass
        return ""

    async def analyze_screen(self, brain, question: str = "What am I looking at?") -> str:
        ocr_text = self.ocr_screenshot()
        data = self.screenshot()

        prompt = f"""I'm taking a screenshot of Sai's screen and asking: {question}

OCR text extracted from the screen:
{ocr_text[:3000] if ocr_text else "(No text detected)"}

Based on the OCR text, describe:
1. What application/content is visible
2. What Sai is working on
3. Answer the question: {question}
4. Any suggestions or next steps

Be specific and reference what you can see."""

        return await brain.think(prompt)

    def get_window_info(self) -> str:
        try:
            r = subprocess.run(
                ["xdotool", "getactivewindow", "getwindowname"],
                capture_output=True, text=True, timeout=5,
            )
            return r.stdout.strip()
        except Exception:
            try:
                r = subprocess.run(
                    ["wmctrl", "-l"],
                    capture_output=True, text=True, timeout=5,
                )
                return r.stdout.strip()
            except Exception:
                return "Unknown window"

    def get_clipboard(self) -> str:
        try:
            r = subprocess.run(
                ["xclip", "-selection", "clipboard", "-o"],
                capture_output=True, text=True, timeout=5,
            )
            return r.stdout[:2000]
        except Exception:
            try:
                r = subprocess.run(
                    ["xsel", "--clipboard", "--output"],
                    capture_output=True, text=True, timeout=5,
                )
                return r.stdout[:2000]
            except Exception:
                return ""

    def status(self) -> dict:
        return {
            "screenshot": self._mss_ok,
            "ocr": self._ocr_ok,
            "pil": self._pil_ok,
        }
