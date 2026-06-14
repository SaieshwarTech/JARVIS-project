"""JARVIS Desktop Application — Full Premium UI"""
from __future__ import annotations
import asyncio
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, QSize, QPropertyAnimation,
    QEasingCurve, QPoint, QRect, QUrl, pyqtProperty
)
from PyQt6.QtGui import (
    QFont, QColor, QPainter, QLinearGradient, QPalette,
    QTextCursor, QIcon, QPixmap, QPen, QBrush, QRadialGradient,
    QKeySequence, QShortcut, QFontDatabase, QAction
)
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QFrame, QSplitter,
    QScrollArea, QProgressBar, QSystemTrayIcon, QMenu, QSizePolicy,
    QGraphicsDropShadowEffect, QStackedWidget, QListWidget,
    QListWidgetItem, QTreeWidget, QTreeWidgetItem, QTabWidget,
    QSlider, QCheckBox, QComboBox, QGroupBox, QGridLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QSplashScreen,
    QSpinBox, QTextBrowser, QToolBar, QStatusBar, QDialog,
    QDialogButtonBox
)

# ── Palette ────────────────────────────────────────────────────────
BG       = "#080d1a"
BG2      = "#0c1220"
PANEL    = "#111827"
CARD     = "#1a2035"
CARD2    = "#1e2a40"
BORDER   = "#1e2d45"
ACCENT   = "#00d4ff"
ACCENT2  = "#0099cc"
ACCENT3  = "#003355"
GREEN    = "#00ff9d"
RED      = "#ff4757"
ORANGE   = "#ffa502"
PURPLE   = "#a855f7"
PINK     = "#ec4899"
TEXT     = "#e2e8f0"
TEXT2    = "#64748b"
TEXT3    = "#94a3b8"
GLOW     = "rgba(0,212,255,0.08)"

QSS = f"""
* {{ font-family: 'JetBrains Mono', 'Fira Code', 'Ubuntu Mono', 'Consolas', monospace; }}
QMainWindow, QDialog {{ background: {BG}; color: {TEXT}; }}
QWidget {{ background: transparent; color: {TEXT}; font-size: 13px; }}
QWidget#root {{ background: {BG}; }}
QWidget#sidebar {{ background: {BG2}; border-right: 1px solid {BORDER}; }}
QWidget#panel {{ background: {PANEL}; }}
QWidget#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 14px; }}
QFrame#divider {{ background: {BORDER}; max-height: 1px; }}

/* Scrollbars */
QScrollBar:vertical {{ background: {BG2}; width: 5px; border-radius: 3px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 3px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: {BG2}; height: 5px; }}
QScrollBar::handle:horizontal {{ background: {BORDER}; border-radius: 3px; }}

/* Text */
QLabel {{ color: {TEXT}; background: transparent; }}
QLabel#title {{ color: {TEXT}; font-size: 18px; font-weight: bold; letter-spacing: 1px; }}
QLabel#subtitle {{ color: {TEXT2}; font-size: 11px; letter-spacing: 2px; text-transform: uppercase; }}
QLabel#accent {{ color: {ACCENT}; }}
QLabel#green {{ color: {GREEN}; }}
QLabel#red {{ color: {RED}; }}

/* Inputs */
QLineEdit {{
    background: {CARD}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 20px; padding: 10px 18px; font-size: 14px;
}}
QLineEdit:focus {{ border: 1.5px solid {ACCENT}; background: {CARD2}; }}
QLineEdit::placeholder {{ color: {TEXT2}; }}

QTextEdit {{
    background: {CARD}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 10px; padding: 10px; font-size: 13px;
    selection-background-color: {ACCENT3};
}}

/* Buttons */
QPushButton {{
    background: {CARD}; color: {TEXT3}; border: 1px solid {BORDER};
    border-radius: 8px; padding: 7px 16px; font-size: 12px;
}}
QPushButton:hover {{ background: {CARD2}; color: {TEXT}; border-color: {ACCENT}; }}
QPushButton:pressed {{ background: {ACCENT3}; }}
QPushButton#primary {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {ACCENT},stop:1 #0077aa);
    color: #000; font-weight: bold; border: none; border-radius: 22px;
    padding: 11px 28px; font-size: 13px;
}}
QPushButton#primary:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #33ddff,stop:1 #0099cc); }}
QPushButton#icon_btn {{
    background: transparent; color: {TEXT2}; border: none;
    border-radius: 8px; padding: 8px; font-size: 16px; min-width: 36px;
}}
QPushButton#icon_btn:hover {{ background: {CARD}; color: {ACCENT}; }}
QPushButton#danger {{ background: {RED}22; color: {RED}; border: 1px solid {RED}44; }}
QPushButton#danger:hover {{ background: {RED}44; }}
QPushButton#success {{ background: {GREEN}22; color: {GREEN}; border: 1px solid {GREEN}44; }}

/* Nav */
QListWidget {{
    background: transparent; border: none; color: {TEXT};
    outline: none; padding: 8px 4px;
}}
QListWidget::item {{
    padding: 10px 12px; border-radius: 10px; margin: 1px 6px;
    color: {TEXT2}; font-size: 13px;
}}
QListWidget::item:hover {{ background: {CARD}; color: {TEXT}; }}
QListWidget::item:selected {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {ACCENT}22,stop:1 transparent);
    color: {ACCENT}; border-left: 2px solid {ACCENT};
}}

/* Progress bars */
QProgressBar {{
    background: {BG2}; border: none; border-radius: 4px;
    height: 6px; text-align: center; color: transparent;
}}
QProgressBar::chunk {{ border-radius: 4px; }}
QProgressBar#cpu::chunk {{ background: {ACCENT}; }}
QProgressBar#ram::chunk {{ background: {GREEN}; }}
QProgressBar#disk::chunk {{ background: {ORANGE}; }}
QProgressBar#bat::chunk {{ background: {PINK}; }}

/* Tables */
QTableWidget {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px;
    gridline-color: {BORDER}; color: {TEXT}; font-size: 12px;
}}
QTableWidget::item {{ padding: 6px 10px; border: none; }}
QTableWidget::item:selected {{ background: {ACCENT}22; color: {TEXT}; }}
QHeaderView::section {{
    background: {CARD2}; color: {TEXT2}; padding: 8px 10px;
    border: none; border-bottom: 1px solid {BORDER};
    font-size: 11px; letter-spacing: 1px;
}}

/* Combo */
QComboBox {{
    background: {CARD}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 8px; padding: 6px 12px; font-size: 12px;
}}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: {CARD2}; border: 1px solid {BORDER};
    color: {TEXT}; selection-background-color: {ACCENT}33;
}}

/* Tabs */
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 10px; background: {CARD}; }}
QTabBar::tab {{
    background: {CARD2}; color: {TEXT2}; padding: 8px 18px;
    border-radius: 8px 8px 0 0; margin-right: 2px;
    font-size: 12px;
}}
QTabBar::tab:selected {{ background: {ACCENT}22; color: {ACCENT}; }}

/* Tooltip */
QToolTip {{
    background: {CARD2}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 4px 8px; font-size: 12px;
}}

/* Status bar */
QStatusBar {{ background: {BG2}; color: {TEXT2}; border-top: 1px solid {BORDER}; font-size: 11px; }}
"""


