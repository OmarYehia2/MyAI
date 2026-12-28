"""All the settings you might want to change: paths, models, prices."""
from pathlib import Path

# Where MyAI keeps your data (outside the project folder, never uploaded to GitHub)
DATA_DIR = Path.home() / ".myai"
SETTINGS_FILE = DATA_DIR / "settings.json"
CHATS_DIR = DATA_DIR / "chats"
IMAGES_DIR = DATA_DIR / "images"
USAGE_FILE = DATA_DIR / "usage.json"
RECORDING_FILE = DATA_DIR / "recording.wav"  # your last voice message
SPEECH_FILE = DATA_DIR / "reply.mp3"         # last reply read aloud

# Models
DEFAULT_MODEL = "chat-latest"  # ChatGPT's default model
MODELS = [DEFAULT_MODEL, "gpt-4o-mini", "gpt-4.1-mini", "gpt-5.4-mini", "gpt-5.5"]  # replaced by the live list from OpenAI
# Models with these words can't chat (voice, images, embeddings...), so they are hidden from the list
NOT_CHAT = ("tts", "transcribe", "image", "audio", "realtime", "live", "embedding", "moderation", "whisper", "dall-e")
MEMORY_MODEL = "gpt-4o-mini"  # cheap model used to update what MyAI remembers about you
IMAGE_MODEL = "gpt-image-2"
TRANSCRIBE_MODEL = "gpt-4o-transcribe"
SPEECH_MODEL = "gpt-4o-mini-tts"
VOICES = ["alloy", "ash", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer"]

# Instructions sent with every chat message
INSTRUCTIONS = (
    "You are MyAI, a helpful assistant. Reply in the same language the user writes in. "
    "Always put code in fenced code blocks (```language). "
    "Never use LaTeX: write math with plain Unicode symbols (× ÷ √ ² ³ π ≤ ≥ ≠ → ∑) and a/b for fractions."
)

IMAGE_PREFIX = "[image] "  # a chat message starting with this is a generated image (followed by its path)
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
