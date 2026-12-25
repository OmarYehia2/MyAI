"""MyAI - a small desktop ChatGPT-like app using PySide6 and the OpenAI API."""
import base64
import json
import os
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from openai import OpenAI
from PySide6.QtCore import Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QKeySequence, QShortcut, QTextCursor, QTextFrameFormat, QTextImageFormat
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit,
    QPushButton, QTextBrowser, QVBoxLayout, QWidget,
)

DATA_DIR = Path.home() / ".myai"
SETTINGS_FILE = DATA_DIR / "settings.json"
CHATS_DIR = DATA_DIR / "chats"
IMAGES_DIR = DATA_DIR / "images"
USAGE_FILE = DATA_DIR / "usage.json"
RECORDING_FILE = DATA_DIR / "recording.wav"  # your last voice message
SPEECH_FILE = DATA_DIR / "reply.mp3"         # last reply read aloud
VOICES = ["alloy", "ash", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer"]
DEFAULT_MODEL = "chat-latest"  # ChatGPT's default model
MODELS = [DEFAULT_MODEL, "gpt-4o-mini", "gpt-4.1-mini", "gpt-5.4-mini", "gpt-5.5"]  # replaced by the live list from OpenAI
# Models with these words can't chat (voice, images, embeddings...), so they are hidden from the list
NOT_CHAT = ("tts", "transcribe", "image", "audio", "realtime", "live", "embedding", "moderation", "whisper", "dall-e")
MEMORY_MODEL = "gpt-4o-mini"  # cheap model used to update what MyAI remembers about you
IMAGE_MODEL = "gpt-image-2"
IMAGE_PREFIX = "[image] "     # a chat message starting with this is a generated image (followed by its path)
IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".webp", ".gif")

# Estimated prices in $ per 1 million tokens: (input, output). Unknown models use DEFAULT_PRICE.
PRICES = {
    "gpt-4o-mini": (0.15, 0.60), "gpt-4o": (2.50, 10.00),
    "gpt-4.1-nano": (0.10, 0.40), "gpt-4.1-mini": (0.40, 1.60), "gpt-4.1": (2.00, 8.00),
    "gpt-5.4-nano": (0.05, 0.40), "gpt-5.4-mini": (0.25, 2.00), "gpt-image": (5.00, 30.00),
}
DEFAULT_PRICE = (1.25, 10.00)
WEB_SEARCH_PRICE = 0.01        # $ per web search
TRANSCRIBE_PRICE = 0.006       # $ per minute of voice
SPEECH_PRICE = 15 / 1_000_000  # $ per character read aloud
DEFAULT_SETTINGS = {"api_key": "", "model": DEFAULT_MODEL, "memory": "", "voice": "alloy",
                    "speak_replies": False, "web_search": False}