# ── Worker Thread ──────────────────────────────────────────────────
class Worker(QThread):
    result = pyqtSignal(str)
    error  = pyqtSignal(str)
    chunk  = pyqtSignal(str)

    def __init__(self, jarvis, msg: str, stream: bool = False) -> None:
        super().__init__()
        self._j = jarvis
        self._msg = msg
        self._stream = stream

    def run(self) -> None:
        loop = asyncio.new_event_loop()
        try:
            if self._stream:
                # Stream not yet implemented in Qt — use regular for now
                resp = loop.run_until_complete(self._j.process(self._msg))
                self.result.emit(resp)
            else:
                resp = loop.run_until_complete(self._j.process(self._msg))
                self.result.emit(resp)
        except Exception as exc:
            self.error.emit(str(exc))
        finally:
            loop.close()


class IndexWorker(QThread):
    done = pyqtSignal(dict)
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
    def run(self):
        result = self._j.index_vault()
        self.done.emit(result)


class GreetWorker(QThread):
    done = pyqtSignal(str)
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
    def run(self):
        loop = asyncio.new_event_loop()
        try:
            r = loop.run_until_complete(self._j.greet())
            self.done.emit(r)
        except Exception as exc:
            self.done.emit("JARVIS online. Ready, Sai.")
        finally:
            loop.close()


class MicWorker(QThread):
    """Records from mic until stop() is called, then transcribes with Whisper."""
    transcript = pyqtSignal(str)
    error      = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def run(self):
        try:
            import pyaudio, wave, tempfile, os, whisper
        except ImportError as e:
            self.error.emit(f"Missing dependency: {e}\nInstall: pip install pyaudio openai-whisper")
            return

        RATE, CHUNK, CHANNELS = 16000, 1024, 1
        frames = []

        try:
            pa = pyaudio.PyAudio()
            stream = pa.open(format=pyaudio.paInt16, channels=CHANNELS,
                             rate=RATE, input=True, frames_per_buffer=CHUNK)
        except Exception as e:
            self.error.emit(f"Mic error: {e}")
            return

        self._stop.clear()
        while not self._stop.is_set():
            try:
                frames.append(stream.read(CHUNK, exception_on_overflow=False))
            except Exception:
                break

        stream.stop_stream()
        stream.close()
        pa.terminate()

        if not frames:
            return

        # Save to temp wav
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        wf = wave.open(tmp.name, "wb")
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(pa.get_sample_size(pyaudio.paInt16))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames))
        wf.close()

        try:
            model = whisper.load_model("base")
            result = model.transcribe(tmp.name)
            text = result["text"].strip()
            if text:
                self.transcript.emit(text)
            else:
                self.error.emit("Didn't catch that — try again.")
        except Exception as e:
            self.error.emit(f"Transcription error: {e}")
        finally:
            os.unlink(tmp.name)


# ── Custom Widgets ──────────────────────────────────────────────────
class GlowDot(QWidget):
    def __init__(self, color: str = GREEN, size: int = 8, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self._size = size
        self.setFixedSize(size + 6, size + 6)

    def set_color(self, color: str):
        self._color = QColor(color)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Glow
        glow = QRadialGradient(self._size // 2 + 3, self._size // 2 + 3, self._size)
        glow.setColorAt(0, QColor(self._color.red(), self._color.green(), self._color.blue(), 80))
        glow.setColorAt(1, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(glow))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, self._size + 6, self._size + 6)
        # Core
        p.setBrush(QBrush(self._color))
        p.drawEllipse(3, 3, self._size, self._size)


class MetricCard(QWidget):
    def __init__(self, label: str, color: str = ACCENT, bar_id: str = "cpu"):
        super().__init__()
        self._color = color
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)

        self._lbl = QLabel(label)
        self._lbl.setStyleSheet(f"color:{TEXT2};font-size:10px;letter-spacing:2px;")

        row = QHBoxLayout()
        self._val = QLabel("0")
        self._val.setStyleSheet(f"color:{color};font-size:26px;font-weight:bold;")
        self._unit = QLabel("%")
        self._unit.setStyleSheet(f"color:{TEXT2};font-size:12px;margin-top:10px;")
        self._sub = QLabel("")
        self._sub.setStyleSheet(f"color:{TEXT2};font-size:10px;")
        row.addWidget(self._val)
        row.addWidget(self._unit)
        row.addStretch()
        row.addWidget(self._sub)

        self._bar = QProgressBar()
        self._bar.setObjectName(bar_id)
        self._bar.setMaximum(100)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(4)

        layout.addWidget(self._lbl)
        layout.addLayout(row)
        layout.addWidget(self._bar)
        self.setStyleSheet(f"background:{CARD};border:1px solid {BORDER};border-radius:14px;")

    def update(self, val: int | float, sub: str = ""):
        self._val.setText(str(int(val)))
        self._bar.setValue(int(min(100, val)))
        if sub:
            self._sub.setText(sub)


