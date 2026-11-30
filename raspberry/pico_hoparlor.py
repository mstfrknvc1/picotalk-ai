import struct


ADIMLAR = (
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31,
    34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143,
    157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494,
    544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552,
    1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026,
    4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442,
    11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623,
    27086, 29794, 32767,
)
INDEKS_FARKI = (-1, -1, -1, -1, 2, 4, 6, 8)
DOSYA = "/yanit.wav"


class BellekDosyasi:
    def __init__(self, veri):
        self.veri = veri
        self.konum = 0

    def tell(self):
        return self.konum

    def seek(self, konum):
        self.konum = konum

    def read(self, boyut):
        veri = self.veri[self.konum:self.konum + boyut]
        self.konum += len(veri)
        return bytes(veri)

    def readinto(self, tampon):
        veri = self.veri[self.konum:self.konum + len(tampon)]
        self.konum += len(veri)
        tampon[:len(veri)] = veri
        return len(veri)


def wav_bilgisi(dosya):
    baslik = dosya.read(12)
    if len(baslik) != 12 or baslik[:4] != b"RIFF" or baslik[8:] != b"WAVE":
        raise ValueError("RIFF WAV bekleniyor.")
    bicim = None
    ornek_sayisi = None
    while True:
        parca = dosya.read(8)
        if len(parca) != 8:
            raise ValueError("WAV ses verisi bulunamadi.")
        etiket, boyut = struct.unpack("<4sI", parca)
        sonraki = dosya.tell() + boyut + (boyut & 1)
        if etiket == b"fmt " and boyut >= 20:
            codec, kanal, hiz, _, blok, bit, ek, blok_ornek = struct.unpack(
                "<HHIIHHHH", dosya.read(20)
            )
            if (codec != 17 or kanal != 1 or hiz != 8000 or bit != 4
                    or ek < 2 or not 5 <= blok <= 1024 or blok_ornek != 1 + 2 * (blok - 4)):
                raise ValueError("8 kHz mono IMA ADPCM WAV bekleniyor.")
            bicim = (hiz, blok, blok_ornek)
        elif etiket == b"fact" and boyut >= 4:
            ornek_sayisi = struct.unpack("<I", dosya.read(4))[0]
        elif etiket == b"data":
            if bicim is None:
                raise ValueError("WAV bicimi bulunamadi.")
            _, blok, blok_ornek = bicim
            if boyut % blok:
                raise ValueError("Eksik ADPCM blok boyutu.")
            kapasite = boyut // blok * blok_ornek
            if ornek_sayisi is None:
                ornek_sayisi = kapasite
            if not 0 < ornek_sayisi <= kapasite:
                raise ValueError("Gecersiz WAV ornek sayisi.")
            return bicim + (ornek_sayisi,)
        dosya.seek(sonraki)


def blok_coz(blok, cikti, ornek_sayisi):
    tahmin, indeks, _ = struct.unpack_from("<hBB", blok)
    if indeks >= len(ADIMLAR):
        raise ValueError("Gecersiz ADPCM adim indeksi.")
    struct.pack_into("<h", cikti, 0, tahmin)
    for ornek in range(1, ornek_sayisi):
        nibble = ornek - 1
        kod = (blok[4 + (nibble >> 1)] >> (4 * (nibble & 1))) & 15
        adim = ADIMLAR[indeks]
        fark = adim >> 3
        if kod & 4:
            fark += adim
        if kod & 2:
            fark += adim >> 1
        if kod & 1:
            fark += adim >> 2
        tahmin = max(-32768, min(32767, tahmin - fark if kod & 8 else tahmin + fark))
        indeks = max(0, min(88, indeks + INDEKS_FARKI[kod & 7]))
        struct.pack_into("<h", cikti, ornek * 2, tahmin)


def akisi_cal(dosya):
    from machine import I2S, Pin
    import time

    hiz, blok_bayt, blok_ornek, kalan = wav_bilgisi(dosya)
    blok = bytearray(blok_bayt)
    pcm = bytearray(blok_ornek * 2)
    gorunum = memoryview(pcm)
    hoparlor = I2S(
        0, sck=Pin(16), ws=Pin(17), sd=Pin(18), mode=I2S.TX,
        bits=16, format=I2S.MONO, rate=hiz, ibuf=1024,
    )
    try:
        while kalan:
            if dosya.readinto(blok) != blok_bayt:
                raise OSError("ADPCM ses dosyasi eksik.")
            ornek_sayisi = min(kalan, blok_ornek)
            blok_coz(blok, pcm, ornek_sayisi)
            if hoparlor.write(gorunum[:ornek_sayisi * 2]) != ornek_sayisi * 2:
                raise OSError("I2S ses yazimi tamamlanamadi.")
            kalan -= ornek_sayisi
        hoparlor.write(bytes(1024))
        time.sleep_ms(100)
    finally:
        hoparlor.deinit()


def cal(yol=DOSYA):
    with open(yol, "rb") as dosya:
        akisi_cal(dosya)


if __name__ == "__main__":
    cal()
