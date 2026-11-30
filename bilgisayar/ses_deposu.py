"""Kayıt türlerini ayrı klasörlerde yalnızca WAV olarak saklar."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "kayitlar"
RAW = ROOT / "ham"
PROCESSED = ROOT / "islenmis"
RESPONSES = ROOT / "yanit"


def save_audio(wav, folder, prefix):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    numbers = [int(p.stem[len(prefix) + 1:]) for p in folder.glob(prefix + "_*.wav")
               if p.stem[len(prefix) + 1:].isdecimal()]
    number = max(numbers, default=0) + 1
    while True:
        path = folder / f"{prefix}_{number:06d}.wav"
        try:
            with path.open("xb") as file:
                file.write(wav)
            return path
        except FileExistsError:
            number += 1
