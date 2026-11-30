import asyncio
from datetime import datetime
import struct
import wave

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakError
from metne_cevir import tanima_motoru
from yanit_arsivi import save_response
from ses_iyilestir import improve_pcm, save_processed
from ses_deposu import RAW

CONTROL = "8b62d231-ecd4-4cfc-b2c1-cf25aae60290"
AUDIO = "8b62d232-ecd4-4cfc-b2c1-cf25aae60290"
SPEAKER = "8b62d233-ecd4-4cfc-b2c1-cf25aae60290"
RATE = 16000
MAX_SECONDS = 4
RECORDINGS = RAW


async def record(client, *, show_status=False):
    incoming = asyncio.Queue()
    await client.start_notify(AUDIO, lambda _, data: incoming.put_nowait(data))
    try:
        await client.write_gatt_char(CONTROL, b"R", response=True)
        if show_status:
            print("Hazır. Butona basılı tutarak konuş, bitince bırak.", flush=True)
        recording = False
        printed_seconds = 0
        full = False
        progress_deadline = None
        while client.is_connected:
            try:
                status = await asyncio.wait_for(incoming.get(), timeout=1)
            except TimeoutError:
                if progress_deadline is not None and asyncio.get_running_loop().time() > progress_deadline:
                    raise RuntimeError("Pico kayıt başladıktan sonra yanıt vermeyi bıraktı.")
                continue
            if status == b"S":
                progress_deadline = asyncio.get_running_loop().time() + MAX_SECONDS + 8
                recording = True
                if show_status:
                    print(f"Kayıt başladı (en fazla {MAX_SECONDS} saniye) ", end="", flush=True)
                continue
            if len(status) == 2 and status[:1] == b"T" and recording:
                progress_deadline = asyncio.get_running_loop().time() + 8
                seconds = min(status[1], MAX_SECONDS)
                if show_status and seconds > printed_seconds:
                    print("." * (seconds - printed_seconds), end="", flush=True)
                printed_seconds = max(printed_seconds, seconds)
                continue
            if status == b"L" and recording:
                progress_deadline = asyncio.get_running_loop().time() + 8
                full = True
                if show_status:
                    print("\nYer doldu, alınan kayıt işleniyor. Yeni kayıt için butonu bırakıp tekrar bas.", flush=True)
                continue
            break
        else:
            raise ConnectionError("Pico'nun Bluetooth bağlantısı kesildi.")
        if status == b"Z":
            if recording and show_status and not full:
                print(flush=True)
            return b""
        if len(status) != 6:
            raise RuntimeError("Pico mikrofon kaydını tamamlayamadı.")
        chunk_size, record_bytes = struct.unpack("<HI", status)
        if (not 18 <= chunk_size <= 242 or chunk_size % 2
                or not 0 < record_bytes <= RATE * MAX_SECONDS * 2 or record_bytes % 2):
            raise RuntimeError("Pico geçersiz kayıt bilgisi gönderdi.")
        if show_status:
            if recording and not full:
                print(flush=True)
            print("Kayıt bitti. Ses aktarılıyor…", flush=True)
        total = (record_bytes + chunk_size - 1) // chunk_size
        packets = {}
        for first in range(0, total, 16):
            end = min(first + 16, total)
            missing = set(range(first, end))
            for _ in range(4):
                if not missing:
                    break
                start = min(missing)
                await client.write_gatt_char(CONTROL, struct.pack("<HB", start, end - start), response=True)
                while missing:
                    try:
                        chunk = await asyncio.wait_for(incoming.get(), timeout=0.55)
                    except TimeoutError:
                        break
                    if len(chunk) < 4:
                        continue
                    (index,) = struct.unpack_from("<H", chunk)
                    expected = min(chunk_size, record_bytes - index * chunk_size)
                    if index in missing and len(chunk) == expected + 2:
                        packets[index] = bytes(chunk[2:])
                        missing.remove(index)
            if missing:
                raise RuntimeError(f"Bluetooth kaydı eksik. Eksik paket: {min(missing)}.")
        return b"".join(packets[index] for index in range(total))
    finally:
        if client.is_connected:
            await client.stop_notify(AUDIO)


