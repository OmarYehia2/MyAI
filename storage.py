"""Saving and loading your data in ~/.myai (settings, usage, chats)."""
import json
import os
from datetime import datetime

from config import CHATS_DIR, DATA_DIR, DEFAULT_SETTINGS, SETTINGS_FILE, USAGE_FILE
from text_tools import text_of


# ---------- settings ----------
def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    if SETTINGS_FILE.exists():
        settings.update(json.loads(SETTINGS_FILE.read_text()))
    return settings


def save_settings(settings):
    DATA_DIR.mkdir(exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2, ensure_ascii=False))
    os.chmod(SETTINGS_FILE, 0o600)  # only you can read the file (it holds the API key)


# ---------- usage (tokens and cost) ----------
def load_usage():
    if USAGE_FILE.exists():
        return json.loads(USAGE_FILE.read_text())
    return {"tokens": 0, "cost": 0.0}


def save_usage(usage):
    DATA_DIR.mkdir(exist_ok=True)
    USAGE_FILE.write_text(json.dumps(usage))


# ---------- chats ----------
def save_chat(path, messages):
    """Save a conversation. Pass path=None for a new chat; returns the file path."""
    if path is None:
        CHATS_DIR.mkdir(parents=True, exist_ok=True)
        path = CHATS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    title = " ".join(text_of(messages[0]["content"]).split())[:40]
    path.write_text(json.dumps({"title": title, "messages": messages}, indent=1, ensure_ascii=False))
    return path


def list_chats():
    """All saved chats as (title, path), newest first."""
    return [(json.loads(p.read_text())["title"], p) for p in sorted(CHATS_DIR.glob("*.json"), reverse=True)]


def load_chat(path):
    return json.loads(path.read_text())["messages"]
