# Raspberry Pi Pico W tarafı

Pico W üzerinde MicroPython çalışır. Donanım bağlantıları ve tam kurulum
[ana README](../README.md) içindedir. Firmware'i
[resmî Pico W sayfasından](https://micropython.org/download/RPI_PICO_W/) indirin;
UF2 ikilisi bu repoda dağıtılmaz.

`main.py` ve `pico_hoparlor.py` kartın köküne birlikte yüklenir.
Bilgisayardaki `bilgisayar` klasöründe, uygun COM portuyla:

```powershell
.\.venv\Scripts\mpremote.exe connect list
.\.venv\Scripts\mpremote.exe connect COM5 fs cp ..\raspberry\pico_hoparlor.py :/pico_hoparlor.py
.\.venv\Scripts\mpremote.exe connect COM5 fs cp ..\raspberry\main.py :/main.py
.\.venv\Scripts\mpremote.exe connect COM5 reset
```

## Kayıt ayarları

`main.py` Bluetooth bas-konuş programıdır. `MAX_SECONDS = 4` ile 128.000 baytlık
PCM tamponu ayırır. Tampon dolunca mevcut kayıt aktarılır; tekrar kayıt için
butonun bırakılıp yeniden basılması gerekir. Bilgisayar kodundaki süre ve
boyut denetimleri de aynı dört saniyeye göre ayarlıdır.

`CHANNEL_OFFSET = 0`, INMP441 L/R ucu GND içindir. L/R 3V3 ise `4` kullanın.
`MIC_SHIFT = 15` kazancı, `MIC_SETTLE_SAMPLES` ise yaklaşık 120 ms mikrofon
oturma verisinin atılmasını belirler.

## USB ile tek kayıt denemesi

`pico_kayit.py`, Bluetooth ana akışından ayrı bir denemedir. Varsayılan beş
saniyelik WAV'ı kartta `/kayit.wav` olarak oluşturur. Komutları bilgisayardaki
`bilgisayar` klasöründe çalıştırın:

```powershell
.\.venv\Scripts\mpremote.exe run ..\raspberry\pico_kayit.py
.\.venv\Scripts\mpremote.exe fs cp :/kayit.wav kayit.wav
.\.venv\Scripts\python.exe metne_cevir.py
```

Bu araç `KANAL = 0` ile sol kanalı seçer; mikrofon L/R 3V3 ise `KANAL = 1`
yapın. `mpremote run`, kartta saklı `main.py` dosyasını değiştirmez.
