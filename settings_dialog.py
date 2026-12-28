"""The Settings window: API key, reply voice, memory."""
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QPlainTextEdit

from config import VOICES
from storage import save_settings


class SettingsDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.resize(520, 380)
        self.settings = settings
        self.key_edit = QLineEdit()  # starts empty so a paste never doubles the key
        self.key_edit.setEchoMode(QLineEdit.Password)
        self.key_edit.setPlaceholderText("Key saved - leave empty to keep it" if settings["api_key"] else "sk-...")
        self.voice_box = QComboBox()
        self.voice_box.addItems(VOICES)
        self.voice_box.setCurrentText(settings["voice"])
        self.memory_edit = QPlainTextEdit(settings["memory"])
        self.memory_edit.setPlaceholderText("Facts about you that MyAI remembers in every chat (updated automatically).")
        form = QFormLayout(self)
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
