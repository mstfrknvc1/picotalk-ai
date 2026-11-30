from machine import I2S, Pin
import gc
import struct
import time

HIZ = 16000
SURE = 5
KANAL = 0  # L/R GND: sol (0); L/R 3V3: sag (1).
DOSYA = "/kayit.wav"


def kaydet():
    gc.collect()
    ses = bytearray(HIZ * SURE * 2)
    tampon = bytearray(1024)
    print("Hazirlaniliyor...")
    time.sleep(1)
    print("KONUSUN (%d saniye)" % SURE)

    mic = I2S(
        1, sck=Pin(10), ws=Pin(11), sd=Pin(12), mode=I2S.RX,
        bits=32, format=I2S.STEREO, rate=HIZ, ibuf=4096,
    )
    konum = 0
    try:
        while konum < len(ses):
            okunan = mic.readinto(tampon)
            if not okunan or okunan % 8:
                raise OSError("Eksik I2S stereo cercevesi")
            for i in range(KANAL * 4, okunan, 8):
                ornek = struct.unpack_from("<i", tampon, i)[0] >> 14
                struct.pack_into("<h", ses, konum, max(-32768, min(32767, ornek)))
                konum += 2
                if konum == len(ses):
                    break
    finally:
        mic.deinit()

    baslik = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", konum + 36, b"WAVE", b"fmt ", 16, 1, 1, HIZ,
        HIZ * 2, 2, 16, b"data", konum,
    )
    with open(DOSYA, "wb") as wav:
        wav.write(baslik)
        wav.write(ses)
    print("Kayit tamamlandi:", DOSYA)


if __name__ == "__main__":
    kaydet()
