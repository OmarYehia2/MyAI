"""Helpers for message text: LaTeX cleanup and file attachments."""
import base64
import re

from config import IMAGE_TYPES

# LaTeX commands -> plain symbols (the chat view can't draw LaTeX)
LATEX_SYMBOLS = {
    r"\times": "×", r"\div": "÷", r"\cdot": "·", r"\pm": "±", r"\leq": "≤", r"\geq": "≥", r"\le": "≤",
    r"\ge": "≥", r"\neq": "≠", r"\approx": "≈", r"\infty": "∞", r"\pi": "π", r"\alpha": "α", r"\beta": "β",
    r"\gamma": "γ", r"\delta": "δ", r"\Delta": "Δ", r"\theta": "θ", r"\lambda": "λ", r"\mu": "μ",
    r"\sigma": "σ", r"\sum": "∑", r"\int": "∫", r"\rightarrow": "→", r"\Rightarrow": "⇒", r"\to": "→",
    r"\left": "", r"\right": "", r"\quad": "  ", r"\,": " ", r"\;": " ", r"\!": "",
}
SUPERSCRIPT = str.maketrans("0123456789+-n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ")
SUBSCRIPT = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def latex_to_text(text):
    """Turn LaTeX math like \\frac{a}{b} or x^{2} into readable text a/b, x². Code blocks are left alone."""
    pieces = text.split("```")
    wrap = lambda x: x if re.fullmatch(r"[\w.]+", x) else f"({x})"  # 1/2 but (a+b)/2
    for i in range(0, len(pieces), 2):  # even pieces are outside code blocks
        t = pieces[i]
        t = re.sub(r"\$\$(.+?)\$\$", r"\1", t, flags=re.S)
        t = re.sub(r"\$([^$\n]*[\\^_][^$\n]*)\$", r"\1", t)  # $...$ only if it looks like math (not prices)
        t = t.replace(r"\[", "").replace(r"\]", "").replace(r"\(", "").replace(r"\)", "")
        for _ in range(3):  # repeat for nested fractions
            t = re.sub(r"\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}", lambda m: f"{wrap(m.group(1))}/{wrap(m.group(2))}", t)
        t = re.sub(r"\\sqrt\{([^{}]*)\}", r"√(\1)", t)
        t = re.sub(r"\\(?:text|mathrm|mathbf)\{([^{}]*)\}", r"\1", t)
        t = re.sub(r"\^\{([0-9+\-n]+)\}|\^([0-9n])", lambda m: (m.group(1) or m.group(2)).translate(SUPERSCRIPT), t)
        t = re.sub(r"_\{([0-9]+)\}|_([0-9])", lambda m: (m.group(1) or m.group(2)).translate(SUBSCRIPT), t)
        for command in sorted(LATEX_SYMBOLS, key=len, reverse=True):  # longest first (\leq before \le)
            t = t.replace(command, LATEX_SYMBOLS[command])
        pieces[i] = t
    return "```".join(pieces)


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