class ChatBubble(QFrame):
    def __init__(self, role: str, content: str):
        super().__init__()
        is_user = role in ("user", "user_voice")
        voice_tag = " 🎤" if role == "user_voice" else ""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 3, 8, 3)

        bubble = QFrame()
        bubble.setMaximumWidth(740)

        inner = QVBoxLayout(bubble)
        inner.setContentsMargins(14, 10, 14, 10)
        inner.setSpacing(5)

        who = "You" + voice_tag if is_user else "⬡ JARVIS"
        role_lbl = QLabel(who)
        role_lbl.setStyleSheet(
            f"color:{'#555' if is_user else ACCENT};font-size:10px;font-weight:bold;letter-spacing:1.5px;"
        )

        txt = QTextBrowser()
        txt.setMarkdown(content)
        txt.setReadOnly(True)
        txt.setStyleSheet(f"""
            QTextBrowser {{
                background: transparent; border: none;
                color: {TEXT}; font-size: 13.5px; line-height: 1.6;
            }}
        """)
        txt.document().setDocumentMargin(0)
        txt.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        txt.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Dynamic height
        txt.document().documentLayout().documentSizeChanged.connect(
            lambda s: txt.setFixedHeight(min(int(s.height()) + 4, 600))
        )

        inner.addWidget(role_lbl)
        inner.addWidget(txt)

        if is_user:
            bubble.setStyleSheet(
                f"background:{CARD2};border-radius:16px 4px 16px 16px;border:1px solid {BORDER};"
            )
            layout.addStretch()
            layout.addWidget(bubble)
        else:
            bubble.setStyleSheet(
                f"background:{CARD};border-radius:4px 16px 16px 16px;"
                f"border:1px solid {ACCENT}22;"
            )
            layout.addWidget(bubble)
            layout.addStretch()


