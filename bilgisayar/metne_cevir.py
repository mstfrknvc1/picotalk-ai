"""Whisper ile Türkçe konuşma tanıma; komut satırı ayarı gerektirmez."""
from pathlib import Path
import wave

from ses_deposu import RAW

WHISPER_CACHE = Path(__file__).resolve().parent / ".whisper-cache" / "hub"


def tanima_motoru():
    import numpy as np
    from faster_whisper import WhisperModel

    snapshots = WHISPER_CACHE / "models--Systran--faster-whisper-small" / "snapshots"
    installed = sorted((p for p in snapshots.glob("*") if (p / "model.bin").is_file()
                        and (p / "config.json").is_file()
                        and (p / "tokenizer.json").is_file()),
                       key=lambda p: p.stat().st_mtime, reverse=True)
    source = str(installed[0]) if installed else "small"
    whisper = WhisperModel(source, device="cpu", compute_type="int8", download_root=str(WHISPER_CACHE))

    def tani(pcm):
        audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
        if not audio.size:
            return ""
        segments, _ = whisper.transcribe(
            audio, language="tr", task="transcribe",
            vad_filter=True, condition_on_previous_text=False,
        )
        return " ".join(segment.text.strip() for segment in segments)
    return tani


def metne_cevir(dosya):
    with wave.open(str(dosya), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
            raise ValueError("16 kHz, 16 bit, mono PCM WAV kullanın.")
        pcm = wav.readframes(wav.getnframes())
    return tanima_motoru()(pcm)


def main():
    try:
        # USB kaydı varsa onu, yoksa en yeni Bluetooth kaydını kullan.
        dosya = Path(__file__).resolve().with_name("kayit.wav")
        if not dosya.is_file():
            dosya = max(RAW.glob("*.wav"), key=lambda p: p.stat().st_mtime, default=None)
        if dosya is None:
            raise ValueError("Çözümlenecek ses kaydı bulunamadı.")
        print(f"Kayıt: {dosya}", flush=True)
        metin = metne_cevir(dosya)
    except (OSError, EOFError, ValueError, wave.Error, ImportError, RuntimeError) as hata:
        raise SystemExit(f"Hata: {hata}") from None
    if not metin:
        raise SystemExit("Konuşma algılanmadı. WAV dosyasını dinleyip mikrofon kanalını kontrol edin.")
    print(metin)


if __name__ == "__main__":
    main()