async def send_playback(client, wav):
    if not 60 <= len(wav) <= RATE * MAX_SECONDS * 2:
        raise ValueError("Yanıt WAV dosyası Pico'nun ses tamponuna sığmıyor.")

    incoming = asyncio.Queue()
    await client.start_notify(AUDIO, lambda _, data: incoming.put_nowait(bytes(data)))
    try:
        await client.write_gatt_char(CONTROL, b"P" + struct.pack("<I", len(wav)), response=True)
        ready = await asyncio.wait_for(incoming.get(), timeout=4)
        if len(ready) != 3 or ready[:1] != b"P":
            raise RuntimeError("Pico ses aktarımına hazır değil.")
        (chunk_size,) = struct.unpack_from("<H", ready, 1)
        if not 16 <= chunk_size <= 240:
            raise RuntimeError("Pico geçersiz hoparlör paketi boyutu bildirdi.")
        for offset in range(0, len(wav), chunk_size):
            chunk = wav[offset:offset + chunk_size]
            expected = b"A" + struct.pack("<I", offset + len(chunk))
            packet = struct.pack("<I", offset) + chunk
            for _ in range(3):
                await client.write_gatt_char(SPEAKER, packet, response=True)
                try:
                    async with asyncio.timeout(1.5):
                        while True:
                            status = await incoming.get()
                            if status == expected:
                                break
                            if status == b"E":
                                raise RuntimeError("Pico hoparlör paketini kabul etmedi.")
                    break
                except TimeoutError:
                    continue
            else:
                raise RuntimeError("Pico ses paketini zamanında doğrulamadı.")
        await client.write_gatt_char(CONTROL, b"F", response=True)
        if await asyncio.wait_for(incoming.get(), timeout=45) != b"K":
            raise RuntimeError("Pico hoparlörden çalmayı tamamlayamadı.")
    finally:
        if client.is_connected:
            await client.stop_notify(AUDIO)


def write_wav(file, pcm):
    with wave.open(file, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)


def save_recording(pcm):
    RECORDINGS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    path = RECORDINGS / f"kayit_{stamp}.wav"
    with path.open("xb") as file:
        write_wav(file, pcm)
    return path


async def main():
    from yerel_yanit import Ollama

    service = Ollama()
    print("Konuşma tanıma hazırlanıyor (Whisper)…", flush=True)
    transcribe = tanima_motoru()
    print("Bluetooth üzerinden Pico-Ses aranıyor…", flush=True)
    device = await BleakScanner.find_device_by_name("Pico-Ses", timeout=15)
    if device is None:
        raise RuntimeError("Pico-Ses bulunamadı. Pico’nun açık olduğunu kontrol edin.")
    async with BleakClient(device, winrt={"use_cached_services": False}) as client:
        while True:
            pcm = await record(client, show_status=True)
            if not pcm:
                print("Kayıt çok kısa. Konuşurken butonu basılı tut.", flush=True)
                continue
            saved = save_recording(pcm)
            print(f"Kayıt kaydedildi: {saved}", flush=True)
            pcm, metrics = improve_pcm(pcm)
            processed = save_processed(pcm, metrics, saved)
            print(f"İşlenmiş kayıt: {processed}", flush=True)
            print(f"Ses düzenlendi: başlangıç {metrics['startup_removed_ms']:.0f} ms, "
                  f"ham kırpılma %{metrics['raw']['clipped_percent']:.2f}, "
                  f"seviye {metrics['gain_db']:+.1f} dB.", flush=True)
            if not pcm:
                print("Başlangıç darbesinden sonra ses kalmadı. Yeniden konuşun.", flush=True)
                continue
            text = await asyncio.to_thread(transcribe, pcm)
            print(f"Metin (Whisper): {text}" if text else "(Konuşma algılanmadı.)", flush=True)
            if not text:
                continue
            print("Yazı Qwen (yerel Ollama) servisine gönderiliyor…", flush=True)
            try:
                _, response = await asyncio.to_thread(service.reply, text=text)
            except (RuntimeError, OSError) as error:
                print(f"Qwen yanıtı alınamadı: {error}", flush=True)
                continue
            if response:
                print(f"Asistan: {response}", flush=True)
                try:
                    wav = await asyncio.to_thread(service.prepare_audio, response)
                    response_path = save_response(wav)
                    print(f"Yanıt sesi kaydedildi: {response_path}", flush=True)
                    print("Yanıt Pico hoparlörüne gönderiliyor…", flush=True)
                    await send_playback(client, wav)
                except (BleakError, RuntimeError, ValueError, OSError, wave.Error) as error:
                    print(f"Yanıt seslendirilemedi: {error}", flush=True)


def cli():
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        raise SystemExit(f"Hata: {error}") from None


if __name__ == "__main__":
    cli()