class VoiceIndicator(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(200, 40)
        self._active = False
        self._bars = [0.2, 0.5, 0.8, 0.5, 0.3, 0.7, 0.4, 0.6, 0.3, 0.5]
        self._phase = 0
        self._timer = QTimer()
        self._timer.timeout.connect(self._animate)

    def set_active(self, active: bool):
        self._active = active
        if active:
            self._timer.start(80)
        else:
            self._timer.stop()
            self.update()

    def _animate(self):
        import math
        self._phase += 0.3
        self._bars = [
            0.2 + 0.7 * abs(math.sin(self._phase + i * 0.5))
            for i in range(10)
        ]
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        bar_w = 8
        gap = (w - len(self._bars) * bar_w) // (len(self._bars) + 1)
        color = QColor(ACCENT if self._active else BORDER)
        p.setBrush(QBrush(color))
        p.setPen(Qt.PenStyle.NoPen)
        for i, amp in enumerate(self._bars):
            x = gap + i * (bar_w + gap)
            bh = max(4, int(amp * h * 0.85))
            y = (h - bh) // 2
            p.drawRoundedRect(x, y, bar_w, bh, 3, 3)


# ── Chat Panel ─────────────────────────────────────────────────────
class ChatPanel(QWidget):
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
        self._workers: list[Worker] = []
        self._mic_worker: MicWorker | None = None
        self._mic_active = False
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Top bar
        bar = QWidget()
        bar.setFixedHeight(52)
        bar.setStyleSheet(f"background:{BG2};border-bottom:1px solid {BORDER};")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(20, 0, 20, 0)

        self._voice_dot = GlowDot(GREEN)
        bl.addWidget(self._voice_dot)
        bl.addSpacing(8)

        title = QLabel("JARVIS Chat")
        title.setStyleSheet(f"color:{TEXT};font-size:14px;font-weight:bold;letter-spacing:1px;")
        bl.addWidget(title)
        bl.addStretch()

        self._voice_ind = VoiceIndicator()
        bl.addWidget(self._voice_ind)
        bl.addSpacing(12)

        self._status_lbl = QLabel("Ready")
        self._status_lbl.setStyleSheet(f"color:{GREEN};font-size:11px;")
        bl.addWidget(self._status_lbl)

        clear_btn = QPushButton("⊘ Clear")
        clear_btn.setObjectName("icon_btn")
        clear_btn.clicked.connect(self._clear_chat)
        bl.addWidget(clear_btn)

        root.addWidget(bar)

        # Chat scroll area
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet(f"background:{BG};border:none;")
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._chat_w = QWidget()
        self._chat_w.setStyleSheet(f"background:{BG};")
        self._chat_l = QVBoxLayout(self._chat_w)
        self._chat_l.setContentsMargins(20, 20, 20, 20)
        self._chat_l.setSpacing(10)
        self._chat_l.addStretch()
        self._scroll.setWidget(self._chat_w)
        root.addWidget(self._scroll, 1)

        # Thinking indicator
        self._thinking = QLabel("⟳  JARVIS is reasoning...")
        self._thinking.setStyleSheet(
            f"color:{ACCENT};font-size:12px;padding:8px 24px;font-style:italic;"
        )
        self._thinking.hide()
        root.addWidget(self._thinking)

        # Input
        input_w = QWidget()
        input_w.setFixedHeight(76)
        input_w.setStyleSheet(f"background:{BG2};border-top:1px solid {BORDER};")
        il = QHBoxLayout(input_w)
        il.setContentsMargins(16, 14, 16, 14)
        il.setSpacing(10)

        self._input = QLineEdit()
        self._input.setPlaceholderText("Ask JARVIS anything... or say 'Hey Jarvis'")
        self._input.returnPressed.connect(self._send)

        self._send_btn = QPushButton("Send  ↵")
        self._send_btn.setObjectName("primary")
        self._send_btn.setFixedWidth(110)
        self._send_btn.clicked.connect(self._send)

        screen_btn = QPushButton("📷")
        screen_btn.setObjectName("icon_btn")
        screen_btn.setToolTip("Analyze screen")
        screen_btn.clicked.connect(self._analyze_screen)

        self._mic_btn = QPushButton("🎤")
        self._mic_btn.setObjectName("icon_btn")
        self._mic_btn.setToolTip("Hold to talk / click to start–stop recording")
        self._mic_btn.setCheckable(True)
        self._mic_btn.setFixedWidth(44)
        self._mic_btn.clicked.connect(self._toggle_mic)

        il.addWidget(self._input)
        il.addWidget(self._mic_btn)
        il.addWidget(screen_btn)
        il.addWidget(self._send_btn)
        root.addWidget(input_w)

    def _send(self, text: str | None = None):
        msg = (text or self._input.text()).strip()
        if not msg or not self._j:
            return
        self._input.clear()
        self._add_bubble("user", msg)
        self._set_thinking(True)
        self._send_btn.setEnabled(False)
        w = Worker(self._j, msg)
        w.result.connect(self._on_result)
        w.error.connect(self._on_error)
        self._workers.append(w)
        w.start()

    def send_voice(self, text: str):
        self._add_bubble("user_voice", text)
        self._set_thinking(True)
        self._send_btn.setEnabled(False)
        w = Worker(self._j, text)
        w.result.connect(self._on_result)
        w.error.connect(self._on_error)
        self._workers.append(w)
        w.start()

    def _analyze_screen(self):
        self._add_bubble("user", "📷 Analyzing current screen...")
        self._set_thinking(True)
        w = Worker(self._j, "Take a screenshot and analyze what I'm currently looking at on my screen. Describe what you see and what I'm working on.")
        w.result.connect(self._on_result)
        w.error.connect(self._on_error)
        self._workers.append(w)
        w.start()

    def _toggle_mic(self):
        if not self._mic_active:
            self._start_recording()
        else:
            self._stop_recording()

    def _start_recording(self):
        self._mic_active = True
        self._mic_btn.setText("⏹")
        self._mic_btn.setToolTip("Recording... click to stop")
        self._mic_btn.setStyleSheet(f"background:#ff4444;color:white;border-radius:6px;font-size:16px;")
        self._status_lbl.setText("🔴 Recording...")
        self._mic_worker = MicWorker()
        self._mic_worker.transcript.connect(self._on_transcript)
        self._mic_worker.error.connect(self._on_mic_error)
        self._mic_worker.finished.connect(self._on_mic_done)
        self._mic_worker.start()

    def _stop_recording(self):
        if self._mic_worker and self._mic_worker.isRunning():
            self._mic_btn.setText("⏳")
            self._mic_btn.setStyleSheet(f"background:#ff8800;color:white;border-radius:6px;font-size:16px;")
            self._status_lbl.setText("⟳ Transcribing...")
            self._mic_worker.stop()

    def _on_mic_done(self):
        self._mic_active = False
        self._mic_btn.setText("🎤")
        self._mic_btn.setChecked(False)
        self._mic_btn.setStyleSheet("")
        self._mic_btn.setToolTip("Hold to talk / click to start–stop recording")
        self._status_lbl.setText("Ready")

    def _on_transcript(self, text: str):
        self.send_voice(text)

    def _on_mic_error(self, err: str):
        self._status_lbl.setText("Mic error")
        self._add_bubble("assistant", f"⚠ {err}")

    def _on_result(self, text: str):
        self._set_thinking(False)
        self._send_btn.setEnabled(True)
        self._add_bubble("assistant", text)
        # Speak the response
        if self._j and hasattr(self._j, "speaker") and self._j.speaker:
            threading.Thread(target=self._j.speaker.say, args=(text,), daemon=True).start()

    def _on_error(self, err: str):
        self._set_thinking(False)
        self._send_btn.setEnabled(True)
        self._add_bubble("assistant", f"⚠ Error: {err}")

    def _add_bubble(self, role: str, content: str):
        b = ChatBubble(role, content)
        self._chat_l.insertWidget(self._chat_l.count() - 1, b)
        QTimer.singleShot(60, self._scroll_bottom)

    def _scroll_bottom(self):
        sb = self._scroll.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _set_thinking(self, on: bool):
        if on:
            self._thinking.show()
            self._status_lbl.setText("Thinking...")
            self._status_lbl.setStyleSheet(f"color:{ORANGE};font-size:11px;")
        else:
            self._thinking.hide()
            self._status_lbl.setText("Ready")
            self._status_lbl.setStyleSheet(f"color:{GREEN};font-size:11px;")

    def _clear_chat(self):
        while self._chat_l.count() > 1:
            item = self._chat_l.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def set_voice_active(self, active: bool):
        self._voice_ind.set_active(active)
        if active:
            self._voice_dot.set_color(ACCENT)
        else:
            self._voice_dot.set_color(GREEN)

    def add_greeting(self, text: str):
        self._add_bubble("assistant", text)


# ── Dashboard Panel ─────────────────────────────────────────────────
class DashboardPanel(QWidget):
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(20)

        # Header
        hdr = QHBoxLayout()
        t = QLabel("System Dashboard")
        t.setObjectName("title")
        sub = QLabel("Real-time system intelligence")
        sub.setStyleSheet(f"color:{TEXT2};font-size:11px;")
        hdr.addWidget(t)
        hdr.addStretch()
        hdr.addWidget(sub)
        root.addLayout(hdr)

        # Metric cards
        cards = QHBoxLayout()
        cards.setSpacing(12)
        self._cpu  = MetricCard("CPU", ACCENT, "cpu")
        self._ram  = MetricCard("MEMORY", GREEN, "ram")
        self._disk = MetricCard("DISK", ORANGE, "disk")
        self._bat  = MetricCard("BATTERY", PINK, "bat")
        for c in [self._cpu, self._ram, self._disk, self._bat]:
            cards.addWidget(c)
        root.addLayout(cards)

        # Quick actions
        qa_lbl = QLabel("QUICK ACTIONS")
        qa_lbl.setObjectName("subtitle")
        root.addWidget(qa_lbl)

        qa = QHBoxLayout()
        qa.setSpacing(10)
        actions = [
            ("💻  VS Code",     "open vscode"),
            ("🐙  Git Status",  "show git status for all my projects"),
            ("🐳  Docker",      "show docker containers and their status"),
            ("📊  System Info", "give me a full system status report with recommendations"),
            ("🔍  Screen",      "analyze what's on my screen right now"),
        ]
        for label, cmd in actions:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, c=cmd: self._quick(c))
            qa.addWidget(btn)
        root.addLayout(qa)

        # Process table
        proc_lbl = QLabel("TOP PROCESSES")
        proc_lbl.setObjectName("subtitle")
        root.addWidget(proc_lbl)

        self._proc_table = QTableWidget(0, 4)
        self._proc_table.setHorizontalHeaderLabels(["Process", "CPU %", "RAM %", "Status"])
        self._proc_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._proc_table.verticalHeader().setVisible(False)
        self._proc_table.setShowGrid(False)
        self._proc_table.setFixedHeight(200)
        root.addWidget(self._proc_table)

        root.addStretch()

    def update_stats(self, stats: dict):
        cpu = stats.get("cpu", 0)
        ram = stats.get("ram", 0)
        disk = stats.get("disk", 0)
        bat = stats.get("battery") or {}
        bat_pct = bat.get("percent", 100)
        charging = "⚡" if bat.get("charging") else ""

        self._cpu.update(cpu, f"{stats.get('ram_used_gb', 0)}GB used")
        self._ram.update(ram, f"{stats.get('ram_available_gb', 0)}GB free")
        self._disk.update(disk, f"{stats.get('disk_free_gb', 0)}GB free")
        self._bat.update(bat_pct, charging)

    def update_processes(self, procs: list):
        self._proc_table.setRowCount(0)
        for p in procs[:12]:
            row = self._proc_table.rowCount()
            self._proc_table.insertRow(row)
            self._proc_table.setItem(row, 0, QTableWidgetItem(str(p.get("name", ""))))
            cpu_item = QTableWidgetItem(f"{p.get('cpu_percent', 0):.1f}%")
            cpu_item.setForeground(QColor(ACCENT))
            self._proc_table.setItem(row, 1, cpu_item)
            self._proc_table.setItem(row, 2, QTableWidgetItem(f"{p.get('memory_percent', 0):.1f}%"))
            self._proc_table.setItem(row, 3, QTableWidgetItem(str(p.get("status", ""))))
            self._proc_table.setRowHeight(row, 28)

    def _quick(self, cmd: str):
        # Redirect to main window chat
        parent = self.window()
        if hasattr(parent, "_chat"):
            parent._chat.send_voice(cmd)
            parent._nav.setCurrentRow(0)


