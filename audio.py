"""Microphone recording (arecord) and audio playback (ffplay)."""
import signal
import subprocess

from config import DATA_DIR, RECORDING_FILE


def start_recording():
    """Start recording your microphone to RECORDING_FILE. Returns the recorder process."""
    DATA_DIR.mkdir(exist_ok=True)
    return subprocess.Popen(["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", str(RECORDING_FILE)])


def stop_recording(recorder):
    recorder.send_signal(signal.SIGINT)  # lets arecord finish the file properly
    recorder.wait()


def recording_minutes():
    return RECORDING_FILE.stat().st_size / 32000 / 60  # 16000 samples/s * 2 bytes


def play(path):
    """Play an audio file in the background. Returns the player process."""
    return subprocess.Popen(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", str(path)])


def stop(player):
    if player and player.poll() is None:
        player.terminate()
