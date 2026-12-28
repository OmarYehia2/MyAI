"""MyAI - a small desktop ChatGPT-like app using PySide6 and the OpenAI API.

Start here. The code is split by job:
  config.py           paths, models, prices (things you may want to change)
  style.py            colors and look
  window.py           the main window: buttons and what they do
  chat_display.py     drawing messages, code blocks and Copy links
  settings_dialog.py  the Settings window
  openai_api.py       every call to OpenAI (chat, images, voice, memory)
  audio.py            microphone recording and playback
  storage.py          saving settings, usage and chats in ~/.myai
  text_tools.py       LaTeX cleanup and file attachments
"""
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from style import STYLE
from window import MainWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setDesktopFileName("myai")
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.svg"))))
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