# ── Memory Panel ───────────────────────────────────────────────────
class MemoryPanel(QWidget):
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        hdr = QHBoxLayout()
        t = QLabel("Memory & Brain Vault")
        t.setObjectName("title")
        idx_btn = QPushButton("⟳  Index Vault")
        idx_btn.clicked.connect(self._index_vault)
        hdr.addWidget(t)
        hdr.addStretch()
        hdr.addWidget(idx_btn)
        root.addLayout(hdr)

        self._vault_stats = QLabel("Loading vault stats...")
        self._vault_stats.setStyleSheet(f"color:{TEXT2};font-size:12px;")
        root.addWidget(self._vault_stats)

        # Search
        search_row = QHBoxLayout()
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search Brain vault and memory...")
        self._search_input.returnPressed.connect(self._search)
        search_btn = QPushButton("Search")
        search_btn.clicked.connect(self._search)
        search_row.addWidget(self._search_input)
        search_row.addWidget(search_btn)
        root.addLayout(search_row)

        # Results
        self._results = QTextEdit()
        self._results.setReadOnly(True)
        self._results.setPlaceholderText("Search results will appear here...")
        root.addWidget(self._results, 1)

        self._update_stats()

    def _update_stats(self):
        if not self._j:
            return
        stats = self._j.memory.get_stats()
        vault = stats.get("vault", {})
        self._vault_stats.setText(
            f"💾 Messages: {stats['total_messages']}  |  "
            f"🧠 Facts: {stats['facts']}  |  "
            f"📔 Vault chunks: {vault.get('indexed_chunks', 0)} / {vault.get('vault_files', 0)} files"
        )

    def _index_vault(self):
        self._vault_stats.setText("Indexing Brain vault... (this may take a minute)")
        self._index_worker = IndexWorker(self._j)
        self._index_worker.done.connect(self._on_indexed)
        self._index_worker.start()

    def _on_indexed(self, result: dict):
        msg = f"✓ Indexed: added={result.get('added',0)} skipped={result.get('skipped',0)} errors={result.get('errors',0)} total={result.get('total',0)}"
        self._vault_stats.setText(msg)
        self._update_stats()

    def _search(self):
        q = self._search_input.text().strip()
        if not q or not self._j:
            return
        results = self._j.memory.search_vault(q, n=6)
        mem_results = self._j.memory.search(q)
        text = f"## Vault Results for: {q}\n\n"
        for r in results:
            text += f"### {r['title']} ({r['folder']})  — relevance: {r['relevance']}\n"
            text += f"{r['content'][:400]}\n\n---\n\n"
        if mem_results and "No relevant" not in mem_results:
            text += f"## Memory\n\n{mem_results}"
        self._results.setMarkdown(text)


