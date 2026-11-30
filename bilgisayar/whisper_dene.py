"""Kaydedilmiş WAV dosyalarında yerel Whisper denemesi."""
import time
import wave

from metne_cevir import tanima_motoru
from ses_deposu import RAW
from ses_iyilestir import improve_pcm


def cli():
    files = sorted(RAW.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)[:3]
    if not files:
        raise SystemExit("Denenecek ses kaydı bulunamadı.")
    print("Whisper small hazırlanıyor (CPU, int8)…", flush=True)
    recognize = tanima_motoru()
    for path in files:
        with wave.open(str(path), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
                raise SystemExit(f"16 kHz mono 16 bit WAV gerekli: {path.name}")
            pcm = wav.readframes(wav.getnframes())
        processed, _ = improve_pcm(pcm)
        started = time.perf_counter()
        text = recognize(processed)
        print(f"{path.name}: {text or '(Konuşma algılanmadı.)'} "
              f"[{time.perf_counter() - started:.2f} sn]", flush=True)


if __name__ == "__main__":
    cli()
