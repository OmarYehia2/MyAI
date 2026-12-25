# MyAI

A simple, lightweight desktop AI assistant for Ubuntu built with Python, PySide6, and the OpenAI API.

## Features

- **Chat** with live model selection (defaults to `chat-latest`, automatically loads models from your OpenAI account)
- **Local Chat History & Memory** — saves conversations in `~/.myai/chats/` and remembers useful context across chats
- **File Upload** — attach PDF, TXT/MD, and image files and ask questions about them
- **Web Search** — toggle live web search when you need up-to-date answers
- **Image Generation** — describe an image and generate it right inside the chat (`~/.myai/images/`)
- **Voice Input & Output** — record voice messages in Arabic or English (`arecord`) and read replies aloud (`ffplay`)
- **Usage Tracking** — tracks tokens and estimated API cost locally
- **Settings** — stores your API key locally in `~/.myai/settings.json` (permissions `600`, never committed to git)

## Requirements

- Ubuntu / Linux with Python 3.10+
- `arecord` (from `alsa-utils`) and `ffplay` (from `ffmpeg`) for voice features
- An OpenAI API key

## Quick Start

```bash
git clone https://github.com/OmarYehia2/MyAI.git
cd MyAI
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

On first launch, open **Settings**, paste your OpenAI API key, and click **Save**.
