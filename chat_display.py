"""Drawing messages in the chat area: bubbles, images, code blocks with Copy links."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import (
    QColor, QFontDatabase, QTextBlockFormat, QTextCharFormat, QTextCursor, QTextFormat, QTextFrameFormat,
    QTextImageFormat,
)

from config import IMAGE_PREFIX
from text_tools import latex_to_text


def add_message(chat_view, role, text, code_snippets):
    """Add one message as a bubble (yours on the right, MyAI's on the left).
    Code found in the message is added to code_snippets (for the Copy links)."""
    cursor = chat_view.textCursor()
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
            start = cursor.position()
            cursor.insertMarkdown(latex_to_text(text))  # renders **bold**, lists, code, links
            style_code(chat_view, start, cursor.position(), code_snippets)
    bar = chat_view.verticalScrollBar()
    bar.setValue(bar.maximum())


def style_code(chat_view, start, end, code_snippets):
    """Give code blocks a dark box with a Copy link, and inline `code` a highlighted background."""
    mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)
    code_groups = []  # each code block = list of consecutive text blocks
    previous_was_code = False
    block = chat_view.document().findBlock(start)
    while block.isValid() and block.position() <= end:
        cursor = QTextCursor(block)
        is_code = block.blockFormat().hasProperty(QTextFormat.BlockCodeFence)
        if is_code:  # ``` code block
            if not previous_was_code:
                code_groups.append([])
            code_groups[-1].append(block)
            block_format = block.blockFormat()
            block_format.setBackground(QColor("#0d0d0d"))
            block_format.setLeftMargin(6)
            block_format.setRightMargin(6)
            cursor.setBlockFormat(block_format)
            cursor.select(QTextCursor.BlockUnderCursor)
            code = QTextCharFormat()
            code.setFont(mono)
            code.setFontPointSize(11)
            code.setForeground(QColor("#e6e6e6"))
            cursor.mergeCharFormat(code)
        else:  # inline `code` inside normal text
            for fragment in block:
                fragment = fragment.fragment()
                if fragment.charFormat().fontFixedPitch():
                    cursor.setPosition(fragment.position())
                    cursor.setPosition(fragment.position() + fragment.length(), QTextCursor.KeepAnchor)
                    code = QTextCharFormat()
                    code.setBackground(QColor("#3a3a3a"))
                    code.setForeground(QColor("#ffcb6b"))
                    cursor.mergeCharFormat(code)
        previous_was_code = is_code
        block = block.next()

    # Add a "Copy" link above each code block (last first, so earlier positions don't move)
    for group in reversed(code_groups):
        code = "\n".join(b.text() for b in group).replace("\u2028", "\n")
        code_snippets.append(code)
        cursor = QTextCursor(group[0])
        cursor.insertBlock()  # new empty line before the code
        cursor.movePosition(QTextCursor.PreviousBlock)
        link_line = QTextBlockFormat()
        link_line.setAlignment(Qt.AlignRight)
        link_line.setTopMargin(6)
        cursor.setBlockFormat(link_line)
        cursor.setCharFormat(QTextCharFormat())
        index = len(code_snippets) - 1
        cursor.insertHtml(f'<a href="copy:{index}" style="color:#9a9a9a; text-decoration:none">Copy</a>')
