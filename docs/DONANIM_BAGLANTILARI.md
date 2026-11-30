# PicoTalk AI donanım bağlantıları

Bu tablo **Raspberry Pi Pico W / Pico WH (RP2040)** ve repodaki varsayılan
kod içindir. Raspberry Pi 4/5'in 40 pinli başlığı için kullanılmaz.
Kabloları takıp çıkarmadan önce USB dahil tüm beslemeyi kesin.

## Devre çizimi

![PicoTalk AI: Pico W, INMP441 mikrofon, buton, MAX98357A amfi ve hoparlör devre çizimi](assets/picotalk-ai-devre.png)

Çizim proje raporundan alınmıştır. Çizimde kullanılan araç ve bileşen görselleri:
[Cirkit Designer](https://www.cirkitdesigner.com/). Özgün araç işareti korunmuştur.
Tüm GND pinleri ortak topraktır. Çizimde mikrofonun GND/L/R hattı başka bir
GND pinine ulaşır; aşağıdaki tablonun GND bağlantılarıyla elektriksel olarak eşdeğerdir.

`GP10` gibi adlar GPIO etiketidir; `14` gibi fiziksel numaralar kartın pin
sırasıdır. USB konektörü üstte, bileşenlerin bulunduğu yüz size bakarken sol
üst pin 1'dir; sol sütun aşağı doğru 20'ye, sağ sütun alt uçtan yukarı 40'a
ilerler. Başlamadan önce [üreticinin pin şemasıyla](https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html#wireless-board-layout)
kart yönünü ve arka yüzündeki etiketleri karşılaştırın.

## INMP441 mikrofon

| INMP441 etiketi | Pico W hedefi | Fiziksel pin | Görevi |
| --- | --- | ---: | --- |
| SCK / BCLK | GP10 | 14 | I2S bit saat sinyali |
| WS / LRCL | GP11 | 15 | I2S kanal/örnek saat sinyali |
| SD / DOUT | GP12 | 16 | Mikrofondan Pico'ya dijital ses |
| VDD / VCC | 3V3(OUT) | 36 | 3,3 V mikrofon beslemesi |
| GND | GND | 13 | Ortak toprak |
| L/R | GND | 18 | Varsayılan sol kanal seçimi |

Mikrofonun beslemesini VBUS/5 V'a bağlamayın. `L/R` boşta bırakılmaz.
`L/R` 3V3'e bağlanırsa Bluetooth programında `raspberry/main.py` içindeki
`CHANNEL_OFFSET = 4`, USB deneme programında `pico_kayit.py` içindeki
`KANAL = 1` kullanılmalıdır. Varsayılan GND bağlantısında değerler sırasıyla
`0` ve `0` kalır.

## Bas-konuş butonu

| Buton kontağı | Pico W hedefi | Fiziksel pin | Görevi |
| --- | --- | ---: | --- |
| Bir kontak | GP14 | 19 | Buton girişi |
| Diğer kontak | GND | 18 | Basınca GP14'ü toprağa çeker |

Kod `Pin.PULL_UP` kullanır: bırakılmışken giriş yüksek, basılıyken düşüktür.
Butona 5 V bağlanmaz. Dört bacaklı butonlarda aynı kontak grubundaki iki
bacak zaten birbirine bağlı olabilir; basılınca birleşen **iki farklı kontak**
kullanılmalıdır. Emin değilseniz güç kapalıyken süreklilik ölçümüyle kontrol edin.

## MAX98357A I2S amfi

| MAX98357A etiketi | Pico W hedefi | Fiziksel pin | Görevi |
| --- | --- | ---: | --- |
| BCLK | GP16 | 21 | Hoparlör I2S bit saati |
| LRC / LRCLK / WS | GP17 | 22 | Hoparlör I2S kanal/örnek saati |
| DIN | GP18 | 24 | Pico'dan amfiye dijital ses |
| GND | GND | 23 | Ortak toprak |
| VIN | VBUS | 40 | Pico USB'den beslenirken yaklaşık 5 V |
| SD / SD_MODE (varsa) | Modülün kendi belgesine göre | — | Kapatma/kanal seçimi; varsayılan modüle bağlı |
| GAIN (varsa) | Modülün kendi belgesine göre | — | Donanımsal kazanç seçimi; varsayılan modüle bağlı |

Bu tablodaki VIN bağlantısı **Pico USB'den beslenirken** geçerlidir.
Adafruit tipi MAX98357A modülünde SD ve GAIN ilk denemede boş bırakılabilir;
başka üreticinin modülünde aynı varsayımı yapmayın. Modülün tam etiketini ve
üretici belgesini kontrol edin. [Amfi pin açıklamaları](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts).

## Hoparlör

| Hoparlör bağlantısı | Hedef | Pico fiziksel pin |
| --- | --- | --- |
| Bir uç | MAX98357A SPK+ / OUT+ | Yok |
| Diğer uç | MAX98357A SPK− / OUT− | Yok |

Hoparlör doğrudan Pico GPIO pinine bağlanmaz. Amfinin iki hoparlör çıkışından
hiçbiri GND'ye bağlanmaz; bunlar diferansiyel çıkıştır. Hoparlörün empedans ve
güç değerini kullandığınız amfi modülünün önerileriyle eşleştirin. İlk denemeyi
düşük sesle yapın.

## Besleme ve ilk kontrol

- Mikrofon, amfi ve Pico'nun GND hatları ortak olmalıdır. Tabloda belirtilen
  GND pinleri aynı toprak hattındadır; breadboard toprak rayı kullanılabilir.
- **Mikrofon VDD 3V3(OUT)'a; amfi VIN USB beslemesinde VBUS'a gider.**
  Bu iki beslemeyi birbirine karıştırmayın. GPIO pinlerine 5 V uygulamayın.
- Amfinin ve hoparlörün akımı güç kaynağından çekilir. Güç kaynağını toplam
  yüke uygun seçin; yüksek sesle oluşan besleme düşüşleri Pico'yu yeniden başlatabilir.
- Bu rehber yalnızca Pico'nun USB bağlantısından beslenmesini tarif eder.
  Aynı anda USB ve harici VBUS kaynağı bağlamayın; farklı besleme tasarımı için
  Pico'nun resmî güç devresi açıklamalarını izleyin.
- Enerji vermeden önce VBUS, 3V3 ve GND arasında istenmeyen kısa devre,
  kaymış breadboard satırı veya lehim köprüsü bulunmadığını kontrol edin.
- Bağımsız USB adaptörü Pico'ya güç sağlar; bilgisayarın görevini üstlenmez.
  Whisper, Qwen ve Windows seslendirme için bilgisayar açık kalmalıdır.

## Garanti ve sorumluluk

Bu bağlantılar eğitim amaçlı prototip örneğidir. Modüllerin üreticisi,
revizyonu veya pin dizilimi farklı olabilir. Bağlantıları kendi donanımınızın
belgeleriyle doğrulamak kullanıcıya aittir. Proje ve belgeler garanti olmadan
sunulur; uygulanabilir hukuk sınırları içinde geliştiriciler kullanım veya
yanlış bağlantı nedeniyle oluşan zararlardan sorumluluk kabul etmez.
[MIT lisansı](../LICENSE) ve [ana bildirimi](../README.md#garanti-ve-sorumluluk-bildirimi)
inceleyin. Sorumluluk bildirimi, elektriksel kontrollerin yerine geçmez.