# ── Agents Panel ───────────────────────────────────────────────────
class AgentsPanel(QWidget):
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        t = QLabel("AI Agents")
        t.setObjectName("title")
        root.addWidget(t)

        agents = [
            ("💻", "Coding Agent",     "Analyze code, fix bugs, write functions, generate tests", "Code something for me"),
            ("🐳", "DevOps Agent",     "Docker, Git, deployments, CI/CD pipelines",               "Show docker status"),
            ("📈", "Business Agent",   "Track clients, projects, invoices, leads, revenue",       "Business summary"),
            ("🔍", "SEO Agent",        "Keyword research, meta tags, content optimization",       "SEO analysis"),
            ("🤖", "Research Agent",   "Search, summarize, explain any topic",                    "Research a topic"),
            ("⚡", "Automation Agent", "Schedule tasks, run workflows, automate repetitive work", "Schedule a task"),
            ("🔒", "Security Agent",   "Code review, vulnerability checks, hardening advice",    "Security review"),
        ]

        grid = QGridLayout()
        grid.setSpacing(12)
        for i, (icon, name, desc, example) in enumerate(agents):
            card = self._agent_card(icon, name, desc, example)
            grid.addWidget(card, i // 2, i % 2)
        root.addLayout(grid)
        root.addStretch()

    def _agent_card(self, icon, name, desc, example):
        card = QFrame()
        card.setStyleSheet(
            f"QFrame{{background:{CARD};border:1px solid {BORDER};border-radius:14px;}}"
            f"QFrame:hover{{border-color:{ACCENT}44;}}"
        )
        l = QVBoxLayout(card)
        l.setContentsMargins(16, 14, 16, 14)
        l.setSpacing(6)

        row = QHBoxLayout()
        ico = QLabel(icon)
        ico.setStyleSheet("font-size:20px;")
        nm = QLabel(name)
        nm.setStyleSheet(f"color:{TEXT};font-weight:bold;font-size:13px;")
        row.addWidget(ico)
        row.addWidget(nm)
        row.addStretch()
        l.addLayout(row)

        d = QLabel(desc)
        d.setStyleSheet(f"color:{TEXT2};font-size:11px;")
        d.setWordWrap(True)
        l.addWidget(d)

        btn = QPushButton(f"→ {example}")
        btn.setStyleSheet(f"QPushButton{{background:{ACCENT}18;color:{ACCENT};border:1px solid {ACCENT}33;border-radius:6px;padding:5px 10px;font-size:11px;}}QPushButton:hover{{background:{ACCENT}33;}}")
        btn.clicked.connect(lambda _, e=example: self._run_agent(e))
        l.addWidget(btn)
        return card

    def _run_agent(self, cmd: str):
        parent = self.window()
        if hasattr(parent, "_chat"):
            parent._chat.send_voice(cmd)
            parent._nav.setCurrentRow(0)


# ── Terminal Panel ──────────────────────────────────────────────────
class TerminalPanel(QWidget):
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(12)

        hdr = QHBoxLayout()
        t = QLabel("System Control")
        t.setObjectName("title")
        hdr.addWidget(t)
        hdr.addStretch()

        tabs = QTabWidget()

        # Terminal tab
        term_w = QWidget()
        tl = QVBoxLayout(term_w)
        tl.setContentsMargins(12, 12, 12, 12)
        tl.setSpacing(8)

        self._term_out = QTextEdit()
        self._term_out.setReadOnly(True)
        self._term_out.setStyleSheet(
            f"background:#050a10;color:{GREEN};font-family:'JetBrains Mono','Fira Code',monospace;font-size:12px;border-radius:10px;padding:8px;"
        )
        self._term_out.setPlaceholderText("Terminal output...")

        term_input_row = QHBoxLayout()
        self._term_input = QLineEdit()
        self._term_input.setPlaceholderText("$ Enter command...")
        self._term_input.setStyleSheet(
            f"background:#050a10;color:{GREEN};border:1px solid {BORDER};border-radius:8px;padding:8px 12px;font-family:'JetBrains Mono',monospace;"
        )
        self._term_input.returnPressed.connect(self._run_term_cmd)
        run_btn = QPushButton("Run ↵")
        run_btn.setObjectName("success")
        run_btn.clicked.connect(self._run_term_cmd)
        term_input_row.addWidget(self._term_input)
        term_input_row.addWidget(run_btn)

        tl.addWidget(self._term_out)
        tl.addLayout(term_input_row)
        tabs.addTab(term_w, "⬛ Terminal")

        # Git tab
        git_w = QWidget()
        gl = QVBoxLayout(git_w)
        gl.setContentsMargins(12, 12, 12, 12)
        gl.setSpacing(8)
        self._git_out = QTextEdit()
        self._git_out.setReadOnly(True)
        self._git_out.setStyleSheet(f"background:{CARD};color:{TEXT};border-radius:10px;padding:8px;")
        git_btns = QHBoxLayout()
        for label, fn in [("Status", self._git_status), ("Log", self._git_log), ("Diff", self._git_diff)]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            git_btns.addWidget(b)
        gl.addLayout(git_btns)
        gl.addWidget(self._git_out)
        tabs.addTab(git_w, "🐙 Git")

        # Docker tab
        dock_w = QWidget()
        dl = QVBoxLayout(dock_w)
        dl.setContentsMargins(12, 12, 12, 12)
        dl.setSpacing(8)
        self._docker_out = QTextEdit()
        self._docker_out.setReadOnly(True)
        self._docker_out.setStyleSheet(f"background:{CARD};color:{TEXT};border-radius:10px;padding:8px;")
        docker_btns = QHBoxLayout()
        for label, fn in [("Containers", self._docker_ps), ("Images", self._docker_images), ("Stats", self._docker_stats)]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            docker_btns.addWidget(b)
        dl.addLayout(docker_btns)
        dl.addWidget(self._docker_out)
        tabs.addTab(dock_w, "🐳 Docker")

        root.addLayout(hdr)
        root.addWidget(tabs, 1)

    def _run_term_cmd(self):
        cmd = self._term_input.text().strip()
        if not cmd:
            return
        self._term_input.clear()
        self._term_out.append(f"$ {cmd}\n")
        from system_control.terminal_control import TerminalControl
        tc = TerminalControl(safe_mode=True)
        result = tc.run(cmd)
        self._term_out.append(result.get("stdout", "") or result.get("error", ""))
        self._term_out.append("")

    def _git_status(self):
        from system_control.git_control import GitControl
        gc = GitControl()
        repos = gc.find_repos()
        if repos:
            self._git_out.setText(gc.status(repos[0]))
        else:
            self._git_out.setText("No git repos found in home directory")

    def _git_log(self):
        from system_control.git_control import GitControl
        gc = GitControl()
        repos = gc.find_repos()
        if repos:
            self._git_out.setText(gc.log(repos[0]))
        else:
            self._git_out.setText("No git repos found")

    def _git_diff(self):
        from system_control.git_control import GitControl
        gc = GitControl()
        repos = gc.find_repos()
        if repos:
            self._git_out.setText(gc.diff(repos[0]))
        else:
            self._git_out.setText("No git repos found")

    def _docker_ps(self):
        from system_control.docker_control import DockerControl
        dc = DockerControl()
        self._docker_out.setText(dc.ps())

    def _docker_images(self):
        from system_control.docker_control import DockerControl
        dc = DockerControl()
        self._docker_out.setText(dc.images())

    def _docker_stats(self):
        from system_control.docker_control import DockerControl
        dc = DockerControl()
        self._docker_out.setText(dc.stats())


# ── Settings Panel ─────────────────────────────────────────────────
class SettingsPanel(QWidget):
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(20)

        t = QLabel("Settings")
        t.setObjectName("title")
        root.addWidget(t)

        # Model section
        model_grp = QGroupBox("AI Model")
        model_grp.setStyleSheet(f"QGroupBox{{color:{TEXT2};border:1px solid {BORDER};border-radius:10px;padding:12px;margin-top:8px;}}QGroupBox::title{{subcontrol-origin:margin;padding:0 4px;}}")
        mg = QVBoxLayout(model_grp)
        mg.addWidget(QLabel("Primary Model:"))
        self._model_combo = QComboBox()
        self._model_combo.addItems(["jarvis", "qwen2.5-coder:7b", "qwen2.5:3b", "llama3.2:3b"])
        mg.addWidget(self._model_combo)
        apply_model = QPushButton("Apply Model")
        apply_model.clicked.connect(self._apply_model)
        mg.addWidget(apply_model)
        root.addWidget(model_grp)

        # Voice section
        voice_grp = QGroupBox("Voice")
        voice_grp.setStyleSheet(model_grp.styleSheet())
        vg = QVBoxLayout(voice_grp)
        self._voice_enabled = QCheckBox("Enable voice (wake word: 'Hey Jarvis')")
        self._voice_enabled.setStyleSheet(f"color:{TEXT};")
        self._voice_enabled.stateChanged.connect(self._toggle_voice)
        vg.addWidget(self._voice_enabled)
        root.addWidget(voice_grp)

        # Vault section
        vault_grp = QGroupBox("Obsidian Vault")
        vault_grp.setStyleSheet(model_grp.styleSheet())
        vvg = QVBoxLayout(vault_grp)
        vault_lbl = QLabel("Path: /home/saieshwar/Documents/Brain/sai-brain")
        vault_lbl.setStyleSheet(f"color:{TEXT2};font-size:11px;")
        vvg.addWidget(vault_lbl)
        index_btn = QPushButton("⟳ Re-index Brain Vault")
        index_btn.clicked.connect(self._reindex)
        self._index_status = QLabel("")
        self._index_status.setStyleSheet(f"color:{GREEN};font-size:11px;")
        vvg.addWidget(index_btn)
        vvg.addWidget(self._index_status)
        root.addWidget(vault_grp)

        root.addStretch()

    def _apply_model(self):
        if self._j:
            m = self._model_combo.currentText()
            self._j.brain.switch_model(m)

    def _toggle_voice(self, state):
        if state and self._j:
            self._j.enable_voice()
            win = self.window()
            if hasattr(win, "_j"):
                win._j.on_response(win._on_jarvis_response)

    def _reindex(self):
        self._index_status.setText("Indexing...")
        self._reindex_worker = IndexWorker(self._j)
        self._reindex_worker.done.connect(lambda r: self._index_status.setText(
            f"✓ {r.get('added',0)} added, {r.get('total',0)} total chunks"))
        self._reindex_worker.start()


# ── Main Window ────────────────────────────────────────────────────
class JARVISWindow(QMainWindow):
    def __init__(self, jarvis):
        super().__init__()
        self._j = jarvis
        self._j.on_response(self._on_jarvis_response)
        self.setWindowTitle("⬡ JARVIS — AI Operating System")
        self.setMinimumSize(1200, 750)
        self.resize(1400, 860)
        self.setStyleSheet(QSS)
        self._build()
        self._setup_tray()
        self._setup_monitor()
        self._setup_shortcuts()
        QTimer.singleShot(800, self._greet)
        QTimer.singleShot(2000, self._auto_voice)  # Auto-start voice after UI loads

    def _auto_voice(self):
        """Auto-enable voice on startup — real JARVIS is always listening."""
        if self._j:
            try:
                self._j.enable_voice()
                self._j.on_response(self._on_jarvis_response)
                self._mic_dot.set_color(GREEN)
                self._mic_lbl.setText("Always listening...")
            except Exception as exc:
                logger.warning("Voice auto-start failed: %s", exc)
                self._mic_lbl.setText("Voice unavailable")

    def _build(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        ml = QHBoxLayout(root)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(0)

        # ── Sidebar ─────────────────────────────────────────
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(210)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(0)

        # Logo
        logo = QWidget()
        logo.setFixedHeight(68)
        logo.setStyleSheet(f"background:{BG};border-bottom:1px solid {BORDER};")
        ll = QHBoxLayout(logo)
        ll.setContentsMargins(16, 0, 16, 0)
        lv = QVBoxLayout()
        lv.setSpacing(2)
        name = QLabel("⬡  JARVIS")
        name.setStyleSheet(f"color:{ACCENT};font-size:19px;font-weight:bold;letter-spacing:3px;")
        owner = QLabel("Sai's AI OS")
        owner.setStyleSheet(f"color:{TEXT2};font-size:10px;letter-spacing:2px;")
        lv.addWidget(name)
        lv.addWidget(owner)
        ll.addLayout(lv)
        sl.addWidget(logo)

        # Nav
        self._nav = QListWidget()
        nav_items = [
            ("💬  Chat",       "Chat with JARVIS"),
            ("📊  Dashboard",  "System overview"),
            ("🧠  Memory",     "Brain vault & notes"),
            ("🤖  Agents",     "Specialized agents"),
            ("⬛  Terminal",   "Git, Docker, shell"),
            ("⚙   Settings",  "Configuration"),
        ]
        for label, tip in nav_items:
            item = QListWidgetItem(label)
            item.setToolTip(tip)
            self._nav.addItem(item)
        self._nav.setCurrentRow(0)
        self._nav.currentRowChanged.connect(self._on_nav)
        sl.addWidget(self._nav, 1)

        # Voice status bar
        voice_bar = QWidget()
        voice_bar.setFixedHeight(56)
        voice_bar.setStyleSheet(f"background:{BG};border-top:1px solid {BORDER};")
        vbl = QVBoxLayout(voice_bar)
        vbl.setContentsMargins(16, 8, 16, 8)
        vbl.setSpacing(2)

        vbr = QHBoxLayout()
        self._mic_dot = GlowDot(TEXT2, 6)
        self._mic_lbl = QLabel("Voice offline")
        self._mic_lbl.setStyleSheet(f"color:{TEXT2};font-size:10px;")
        vbr.addWidget(self._mic_dot)
        vbr.addWidget(self._mic_lbl)
        vbr.addStretch()

        self._ver_lbl = QLabel("v1.0.0")
        self._ver_lbl.setStyleSheet(f"color:{TEXT2};font-size:10px;")
        vbl.addLayout(vbr)
        vbl.addWidget(self._ver_lbl)
        sl.addWidget(voice_bar)
        ml.addWidget(sidebar)

        # ── Main Stack ───────────────────────────────────────
        self._stack = QStackedWidget()

        self._chat = ChatPanel(self._j)
        self._dash = DashboardPanel(self._j)
        self._mem  = MemoryPanel(self._j)
        self._agents = AgentsPanel(self._j)
        self._term = TerminalPanel(self._j)
        self._settings = SettingsPanel(self._j)

        for panel in [self._chat, self._dash, self._mem, self._agents, self._term, self._settings]:
            self._stack.addWidget(panel)

        ml.addWidget(self._stack, 1)

        # Status bar
        sb = QStatusBar()
        sb.setFixedHeight(26)
        self.setStatusBar(sb)
        self._sb_cpu = QLabel("CPU: 0%")
        self._sb_ram = QLabel("RAM: 0%")
        self._sb_model = QLabel("Model: jarvis")
        self._sb_vault = QLabel("Vault: loading...")
        for lbl in [self._sb_cpu, self._sb_ram, self._sb_model, self._sb_vault]:
            lbl.setStyleSheet(f"color:{TEXT2};font-size:10px;padding:0 10px;")
            sb.addWidget(lbl)
        sb.addPermanentWidget(QLabel(f"  JARVIS v1.0.0  "))

    def _on_nav(self, idx: int):
        self._stack.setCurrentIndex(idx)

    def _on_jarvis_response(self, role: str, content: str):
        if role == "wake_word_detected":
            self._mic_dot.set_color(ACCENT)
            self._mic_lbl.setText("🔴 Listening...")
            self._chat.set_voice_active(True)
            QTimer.singleShot(4000, lambda: (
                self._mic_dot.set_color(GREEN),
                self._mic_lbl.setText("Always listening..."),
                self._chat.set_voice_active(False),
            ))
        elif role == "assistant":
            # JARVIS speaks every response
            if self._j and hasattr(self._j, "speaker") and self._j.speaker:
                threading.Thread(
                    target=self._j.speaker.say,
                    args=(content,),
                    daemon=True
                ).start()
            self._chat.add_greeting(content)
        elif role == "voice_command":
            self._chat.send_voice(content)

    def _setup_tray(self):
        self._tray = QSystemTrayIcon(self)
        self._tray.setToolTip("JARVIS — Active")
        m = QMenu()
        m.addAction("Show", self.show)
        m.addAction("Chat", lambda: (self.show(), self._nav.setCurrentRow(0)))
        m.addSeparator()
        m.addAction("Quit JARVIS", QApplication.quit)
        self._tray.setContextMenu(m)
        self._tray.activated.connect(lambda r: self.show() if r != QSystemTrayIcon.ActivationReason.Context else None)
        self._tray.show()

    def _setup_monitor(self):
        self._mon_timer = QTimer()
        self._mon_timer.timeout.connect(self._tick)
        self._mon_timer.start(4000)

    def _tick(self):
        if not self._j:
            return
        stats = self._j.monitor.get_stats()
        self._dash.update_stats(stats)
        procs = self._j.monitor.get_processes()
        self._dash.update_processes(procs)
        cpu = stats.get("cpu", 0)
        ram = stats.get("ram", 0)
        self._sb_cpu.setText(f"CPU: {cpu}%")
        self._sb_ram.setText(f"RAM: {ram}%")
        mem_stats = self._j.memory.get_stats()
        vault = mem_stats.get("vault", {})
        self._sb_vault.setText(f"Vault: {vault.get('indexed_chunks', 0)} chunks")
        self._sb_model.setText(f"Model: {self._j.brain.current_model}")

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+1"), self, lambda: self._nav.setCurrentRow(0))
        QShortcut(QKeySequence("Ctrl+2"), self, lambda: self._nav.setCurrentRow(1))
        QShortcut(QKeySequence("Ctrl+3"), self, lambda: self._nav.setCurrentRow(2))
        QShortcut(QKeySequence("Ctrl+4"), self, lambda: self._nav.setCurrentRow(3))
        QShortcut(QKeySequence("Ctrl+5"), self, lambda: self._nav.setCurrentRow(4))
        QShortcut(QKeySequence("Ctrl+L"), self, self._chat._clear_chat)
        QShortcut(QKeySequence("Ctrl+K"), self, lambda: self._chat._input.setFocus())

    def _greet(self):
        def _on_greet(text):
            self._chat.add_greeting(text)
            if self._j and hasattr(self._j, "speaker") and self._j.speaker:
                threading.Thread(target=self._j.speaker.say, args=(text,), daemon=True).start()
        self._greet_worker = GreetWorker(self._j)
        self._greet_worker.done.connect(_on_greet)
        self._greet_worker.start()

    def closeEvent(self, e):
        e.ignore()
        self.hide()
        self._tray.showMessage("JARVIS", "Running in background — right-click tray to quit.",
                               QSystemTrayIcon.MessageIcon.Information, 2500)


# ── Entry Point ───────────────────────────────────────────────────
def launch(config: dict | None = None) -> None:
    import yaml
    if config is None:
        cfg = ROOT / "config" / "jarvis.yaml"
        try:
            config = yaml.safe_load(cfg.read_text())
        except Exception:
            config = {}

    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS")
    app.setApplicationDisplayName("⬡ JARVIS")
    app.setStyle("Fusion")

    # Dark palette override
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(BG))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(TEXT))
    pal.setColor(QPalette.ColorRole.Base, QColor(CARD))
    pal.setColor(QPalette.ColorRole.Text, QColor(TEXT))
    pal.setColor(QPalette.ColorRole.Button, QColor(CARD))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(TEXT))
    app.setPalette(pal)

    from core.jarvis import JARVIS
    jarvis = JARVIS(config)

    win = JARVISWindow(jarvis)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    launch()
