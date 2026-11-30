"""Asistan ses yanıtlarını ayrı WAV dosyaları olarak saklar."""
from ses_deposu import RESPONSES, save_audio


def save_response(wav, *, directory=None):
    if not wav.startswith(b"RIFF"):
        raise ValueError("Yanıt geçerli bir WAV dosyası olmalı.")
    return save_audio(wav, directory if directory is not None else RESPONSES, "yanit")
