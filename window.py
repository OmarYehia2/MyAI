"""The main window: sidebar, chat area, buttons, and what each button does."""
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPlainTextEdit, QPushButton, QTextBrowser, QVBoxLayout, QWidget,
)

import audio
import openai_api
import storage
from chat_display import add_message
from config import (
    DEFAULT_MODEL, IMAGE_MODEL, IMAGE_PREFIX, IMAGE_TYPES, MEMORY_MODEL, MODELS, RECORDING_FILE, SPEECH_FILE,
    SPEECH_PRICE, TRANSCRIBE_PRICE, WEB_SEARCH_PRICE,
)
from settings_dialog import SettingsDialog
from text_tools import file_to_parts, text_of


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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MyAI")
        self.resize(1100, 720)
        self.settings = storage.load_settings()
        self.messages = []         # current conversation: [{"role": ..., "content": ...}]
        self.chat_file = None      # file where the current conversation is saved
        self.memory_dirty = False  # True when the chat has new info not yet added to memory
        self.workers = []          # background tasks that are still running
        self.code_snippets = []    # code blocks shown in the chat (for the "Copy" links)
        self.memory_worker = None
        self.recorder = None       # arecord process while recording your voice
        self.player = None         # ffplay process while reading a reply aloud
        self.attachment = None     # file attached to the next message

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
        chats_label = QLabel("CHATS")
        chats_label.setObjectName("section")
        side = QVBoxLayout()
        side.addWidget(QLabel("<h2>MyAI</h2>"))
        side.addWidget(new_btn)
        side.addWidget(chats_label)
        side.addWidget(self.chat_list, 1)
        side.addWidget(delete_btn)
        side.addWidget(settings_btn)
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setLayout(side)
        sidebar.setFixedWidth(250)

        # ----- Top bar: model picker, web search, voice replies -----
        self.model_box = QComboBox()  # click it to pick a model from the list
        self.model_box.setMaxVisibleItems(20)
        self.model_box.addItems(MODELS)
        self.model_box.setCurrentText(self.settings["model"])
        self.model_box.setMinimumWidth(220)
        self.web_btn = QPushButton("🌐  Web search")
        self.web_btn.setCheckable(True)  # green = MyAI may search the internet
        self.web_btn.setChecked(self.settings["web_search"])
        self.web_btn.setToolTip("When green, MyAI can search the internet for fresh information")
        self.web_btn.toggled.connect(self.toggle_web_search)
        self.speak_btn = QPushButton("🔊  Voice replies")
        self.speak_btn.setCheckable(True)  # green = every reply is read aloud
        self.speak_btn.setChecked(self.settings["speak_replies"])
        self.speak_btn.setToolTip("When green, every reply is read aloud")
        self.speak_btn.toggled.connect(self.toggle_voice_replies)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 8)
        top.addWidget(QLabel("Model:"))
        top.addWidget(self.model_box)
        top.addStretch()
        top.addWidget(self.web_btn)
        top.addWidget(self.speak_btn)
        topbar = QWidget()
        topbar.setObjectName("topbar")
        topbar.setLayout(top)

        # ----- Chat area -----
        self.chat_view = QTextBrowser()
        self.chat_view.setOpenLinks(False)  # we handle links ourselves (Copy links, images, web links)
        self.chat_view.anchorClicked.connect(self.on_link)
        self.chat_view.document().setDocumentMargin(16)
        self.chat_view.setPlaceholderText("How can I help you today?\n\n"
                                          "💬 Type a message   🎤 Talk   📎 Attach a file   🎨 Create an image")

        # ----- Attached file chip (click to remove) -----
        self.chip = QPushButton()
        self.chip.setObjectName("chip")
        self.chip.setToolTip("Click to remove the file")
        self.chip.clicked.connect(lambda: self.set_attachment(None))
        self.chip.hide()
        chip_row = QHBoxLayout()
        chip_row.addWidget(self.chip)
        chip_row.addStretch()

        # ----- Bottom: attach, message box, image, talk, send -----
        self.input = QPlainTextEdit()  # Enter = send, Shift+Enter = new line (see eventFilter)
        self.input.setObjectName("input")
        self.input.setPlaceholderText("Message MyAI...  (Shift+Enter for a new line)")
        self.input.setFixedHeight(50)
        self.input.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # the box grows instead
        self.input.installEventFilter(self)
        self.input.textChanged.connect(self.resize_input)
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
        bottom = QHBoxLayout()
        bottom.addWidget(self.attach_btn)
        bottom.addWidget(self.input, 1)
        for btn in (self.image_btn, self.mic_btn, self.send_btn):
            bottom.addWidget(btn)
        for btn in (self.attach_btn, self.image_btn, self.mic_btn, self.send_btn):
            btn.setMinimumHeight(50)

        # ----- Put it all together -----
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
        self.usage = storage.load_usage()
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

    # ---------- small helpers ----------
    def key(self):
        return self.settings["api_key"]

    def show_message(self, role, text):
        add_message(self.chat_view, role, text, self.code_snippets)

    def on_link(self, url):
        """Copy links copy their code block; other links open in the browser / image viewer."""
        if url.scheme() == "copy":
            QApplication.clipboard().setText(self.code_snippets[int(url.path())])
            self.statusBar().showMessage("✅ Code copied", 2500)
        else:
            QDesktopServices.openUrl(url)

    def eventFilter(self, obj, event):
        """In the message box: Enter sends, Shift+Enter adds a new line."""
        if obj is self.input and event.type() == QEvent.KeyPress and event.key() in (Qt.Key_Return, Qt.Key_Enter):
            if not event.modifiers() & Qt.ShiftModifier:
                self.send_message()
                return True
        return super().eventFilter(obj, event)

    def resize_input(self):
        """Grow the message box with its text (up to about 6 lines)."""
        lines = self.input.document().size().height()
        height = int(lines * self.input.fontMetrics().lineSpacing()) + 36
        self.input.setFixedHeight(max(50, min(height, 170)))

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

    # ---------- usage ----------
    def add_usage(self, tokens, cost):
        self.usage["tokens"] += tokens
        self.usage["cost"] += cost
        storage.save_usage(self.usage)
        self.show_usage(f"Last: {tokens:,} tokens · ${cost:.4f}   |   ")

    def show_usage(self, last=""):
        self.usage_label.setText(f"{last}Total: {self.usage['tokens']:,} tokens · ${self.usage['cost']:.4f}")

    def reset_usage(self):
        if QMessageBox.question(self, "Reset usage", "Reset the token and cost counter to zero?") == QMessageBox.Yes:
            self.usage = {"tokens": 0, "cost": 0.0}
            storage.save_usage(self.usage)
            self.show_usage()

    # ---------- models ----------
    def load_models(self):
        """Fill the model list with the chat models your account can use."""
        if not self.key():
            return
        self.models_worker = self.run_in_background(
            openai_api.list_chat_models, self.on_models, self.key(),
            on_fail=lambda e: self.statusBar().showMessage("Could not load models: " + e))

    def on_models(self, chat_models):
        current = self.model_box.currentText()
        self.model_box.clear()
        self.model_box.addItems(chat_models)
        self.model_box.setCurrentText(current if current in chat_models else DEFAULT_MODEL)

    # ---------- chat ----------
    def send_message(self):
        text = self.input.toPlainText().strip()
        if not text and not self.attachment:
            return
        if not text:
            text = "Describe or summarize this file."
        if not self.key():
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
        storage.save_settings(self.settings)
        web = self.web_btn.isChecked()
        self.set_busy(True, "Searching the web" if web else "Thinking")
        self.run_in_background(openai_api.ask, self.on_reply, self.key(), self.settings["model"],
                               list(self.messages), web, self.settings["memory"])

    def on_reply(self, response):
        reply = response.output_text
        searches = sum(1 for item in response.output if item.type == "web_search_call")
        cost = openai_api.token_cost(response.model, response.usage) + searches * WEB_SEARCH_PRICE
        self.add_usage(response.usage.total_tokens, cost)
        self.messages.append({"role": "assistant", "content": reply})
        self.show_message("assistant", reply)
        self.save_chat()
        self.memory_dirty = True
        self.set_busy(False)
        if self.speak_btn.isChecked():
            self.speak(reply)

    def toggle_web_search(self, on):
        self.settings["web_search"] = on
        storage.save_settings(self.settings)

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
            self.input.setPlaceholderText("Message MyAI...  (Shift+Enter for a new line)")
        self.chip.setVisible(path is not None)

    # ---------- image generation ----------
    def create_image(self):
        prompt = self.input.toPlainText().strip()
        if not prompt:
            self.input.setFocus()
            self.statusBar().showMessage("First describe the image in the message box, then click 🎨 Image", 5000)
            return
        if not self.key():
            self.open_settings()
            return
        self.input.clear()
        self.show_message("user", "🎨 " + prompt)
        self.messages.append({"role": "user", "content": "Create an image: " + prompt})
        self.set_busy(True, "Creating your image (this can take a minute)")
        self.run_in_background(openai_api.generate_image, self.on_image, self.key(), prompt)

    def on_image(self, result):
        path, usage = result
        if usage:
            self.add_usage(usage.total_tokens, openai_api.token_cost(IMAGE_MODEL, usage))
        self.messages.append({"role": "assistant", "content": IMAGE_PREFIX + path})
        self.show_message("assistant", IMAGE_PREFIX + path)
        self.save_chat()
        self.set_busy(False)
        self.statusBar().showMessage("Image saved to " + path, 6000)

    # ---------- voice ----------
    def toggle_recording(self):
        if self.recorder is None:  # start recording
            if not self.key():
                self.mic_btn.setChecked(False)
                self.open_settings()
                return
            audio.stop(self.player)
            self.recorder = audio.start_recording()
            self.mic_btn.setChecked(True)
            self.mic_btn.setText("■  Stop")
            self.statusBar().showMessage("Listening... click Stop when you finish talking")
        else:  # stop recording and send it
            audio.stop_recording(self.recorder)
            self.recorder = None
            self.mic_btn.setChecked(False)
            self.mic_btn.setText("🎤  Talk")
            self.set_busy(True, "Converting your voice to text")
            self.run_in_background(openai_api.transcribe, self.on_transcribed, self.key(), RECORDING_FILE)

    def on_transcribed(self, text):
        self.add_usage(0, audio.recording_minutes() * TRANSCRIBE_PRICE)
        self.set_busy(False)
        if text:
            self.input.setPlainText(text)
            self.send_message()
        else:
            self.statusBar().showMessage("I didn't hear anything, try again.", 4000)

    def toggle_voice_replies(self, on):
        self.settings["speak_replies"] = on
        storage.save_settings(self.settings)
        if not on:
            audio.stop(self.player)

    def speak(self, text):
        text = text[:4000]
        self.add_usage(0, len(text) * SPEECH_PRICE)
        self.run_in_background(openai_api.make_speech, self.play_speech, self.key(), self.settings["voice"], text,
                               on_fail=lambda e: self.statusBar().showMessage("Voice error: " + e))

    def play_speech(self, mp3_bytes):
        audio.stop(self.player)
        SPEECH_FILE.write_bytes(mp3_bytes)
        self.player = audio.play(SPEECH_FILE)

    # ---------- history ----------
    def save_chat(self):
        self.chat_file = storage.save_chat(self.chat_file, self.messages)
        self.refresh_chat_list()

    def refresh_chat_list(self):
        self.chat_list.clear()
        for title, path in storage.list_chats():
            item = QListWidgetItem(title)
            item.setData(Qt.UserRole, str(path))
            self.chat_list.addItem(item)
            if path == self.chat_file:
                self.chat_list.setCurrentItem(item)

    def open_chat(self, item):
        self.update_memory_in_background()
        self.chat_file = Path(item.data(Qt.UserRole))
        self.messages = storage.load_chat(self.chat_file)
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
        if QMessageBox.question(self, "Delete chat", "Delete this conversation?") == QMessageBox.Yes:
            self.chat_file.unlink()
            self.memory_dirty = False
            self.new_chat()
            self.refresh_chat_list()

    # ---------- memory ----------
    def update_memory_in_background(self):
        if not self.memory_dirty or (self.memory_worker and self.memory_worker.isRunning()):
            return
        self.memory_dirty = False
        self.memory_worker = self.run_in_background(
            openai_api.update_memory, self.on_memory, self.key(), self.settings["memory"], list(self.messages),
            on_fail=lambda e: None)

    def on_memory(self, response):
        self.add_usage(response.usage.total_tokens, openai_api.token_cost(MEMORY_MODEL, response.usage))
        self.settings["memory"] = response.output_text.strip()
        storage.save_settings(self.settings)
        self.statusBar().showMessage("Memory updated", 3000)

    # ---------- settings and closing ----------
    def open_settings(self):
        if SettingsDialog(self.settings, self).exec():
            self.load_models()

    def closeEvent(self, event):
        """Before closing, remember anything new from the current chat."""
        audio.stop(self.player)
        if self.recorder:
            self.recorder.terminate()
        for worker in list(self.workers):
            worker.wait()
        if self.memory_dirty:
            try:
                self.on_memory(openai_api.update_memory(self.key(), self.settings["memory"], self.messages))
            except Exception:
                pass  # no internet etc. - just close
        event.accept()
