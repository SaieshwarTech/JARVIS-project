"""JARVIS Vision — screen capture, OCR, and analysis"""
from __future__ import annotations
import base64
import logging
import tempfile
from pathlib import Path

logger = logging.getLogger("jarvis.vision")


class ScreenReader:
    def __init__(self) -> None:
        self._mss = None
        self._pil = None
        try:
            import mss
            self._mss = mss
        except ImportError:
            logger.warning("mss not installed — screen capture disabled")

    def screenshot(self, monitor: int = 1) -> bytes | None:
        if not self._mss:
            return None
        try:
            with self._mss.mss() as sct:
                mon = sct.monitors[monitor]
                img = sct.grab(mon)
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                    self._mss.tools.to_png(img.rgb, img.size, output=f.name)
                    return Path(f.name).read_bytes()
        except Exception as exc:
            logger.error("Screenshot error: %s", exc)
            return None

    def screenshot_b64(self, monitor: int = 1) -> str | None:
        data = self.screenshot(monitor)
        return base64.b64encode(data).decode() if data else None

    def ocr(self, image_path: str | None = None, image_bytes: bytes | None = None) -> str:
        try:
            import pytesseract
            from PIL import Image
            if image_path:
                img = Image.open(image_path)
            elif image_bytes:
                import io
                img = Image.open(io.BytesIO(image_bytes))
            else:
                ss = self.screenshot()
                if not ss:
                    return ""
                import io
                img = Image.open(io.BytesIO(ss))
            text = pytesseract.image_to_string(img)
            return text.strip()
        except ImportError:
            logger.warning("pytesseract or PIL not installed")
            return ""
        except Exception as exc:
            logger.error("OCR error: %s", exc)
            return ""

    def read_screen(self) -> str:
        return self.ocr()

    def capture_and_save(self, path: str) -> bool:
        data = self.screenshot()
        if data:
            Path(path).write_bytes(data)
            return True
        return False
