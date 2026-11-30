import asyncio
import audioop
from collections import deque
import io
import json
import struct
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
import wave


MODEL = "qwen2.5-coder:7b"
SWAP_NIBBLES = bytes((value << 4 & 255) | (value >> 4) for value in range(256))
SPEECH_GAIN = 1.8


class Ollama:
    def __init__(self):
        self.http = build_opener(ProxyHandler({}))
        self.history = deque(maxlen=8)

    def reply(self, *, text):
        user = {"role": "user", "content": text}
        system = {"role": "system", "content": "Türkçe konuşan bir sesli asistansın. Bir veya iki kısa cümleyle doğal Türkçe yanıt ver. Markdown kullanma."}
        payload = {
            "model": MODEL,
            "messages": [system, *self.history, user],
            "stream": False,
            "keep_alive": "10m",
            "options": {"num_ctx": 2048, "num_predict": 120},
        }
        request = Request(
            "http://127.0.0.1:11434/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with self.http.open(request, timeout=90) as response:
                result = json.load(response)
        except HTTPError as error:
            code = error.code
            error.close()
            if code == 404:
                raise RuntimeError(f"Kurulu Ollama modeli bulunamadı: {MODEL}.") from None
            raise RuntimeError(f"Ollama HTTP {code}.") from None
        except (URLError, TimeoutError):
            raise RuntimeError("Yerel Ollama'ya bağlanılamadı. Ollama'yı açıp yeniden dene.") from None
        answer = result.get("message", {}).get("content", "").strip()
        if not answer:
            raise RuntimeError("Qwen boş yanıt döndürdü.")
        self.history.extend((user, {"role": "assistant", "content": answer}))
        return text, answer

    def prepare_audio(self, text):
        wav = asyncio.run(turkce_ses(text))
        compact = ima_wav(wav)
        print(f"Pico için ses: {len(compact) / 1024:.1f} KB", flush=True)
        return compact


async def turkce_ses(text):
    from winrt.windows.media.speechsynthesis import SpeechSynthesizer
    from winrt.windows.storage.streams import DataReader

    voices = [voice for voice in SpeechSynthesizer.all_voices if voice.language.lower() == "tr-tr"]
    if not voices:
        raise RuntimeError("Windows'ta Türkçe bir ses bulunamadı.")
    voice = next((voice for voice in voices if "Tolga" in voice.display_name), voices[0])
    with SpeechSynthesizer() as synth:
        synth.voice = voice
        with await synth.synthesize_text_to_stream_async(text) as stream:
            with DataReader(stream.get_input_stream_at(0)) as reader:
                size = await reader.load_async(stream.size)
                wav = bytearray(size)
                reader.read_bytes(wav)
                return bytes(wav)


def boost_speech(pcm):
    boosted = bytearray(len(pcm))
    knee = 23000
    headroom = 9000
    for offset, (sample,) in enumerate(struct.iter_unpack("<h", pcm)):
        level = abs(sample) * SPEECH_GAIN
        if level > knee:
            excess = level - knee
            level = knee + headroom * excess / (headroom + excess)
        struct.pack_into("<h", boosted, offset * 2, int(-level if sample < 0 else level))
    return boosted


def ima_wav(wav):
    rate = 8000
    block_size = 256
    samples_per_block = 1 + 2 * (block_size - 4)
    with wave.open(io.BytesIO(wav), "rb") as source:
        if source.getnchannels() != 1 or source.getsampwidth() != 2:
            raise RuntimeError("Windows sesi beklenen mono 16 bit biçiminde değil.")
        pcm = source.readframes(source.getnframes())
        pcm, _ = audioop.ratecv(pcm, 2, 1, source.getframerate(), rate, None, 3, 1)
    pcm = boost_speech(pcm)

    blocks = bytearray()
    index = 0
    block_bytes = samples_per_block * 2
    for offset in range(0, len(pcm), block_bytes):
        samples = pcm[offset:offset + block_bytes]
        samples += samples[-2:] * ((block_bytes - len(samples)) // 2)
        (predictor,) = struct.unpack_from("<h", samples)
        blocks.extend(struct.pack("<hBB", predictor, index, 0))
        encoded, (_, index) = audioop.lin2adpcm(samples[2:], 2, (predictor, index))
        blocks.extend(encoded.translate(SWAP_NIBBLES))

    fmt = struct.pack("<HHIIHHHH", 0x11, 1, rate, rate * block_size // samples_per_block,
                      block_size, 4, 2, samples_per_block)
    chunks = (b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt
              + b"fact" + struct.pack("<II", 4, len(pcm) // 2)
              + b"data" + struct.pack("<I", len(blocks)) + blocks)
    return b"RIFF" + struct.pack("<I", len(chunks)) + chunks
