"""The look of the app (Qt stylesheet, works like CSS)."""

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
QPlainTextEdit#input { font-size: 15px; padding: 10px 14px; }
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
