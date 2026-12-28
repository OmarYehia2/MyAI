"""Every call to the OpenAI API lives here. Each function gets your API key as its first argument."""
import base64
from datetime import datetime

from openai import OpenAI

from config import (
    DEFAULT_PRICE, IMAGE_MODEL, IMAGES_DIR, INSTRUCTIONS, MEMORY_MODEL, NOT_CHAT, PRICES,
    SPEECH_MODEL, TRANSCRIBE_MODEL,
)
from text_tools import text_of


def token_cost(model, usage):
    """Estimated $ cost of a request from its token usage."""
    matches = [name for name in PRICES if model.startswith(name)]
    price_in, price_out = PRICES[max(matches, key=len)] if matches else DEFAULT_PRICE
    return (usage.input_tokens * price_in + usage.output_tokens * price_out) / 1_000_000


def list_chat_models(api_key):
    """Names of the models your account can chat with."""
    ids = sorted(m.id for m in OpenAI(api_key=api_key).models.list())
    return [m for m in ids if not any(word in m for word in NOT_CHAT)]


def ask(api_key, model, messages, web_search, memory):
    """Send the conversation and get MyAI's reply (a Response object)."""
    instructions = INSTRUCTIONS
    if memory:
        instructions += "\n\nWhat you know about the user:\n" + memory
    tools = [{"type": "web_search"}] if web_search else []
    return OpenAI(api_key=api_key).responses.create(model=model, input=messages, instructions=instructions, tools=tools)


def generate_image(api_key, prompt):
    """Create an image, save it in ~/.myai/images and return (path, usage)."""
    result = OpenAI(api_key=api_key).images.generate(model=IMAGE_MODEL, prompt=prompt, size="1024x1024", quality="medium")
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    path = IMAGES_DIR / f"{datetime.now():%Y%m%d-%H%M%S}.png"
    path.write_bytes(base64.b64decode(result.data[0].b64_json))
    return str(path), result.usage


def transcribe(api_key, audio_path):
    """Voice recording -> text (Arabic or English)."""
    with open(audio_path, "rb") as audio:
        result = OpenAI(api_key=api_key).audio.transcriptions.create(
            model=TRANSCRIBE_MODEL, file=audio, prompt="The speaker talks in Arabic or English.")
    return result.text.strip()


def make_speech(api_key, voice, text):
    """Text -> spoken audio (mp3 bytes)."""
    return OpenAI(api_key=api_key).audio.speech.create(model=SPEECH_MODEL, voice=voice, input=text).content


def update_memory(api_key, memory, messages):
    """Ask a cheap model to merge new facts about the user into the saved memory notes."""
    conversation = "\n".join(f"{m['role']}: {text_of(m['content'])}" for m in messages)
    prompt = (
        f"Current notes about the user:\n{memory or '(none)'}\n\n"
        f"New conversation:\n{conversation}\n\n"
        "Update the notes with lasting facts about the user (name, work, interests, goals, preferences). "
        "Ignore one-time questions. Keep it a short bullet list. Return only the notes."
    )
    return OpenAI(api_key=api_key).responses.create(model=MEMORY_MODEL, input=prompt)