STYLE = """
QWidget { background: #212121; color: #ececec; font-size: 14px; }
#sidebar { background: #171717; border-right: 1px solid #2a2a2a; }
#sidebar QListWidget { background: #171717; border: none; outline: none; }
#sidebar QLabel { background: transparent; }
#sidebar QLabel#section { color: #8e8e8e; font-size: 11px; font-weight: bold; padding: 10px 4px 2px 4px; }
#topbar { border-bottom: 1px solid #2a2a2a; padding-bottom: 8px; }
QToolTip { background: #111; color: #fff; border: 1px solid #3d3d3d; padding: 5px; border-radius: 6px; }
QComboBox { background: #2a2a2a; border: 1px solid #3a3a3a; border-radius: 10px; padding: 7px 12px; }
QComboBox:hover { border-color: #555; }
QComboBox QAbstractItemView { background: #2a2a2a; border: 1px solid #3d3d3d; selection-background-color: #10a37f; padding: 4px; outline: none; }
QListWidget::item { padding: 9px 10px; border-radius: 8px; margin: 1px 0; }
QListWidget::item:hover { background: #262626; }
QListWidget::item:selected { background: #2f2f2f; color: #ffffff; }
QPushButton { background: #2a2a2a; border: 1px solid #363636; border-radius: 10px; padding: 8px 14px; }
QPushButton:hover { background: #383838; border-color: #4a4a4a; }
QPushButton:disabled { color: #666; border-color: #2a2a2a; }
QPushButton#send { background: #10a37f; border: none; color: #ffffff; font-weight: bold; padding: 8px 18px; }
QPushButton#send:hover { background: #13b98f; }
QPushButton:checked { background: #10a37f; border-color: #10a37f; color: #ffffff; }
QPushButton#mic:checked { background: #d9363e; border-color: #d9363e; }
QPushButton#chip { background: #1e3a32; color: #9be7cf; border: none; border-radius: 14px; padding: 5px 12px; }
QPushButton#chip:hover { background: #4a2326; color: #ffb3b3; }
QPushButton#icon { padding: 8px 13px; }
QPushButton#reset { padding: 3px 10px; font-size: 12px; border-radius: 6px; }
QLineEdit, QPlainTextEdit { background: #2a2a2a; border: 1px solid #3a3a3a; border-radius: 12px; padding: 6px 14px; }
QLineEdit { font-size: 15px; }
QLineEdit:focus, QPlainTextEdit:focus { border: 1px solid #10a37f; }
QTextBrowser { border: none; font-size: 15px; background: #212121; }
QScrollBar:vertical { background: #1b1b1b; width: 12px; margin: 16px 0; border-radius: 6px; }
QScrollBar::handle:vertical { background: #444; min-height: 28px; border-radius: 5px; margin: 2px; }
QScrollBar::handle:vertical:hover { background: #5a5a5a; }
QScrollBar::add-line:vertical { background: #262626; height: 15px; subcontrol-position: bottom; subcontrol-origin: margin; border-radius: 4px; }
QScrollBar::sub-line:vertical { background: #262626; height: 15px; subcontrol-position: top; subcontrol-origin: margin; border-radius: 4px; }
QScrollBar::add-line:vertical:hover, QScrollBar::sub-line:vertical:hover { background: #3d3d3d; }
QScrollBar::up-arrow:vertical { border-left: 4px solid transparent; border-right: 4px solid transparent; border-bottom: 5px solid #aaa; width: 0; height: 0; }
QScrollBar::down-arrow:vertical { border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid #aaa; width: 0; height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
QStatusBar { background: #191919; border-top: 1px solid #2a2a2a; color: #9a9a9a; font-size: 12px; }
QStatusBar QLabel { color: #9a9a9a; padding: 0 8px; font-size: 12px; background: transparent; }
"""


def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    if SETTINGS_FILE.exists():
        settings.update(json.loads(SETTINGS_FILE.read_text()))
    return settings


def save_settings(settings):
    DATA_DIR.mkdir(exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2, ensure_ascii=False))
    os.chmod(SETTINGS_FILE, 0o600)  # only you can read the file (it holds the API key)


def load_usage():
    if USAGE_FILE.exists():
        return json.loads(USAGE_FILE.read_text())
    return {"tokens": 0, "cost": 0.0}


def token_cost(model, usage):
    """Estimated $ cost of a request from its token usage."""
    matches = [name for name in PRICES if model.startswith(name)]
    price_in, price_out = PRICES[max(matches, key=len)] if matches else DEFAULT_PRICE
    return (usage.input_tokens * price_in + usage.output_tokens * price_out) / 1_000_000


def text_of(content):
    """Message content is a string, or a list of parts when a file is attached (first part = your text)."""
    return content if isinstance(content, str) else content[0]["text"]


def file_to_parts(text, path):
    """Build the message parts that send your text together with an attached file."""
    parts = [{"type": "input_text", "text": f"📎 {path.name}\n{text}"}]
    ext = path.suffix.lower()
    if ext == ".pdf":
        data = base64.b64encode(path.read_bytes()).decode()
        parts.append({"type": "input_file", "filename": path.name, "file_data": "data:application/pdf;base64," + data})
    elif ext in IMAGE_TYPES:
        mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/" + ext[1:]
        data = base64.b64encode(path.read_bytes()).decode()
        parts.append({"type": "input_image", "image_url": f"data:{mime};base64,{data}"})
    else:  # text file
        parts.append({"type": "input_text", "text": f"Content of {path.name}:\n{path.read_text(errors='ignore')}"})
    return parts


class Worker(QThread):
    """Runs a function in the background so the window doesn't freeze."""
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, func, *args):
        super().__init__()
        self.func, self.args = func, args

    def run(self):
        try:
            self.done.emit(self.func(*self.args))
        except Exception as e:
            self.failed.emit(str(e))


class SettingsDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.resize(520, 380)
        self.settings = settings
        self.key_edit = QLineEdit()  # starts empty so a paste never doubles the key
        self.key_edit.setEchoMode(QLineEdit.Password)
        self.key_edit.setPlaceholderText("Key saved - leave empty to keep it" if settings["api_key"] else "sk-...")
        self.memory_edit = QPlainTextEdit(settings["memory"])
        self.memory_edit.setPlaceholderText("Facts about you that MyAI remembers in every chat (updated automatically).")
        form = QFormLayout(self)
        self.voice_box = QComboBox()
        self.voice_box.addItems(VOICES)
        self.voice_box.setCurrentText(settings["voice"])
        form.addRow("OpenAI API key:", self.key_edit)
        form.addRow("Reply voice:", self.voice_box)
        form.addRow("Memory:", self.memory_edit)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def accept(self):
        key = self.key_edit.text().strip()
        if key.count("sk-") > 1:  # key pasted twice -> keep only the first copy
            key = "sk-" + key.split("sk-")[1]
        if key:
            self.settings["api_key"] = key
        self.settings["memory"] = self.memory_edit.toPlainText().strip()
        self.settings["voice"] = self.voice_box.currentText()
        save_settings(self.settings)
        super().accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MyAI")
        self.resize(1100, 720)
        self.settings = load_settings()
        self.messages = []        # current conversation: [{"role": ..., "content": ...}]
        self.chat_file = None     # file where the current conversation is saved
        self.memory_dirty = False  # True when the chat has new info not yet added to memory
        self.workers = []          # background tasks that are still running
        self.memory_worker = None
        self.recorder = None       # arecord process while recording your voice
        self.player = None         # ffplay process while reading a reply aloud

        # ----- Sidebar: new chat, saved chats, settings -----
        new_btn = QPushButton("+  New chat")
        new_btn.clicked.connect(self.new_chat)
        self.chat_list = QListWidget()
        self.chat_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # long titles end with "..."
        self.chat_list.itemClicked.connect(self.open_chat)
        delete_btn = QPushButton("Delete chat")
        delete_btn.clicked.connect(self.delete_chat)
        settings_btn = QPushButton("Settings")
        settings_btn.clicked.connect(self.open_settings)
        side = QVBoxLayout()
        side.addWidget(QLabel("<h2>MyAI</h2>"))
        side.addWidget(new_btn)
        chats_label = QLabel("CHATS")
        chats_label.setObjectName("section")
        side.addWidget(chats_label)
        side.addWidget(self.chat_list, 1)
        side.addWidget(delete_btn)
        side.addWidget(settings_btn)
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setLayout(side)
        sidebar.setFixedWidth(250)

        # ----- Main area: model picker, chat, input -----
        self.model_box = QComboBox()  # click it to pick a model from the list
        self.model_box.setMaxVisibleItems(20)
        self.model_box.addItems(MODELS)
        self.model_box.setCurrentText(self.settings["model"])
        self.model_box.setMinimumWidth(220)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 8)
        top.addWidget(QLabel("Model:"))
        top.addWidget(self.model_box)
        top.addStretch()
        self.web_btn = QPushButton("🌐  Web search")
        self.web_btn.setCheckable(True)  # green = MyAI may search the internet
        self.web_btn.setChecked(self.settings["web_search"])
        self.web_btn.setToolTip("When green, MyAI can search the internet for fresh information")
        self.web_btn.toggled.connect(self.toggle_web_search)
        top.addWidget(self.web_btn)
        self.speak_btn = QPushButton("🔊  Voice replies")
        self.speak_btn.setToolTip("When green, every reply is read aloud")
        self.speak_btn.setCheckable(True)  # green = every reply is read aloud
        self.speak_btn.setChecked(self.settings["speak_replies"])
        self.speak_btn.toggled.connect(self.toggle_voice_replies)
        top.addWidget(self.speak_btn)
        topbar = QWidget()
        topbar.setObjectName("topbar")
        topbar.setLayout(top)

        self.chat_view = QTextBrowser()
        self.chat_view.setOpenLinks(False)  # open links/images in your browser or image viewer
        self.chat_view.anchorClicked.connect(QDesktopServices.openUrl)
        self.chat_view.document().setDocumentMargin(16)
        self.chat_view.setPlaceholderText("How can I help you today?\n\n"
                                          "💬 Type a message   🎤 Talk   📎 Attach a file   🎨 Create an image")

        self.attachment = None  # file attached to the next message
        self.chip = QPushButton()  # shows the attached file; click it to remove
        self.chip.setObjectName("chip")
        self.chip.setToolTip("Click to remove the file")
        self.chip.clicked.connect(lambda: self.set_attachment(None))
        self.chip.hide()
        chip_row = QHBoxLayout()
        chip_row.addWidget(self.chip)
        chip_row.addStretch()

        self.input = QLineEdit()
        self.input.setPlaceholderText("Message MyAI...")
        self.input.setMinimumHeight(50)
        self.input.returnPressed.connect(self.send_message)
        self.attach_btn = QPushButton("📎")
        self.attach_btn.setObjectName("icon")
        self.attach_btn.setToolTip("Attach a PDF, text file or image, then ask about it")
        self.attach_btn.clicked.connect(self.choose_file)
        self.image_btn = QPushButton("🎨  Image")
        self.image_btn.setToolTip("Describe a picture in the box, then click to create it")
        self.image_btn.clicked.connect(self.create_image)
        self.mic_btn = QPushButton("🎤  Talk")
        self.mic_btn.setObjectName("mic")
        self.mic_btn.setCheckable(True)  # red while recording
        self.mic_btn.setToolTip("Click to talk, click again to send")
        self.mic_btn.clicked.connect(self.toggle_recording)
        self.send_btn = QPushButton("Send")
        self.send_btn.setObjectName("send")
        self.send_btn.setToolTip("Send (Enter)")
        self.send_btn.clicked.connect(self.send_message)
        for btn in (self.attach_btn, self.image_btn, self.mic_btn, self.send_btn):
            btn.setMinimumHeight(50)
        bottom = QHBoxLayout()
        bottom.addWidget(self.attach_btn)
        bottom.addWidget(self.input, 1)
        bottom.addWidget(self.image_btn)
        bottom.addWidget(self.mic_btn)
        bottom.addWidget(self.send_btn)

        main = QVBoxLayout()
        main.setContentsMargins(20, 12, 20, 12)
        main.addWidget(topbar)
        main.addWidget(self.chat_view, 1)
        main.addLayout(chip_row)
        main.addLayout(bottom)

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sidebar)
        layout.addLayout(main, 1)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        # ----- Status bar: animated "Thinking..." on the left, usage on the right -----
        self.busy_text = ""
        self.dots = 0
        self.dots_timer = QTimer(self, interval=400)
        self.dots_timer.timeout.connect(self.animate_dots)
        self.usage = load_usage()
        self.usage_label = QLabel()
        self.usage_label.setToolTip("Estimated cost of requests made by MyAI")
        reset_btn = QPushButton("Reset")
        reset_btn.setObjectName("reset")
        reset_btn.setToolTip("Reset the usage counter")
        reset_btn.clicked.connect(self.reset_usage)
        self.statusBar().addPermanentWidget(self.usage_label)
        self.statusBar().addPermanentWidget(reset_btn)
        self.show_usage()
        QShortcut(QKeySequence("Ctrl+N"), self, self.new_chat)

        self.refresh_chat_list()
        self.load_models()

    # ---------- helpers ----------
    def client(self):
        return OpenAI(api_key=self.settings["api_key"])

    def show_message(self, role, text):
        """Add one message to the chat view as a bubble (yours on the right, MyAI's on the left)."""
        cursor = self.chat_view.textCursor()
        cursor.movePosition(QTextCursor.End)
        bubble = QTextFrameFormat()
        bubble.setPadding(12)
        bubble.setTopMargin(12)
        bubble.setBorder(0)
        if role == "user":
            bubble.setBackground(QColor("#303030"))
            bubble.setLeftMargin(180)
            cursor.insertFrame(bubble)
            cursor.insertText(text)
        else:
            bubble.setRightMargin(60)
            cursor.insertFrame(bubble)
            cursor.insertHtml('<b style="color:#10a37f">MyAI</b>')
            cursor.insertBlock()
            if text.startswith(IMAGE_PREFIX):  # generated image: show it small, click to open full size
                path = text[len(IMAGE_PREFIX):]
                image = QTextImageFormat()
                image.setName(path)
                image.setWidth(380)
                image.setAnchor(True)
                image.setAnchorHref(QUrl.fromLocalFile(path).toString())
                cursor.insertImage(image)
            else:
                cursor.insertMarkdown(text)  # renders **bold**, lists, code, links
        bar = self.chat_view.verticalScrollBar()
        bar.setValue(bar.maximum())

    def set_busy(self, busy, text="Thinking"):
        for widget in (self.send_btn, self.mic_btn, self.image_btn, self.attach_btn, self.input):
            widget.setEnabled(not busy)
        self.busy_text = text
        if busy:
            self.dots_timer.start()
            self.animate_dots()
        else:
            self.dots_timer.stop()
            self.statusBar().clearMessage()
            self.input.setFocus()

    def animate_dots(self):
        self.dots = (self.dots + 1) % 4
        self.statusBar().showMessage("⏳ " + self.busy_text + "." * self.dots)

    def add_usage(self, tokens, cost):
        self.usage["tokens"] += tokens
        self.usage["cost"] += cost
        DATA_DIR.mkdir(exist_ok=True)
        USAGE_FILE.write_text(json.dumps(self.usage))
        self.show_usage(f"Last: {tokens:,} tokens · ${cost:.4f}   |   ")

    def show_usage(self, last=""):
        self.usage_label.setText(f"{last}Total: {self.usage['tokens']:,} tokens · ${self.usage['cost']:.4f}")

    def reset_usage(self):
        if QMessageBox.question(self, "Reset usage", "Reset the token and cost counter to zero?") == QMessageBox.Yes:
            self.usage = {"tokens": 0, "cost": 0.0}
            self.add_usage(0, 0.0)
            self.show_usage()

    def run_in_background(self, func, on_done, *args, on_fail=None):
        """Run func(*args) in a thread, then call on_done(result) (or on_fail(error))."""
        worker = Worker(func, *args)
        worker.done.connect(on_done)
        worker.failed.connect(on_fail or self.on_error)
        worker.finished.connect(lambda: self.workers.remove(worker))
        self.workers.append(worker)  # keep a reference until it finishes
        worker.start()
        return worker

    def on_error(self, error):
        self.set_busy(False)
        QMessageBox.warning(self, "Error", error)

    def load_models(self):
        """Fill the model list with the chat models your account can use."""
        if not self.settings["api_key"]:
            return
        self.models_worker = self.run_in_background(
            lambda: sorted(m.id for m in self.client().models.list()), self.on_models,
            on_fail=lambda e: self.statusBar().showMessage("Could not load models: " + e))

    def on_models(self, ids):
        chat_models = [m for m in ids if not any(w in m for w in NOT_CHAT)]
        current = self.model_box.currentText()
        self.model_box.clear()
        self.model_box.addItems(chat_models)
        self.model_box.setCurrentText(current if current in chat_models else DEFAULT_MODEL)

    # ---------- chat ----------
    def send_message(self):
        text = self.input.text().strip()
        if not text and not self.attachment:
            return
        if not text:
            text = "Describe or summarize this file."
        if not self.settings["api_key"]:
            self.open_settings()
            return
        self.input.clear()
        if self.attachment:
            content = file_to_parts(text, self.attachment)
            self.set_attachment(None)
        else:
            content = text
        self.show_message("user", text_of(content))
        self.messages.append({"role": "user", "content": content})
        self.settings["model"] = self.model_box.currentText()
        save_settings(self.settings)
        self.set_busy(True, "Searching the web" if self.web_btn.isChecked() else "Thinking")
        self.run_in_background(self.ask_openai, self.on_reply, self.settings["model"], list(self.messages),
                               self.web_btn.isChecked())

    def ask_openai(self, model, messages, web_search):
        instructions = "You are MyAI, a helpful assistant. Reply in the same language the user writes in."
        if self.settings["memory"]:
            instructions += "\n\nWhat you know about the user:\n" + self.settings["memory"]
        tools = [{"type": "web_search"}] if web_search else []
        return self.client().responses.create(model=model, input=messages, instructions=instructions, tools=tools)

    def on_reply(self, response):
        reply = response.output_text
        searches = sum(1 for item in response.output if item.type == "web_search_call")
        self.add_usage(response.usage.total_tokens, token_cost(response.model, response.usage) + searches * WEB_SEARCH_PRICE)
        self.messages.append({"role": "assistant", "content": reply})
        self.show_message("assistant", reply)
        self.save_chat()
        self.memory_dirty = True
        self.set_busy(False)
        if self.speak_btn.isChecked():
            self.speak(reply)

    def toggle_web_search(self, on):
        self.settings["web_search"] = on
        save_settings(self.settings)

    # ---------- files ----------
    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Attach a file", str(Path.home()), "PDF, text or image (*.pdf *.txt *.md *.png *.jpg *.jpeg *.webp *.gif)")
        if path:
            self.set_attachment(Path(path))

    def set_attachment(self, path):
        self.attachment = path
        if path:
            icon = "🖼" if path.suffix.lower() in IMAGE_TYPES else "📄"
            self.chip.setText(f"{icon}  {path.name}   ✕")
            self.input.setPlaceholderText(f"Ask something about {path.name}...")
            self.input.setFocus()
        else:
            self.input.setPlaceholderText("Message MyAI...")
        self.chip.setVisible(path is not None)

    # ---------- image generation ----------
    def create_image(self):
        prompt = self.input.text().strip()
        if not prompt:
            self.input.setFocus()
            self.statusBar().showMessage("First describe the image in the message box, then click 🎨 Image", 5000)
            return
        if not self.settings["api_key"]:
            self.open_settings()
            return
        self.input.clear()
        self.show_message("user", "🎨 " + prompt)
        self.messages.append({"role": "user", "content": "Create an image: " + prompt})
        self.set_busy(True, "Creating your image (this can take a minute)")
        self.run_in_background(self.generate_image, self.on_image, prompt)

    def generate_image(self, prompt):
        result = self.client().images.generate(model=IMAGE_MODEL, prompt=prompt, size="1024x1024", quality="medium")
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        path = IMAGES_DIR / f"{datetime.now():%Y%m%d-%H%M%S}.png"
        path.write_bytes(base64.b64decode(result.data[0].b64_json))
        return str(path), result.usage

    def on_image(self, result):
        path, usage = result
        if usage:
            self.add_usage(usage.total_tokens, token_cost(IMAGE_MODEL, usage))
        self.messages.append({"role": "assistant", "content": IMAGE_PREFIX + path})
        self.show_message("assistant", IMAGE_PREFIX + path)
        self.save_chat()
        self.set_busy(False)
        self.statusBar().showMessage("Image saved to " + path, 6000)

    # ---------- voice ----------
    def toggle_recording(self):
        if self.recorder is None:  # start recording
            if not self.settings["api_key"]:
                self.mic_btn.setChecked(False)
                self.open_settings()
                return
            self.stop_speaking()
            DATA_DIR.mkdir(exist_ok=True)
            self.recorder = subprocess.Popen(
                ["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", str(RECORDING_FILE)])
            self.mic_btn.setChecked(True)
            self.mic_btn.setText("■  Stop")
            self.statusBar().showMessage("Listening... click Stop when you finish talking")
        else:  # stop recording and send it
            self.recorder.send_signal(signal.SIGINT)  # lets arecord finish the file properly
            self.recorder.wait()
            self.recorder = None
            self.mic_btn.setChecked(False)
            self.mic_btn.setText("🎤  Talk")
            self.set_busy(True, "Converting your voice to text")
            self.run_in_background(self.transcribe, self.on_transcribed)

    def transcribe(self):
        with open(RECORDING_FILE, "rb") as audio:
            result = self.client().audio.transcriptions.create(
                model="gpt-4o-transcribe", file=audio, prompt="The speaker talks in Arabic or English.")
        return result.text.strip()

    def on_transcribed(self, text):
        minutes = RECORDING_FILE.stat().st_size / 32000 / 60  # 16000 samples/s * 2 bytes
        self.add_usage(0, minutes * TRANSCRIBE_PRICE)
        self.set_busy(False)
        if text:
            self.input.setText(text)
            self.send_message()
        else:
            self.statusBar().showMessage("I didn't hear anything, try again.", 4000)

    def toggle_voice_replies(self, on):
        self.settings["speak_replies"] = on
        save_settings(self.settings)
        if not on:
            self.stop_speaking()

    def speak(self, text):
        self.add_usage(0, len(text[:4000]) * SPEECH_PRICE)
        self.run_in_background(self.make_speech, self.play_speech, text[:4000],
                               on_fail=lambda e: self.statusBar().showMessage("Voice error: " + e))

    def make_speech(self, text):
        audio = self.client().audio.speech.create(model="gpt-4o-mini-tts", voice=self.settings["voice"], input=text)
        self.stop_speaking()
        SPEECH_FILE.write_bytes(audio.content)
        return str(SPEECH_FILE)

    def play_speech(self, path):
        self.player = subprocess.Popen(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path])

    def stop_speaking(self):
        if self.player and self.player.poll() is None:
            self.player.terminate()

    # ---------- history ----------
    def save_chat(self):
        if not self.chat_file:
            CHATS_DIR.mkdir(parents=True, exist_ok=True)
            self.chat_file = CHATS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}.json"
        title = " ".join(text_of(self.messages[0]["content"]).split())[:40]
        data = {"title": title, "messages": self.messages}
        self.chat_file.write_text(json.dumps(data, indent=1, ensure_ascii=False))
        self.refresh_chat_list()

    def refresh_chat_list(self):
        self.chat_list.clear()
        for path in sorted(CHATS_DIR.glob("*.json"), reverse=True):  # newest first
            item = QListWidgetItem(json.loads(path.read_text())["title"])
            item.setData(Qt.UserRole, str(path))
            self.chat_list.addItem(item)
            if path == self.chat_file:
                self.chat_list.setCurrentItem(item)

    def open_chat(self, item):
        self.update_memory_in_background()
        self.chat_file = Path(item.data(Qt.UserRole))
        self.messages = json.loads(self.chat_file.read_text())["messages"]
        self.chat_view.clear()
        for m in self.messages:
            self.show_message(m["role"], text_of(m["content"]))

    def new_chat(self):
        self.update_memory_in_background()
        self.messages = []
        self.chat_file = None
        self.set_attachment(None)
        self.chat_view.clear()
        self.chat_list.clearSelection()
        self.input.setFocus()

    def delete_chat(self):
        if not self.chat_file:
            return
        answer = QMessageBox.question(self, "Delete chat", "Delete this conversation?")
        if answer == QMessageBox.Yes:
            self.chat_file.unlink()
            self.memory_dirty = False
            self.new_chat()
            self.refresh_chat_list()

    # ---------- memory ----------
    def update_memory(self, messages):
        """Ask a cheap model to merge new facts about the user into the saved memory."""
        conversation = "\n".join(f"{m['role']}: {text_of(m['content'])}" for m in messages)
        prompt = (
            f"Current notes about the user:\n{self.settings['memory'] or '(none)'}\n\n"
            f"New conversation:\n{conversation}\n\n"
            "Update the notes with lasting facts about the user (name, work, interests, goals, preferences). "
            "Ignore one-time questions. Keep it a short bullet list. Return only the notes."
        )
        return self.client().responses.create(model=MEMORY_MODEL, input=prompt)

    def update_memory_in_background(self):
        if not self.memory_dirty or (self.memory_worker and self.memory_worker.isRunning()):
            return
        self.memory_dirty = False
        self.memory_worker = self.run_in_background(
            self.update_memory, self.on_memory, list(self.messages), on_fail=lambda e: None)

    def on_memory(self, response):
        self.add_usage(response.usage.total_tokens, token_cost(MEMORY_MODEL, response.usage))
        self.settings["memory"] = response.output_text.strip()
        save_settings(self.settings)
        self.statusBar().showMessage("Memory updated", 3000)

    def closeEvent(self, event):
        """Before closing, remember anything new from the current chat."""
        self.stop_speaking()
        if self.recorder:
            self.recorder.terminate()
        for worker in list(self.workers):
            worker.wait()
        if self.memory_dirty:
            try:
                self.on_memory(self.update_memory(self.messages))
            except Exception:
                pass  # no internet etc. - just close
        event.accept()

    def open_settings(self):
        if SettingsDialog(self.settings, self).exec():
            self.load_models()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setDesktopFileName("myai")
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.svg"))))
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
