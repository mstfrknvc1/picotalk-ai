# PicoTalk AI

Raspberry Pi Pico W, INMP441 mikrofon ve MAX98357A hoparlör modülüyle çalışan,
bas-konuş özellikli Türkçe sesli asistan. Pico sesi Bluetooth LE üzerinden
Windows bilgisayara gönderir; bilgisayar konuşmayı çözümler, yerel yanıt üretir
ve sesli yanıtı Pico'ya geri yollar.

**Bu bir bilgisayar destekli prototiptir.** Pico bağımsız bir USB adaptöründen
beslenebilir; Whisper ve Qwen'i çalıştıran bilgisayarın açık, Bluetooth'un etkin,
Ollama'nın ve asistan programının çalışıyor olması gerekir. Modeller Pico'da çalışmaz.

## Çalışma akışı

INMP441 ile ses kaydı → Pico W RAM tamponu → Bluetooth LE ile bilgisayara aktarım
→ ses iyileştirme → Whisper small (CPU int8) → Ollama üzerinden yerel Qwen
→ Windows Türkçe sesi → 8 kHz mono IMA ADPCM WAV → Bluetooth LE ile Pico'ya aktarım
→ MAX98357A ve hoparlörden çalma.

Varsayılan model `qwen2.5-coder:7b`'dir. Ana program parametresiz çalışır:
`bilgisayar/main.py`. Vosk, Gemini ve OpenAI denemeleri geliştirme geçmişindedir;
bu kaynak sürümünün çalışma akışında kullanılmaz. API anahtarı gerekmez.

## Dört saniyelik kayıt sınırı

Butona basılı tutarak konuşun, bitince bırakın. Kayıt **en fazla dört saniyedir**.
Butonu daha erken bırakırsanız o ana kadar alınan ses aktarılır. Dört saniye
dolarsa tamponun dolduğu bildirilir ve butonun bırakılması beklenmeden mevcut
kayıt aktarılıp işlenir. Sonraki kayıt için butonu bırakıp yeniden basın;
asistanın tekrar hazır olmasını bekleyin. Uzun bir konuşma otomatik olarak
parçalara ayrılmaz, dört saniyeden sonraki bölüm o kayda eklenmez.

Bu sınır modelin sınırı değil, mevcut Pico RAM tamponunun tasarım tercihidir:

```text
16.000 örnek/s × 2 bayt/örnek × 1 kanal × 4 s = 128.000 bayt (125 KiB)
```

I2S mikrofon girişi 32 bit stereo okunur; seçilen kanal 16 bit mono PCM'ye
dönüştürülerek tamponda saklanır. Aynı tampon yanıt sesini almak için de kullanılır.
Bu nedenle yanıt WAV dosyası da başlığıyla birlikte en fazla 128.000 bayt olabilir.
Yanıt 8 kHz mono IMA ADPCM olduğundan dört saniyeden uzun olabilir; sınır bu
yönde süre yerine dosya boyutudur (yaklaşık 4 KB/s). Ayrıca bilgisayar kodunda
oynatma tamamlanması için 45 saniyelik bekleme sınırı vardır.

Kayıt sınırını değiştirmek için hem `raspberry/main.py` hem
`bilgisayar/main.py` içindeki `MAX_SECONDS` uyumlu olmalıdır. Yalnızca sayıyı
artırmak güvenilir bir çözüm değildir: Pico'nun kalan RAM'i, diğer tamponlar,
BLE paketleme ve aktarım süresi değerlendirilmelidir. Daha uzun kayıt için
akış veya parça tabanlı aktarım tasarımı tercih edilebilir.

Mikrofon açıldıktan sonraki yaklaşık 120 ms oturma verisi kayda alınmaz.
Bluetooth bas-konuş akışı dört saniyeyle sınırlıdır; ayrı `pico_kayit.py`
USB deneme aracı varsayılan olarak beş saniye kaydeder.

## Gerekenler

- Raspberry Pi **Pico W**, INMP441, MAX98357A, uygun hoparlör, buton ve bağlantı kabloları.
- Veri aktarabilen USB kablo; normal kullanımda Pico için uygun USB güç kaynağı.
- Windows 10/11 x64 bilgisayar, Bluetooth LE ve Python 3.11 x64.
- Ollama ve `qwen2.5-coder:7b` modeli.
- Windows Türkçe metin okuma sesi; kod Tolga varsa onu, yoksa kurulu başka bir `tr-TR` sesi seçer.
- Whisper small ve 7B Qwen için yeterli RAM ve disk alanı. İşleme süresi bilgisayara bağlıdır;
  bu sürüm için asgari RAM veya gecikme ölçümü yayımlanmamıştır.

Tam asistan akışı Windows ses API'sini kullanır. Raspberry Pi OS/Linux üzerinde
aynı şekilde çalıştığı iddia edilmez. Pico W, Raspberry Pi 4/5 bilgisayarından farklıdır.

## Bağlantılar

Güç kesikken bağlayın. GP numarası GPIO adıdır, fiziksel pin sırası değildir.
Pinlerin görevleri, buton uçları, hoparlör bağlantısı ve güç kontrolleri için
[ayrıntılı bağlantı tablosunu](docs/DONANIM_BAGLANTILARI.md) inceleyin.

![PicoTalk AI devre çizimi: Pico W, INMP441, bas-konuş butonu, MAX98357A ve hoparlör bağlantıları](docs/assets/picotalk-ai-devre.png)

*Proje raporundaki devre çizimi. GND pinleri ortak toprak hattını paylaşır;
çizimde ve tabloda farklı GND pinleri kullanılması aynı elektriksel bağlantıyı sağlar.*

Çizimdeki bileşen görselleri ve çizim aracı: [Cirkit Designer](https://www.cirkitdesigner.com/).
Görseldeki özgün araç işareti korunmuştur.

| Donanım ucu | Pico W | Fiziksel pin |
| --- | --- | ---: |
| INMP441 SCK / BCLK | GP10 | 14 |
| INMP441 WS / LRCL | GP11 | 15 |
| INMP441 SD / DOUT | GP12 | 16 |
| INMP441 VDD | 3V3(OUT) | 36 |
| INMP441 GND | GND | 13 |
| INMP441 L/R | GND (sol kanal) | 18 |
| Buton birinci kontak | GP14 | 19 |
| Buton ikinci kontak | GND | 18 |
| MAX98357A BCLK | GP16 | 21 |
| MAX98357A LRC | GP17 | 22 |
| MAX98357A DIN | GP18 | 24 |
| MAX98357A GND | GND | 23 |
| MAX98357A VIN | USB ile beslenirken VBUS (5 V) | 40 |
| Hoparlör bir ucu | MAX98357A SPK+ | Pico'ya bağlanmaz |
| Hoparlör diğer ucu | MAX98357A SPK− | Pico'ya/GND'ye bağlanmaz |

Hoparlörü MAX98357A'nın `SPK+` ve `SPK−` uçlarına bağlayın; `SPK−` GND'ye
bağlanmaz. Buton dahili pull-up kullanır. Mikrofon L/R ucu 3V3'e bağlıysa
`raspberry/main.py` içinde `CHANNEL_OFFSET = 4` seçin. Varsayılan GND'dir.

Referanslar: [Pico belgeleri](https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html),
[MAX98357A pinleri](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts).

## Kurulum

Bu repo yalnızca kaynak kodları ve belgeleri içerir. Python ortamı, model
ağırlıkları, firmware ikilisi, ses kayıtları ve eski dağıtım arşivleri dahil değildir.

### 1. Windows ortamı

Projeyi indirin/klonlayın. Proje ana klasöründe PowerShell açın:

```powershell
cd bilgisayar
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Windows dil/konuşma ayarlarından Türkçe metin okuma bileşenini yükleyin.
`requirements-lock.txt`, geliştirme bilgisayarındaki Windows/Python 3.11
ortamının sürüm kaydıdır. Temiz bilgisayarda internet üzerinden kurulumu bu
paylaşım hazırlanırken doğrulanamamıştır; paket erişim sorununda hata çıktısını
kontrol edin. Genel kurulum için doğrudan bağımlılık listesi `requirements.txt` kullanılır.

### 2. Ollama ve Qwen

[Ollama'yı](https://ollama.com/download/windows) kurup açın:

```powershell
ollama pull qwen2.5-coder:7b
ollama list
```

Ollama `http://127.0.0.1:11434` üzerinde erişilebilir olmalıdır. Servis açık
değilse ayrı bir PowerShell penceresinde `ollama serve` çalıştırın ve o pencereyi
açık bırakın. Zaten çalışıyorsa ikinci bir sunucu başlatmanız gerekmez.

### 3. Başlatma

Ollama ve Bluetooth açıkken, `bilgisayar` klasöründe:

```powershell
.\.venv\Scripts\python.exe main.py
```

Whisper small ilk çalıştırmada indirilir; daha sonra `.whisper-cache/hub`
altındaki yerel kopya kullanılır. Pico `Pico-Ses` adıyla aranır. Terminalde
hazır mesajını görünce butona basıp konuşun. `Ctrl+C` ile durdurun.

İlk paket/model indirmeleri için internet gerekir. Modeller yerelde hazırsa
normal çalışma akışı bulut API'sine ses veya metin göndermez; Qwen isteği
yerel Ollama adresine gider. Bilgisayarın çalışır durumda olması yine gerekir.

## Ses iyileştirme ve kayıtlar

Pico mikrofon başlangıcındaki 120 ms'yi atar; `MIC_SHIFT = 15` eski `14`
değerine göre yaklaşık 6 dB daha düşük dönüşüm kazancı sağlar. Bilgisayar uzun
başlangıç doygunluk darbesini tespit ederse kaldırır, 80 Hz altındaki uğultuyu
azaltır ve seviyeyi düzenler. Kırpılma nedeniyle kaybolmuş konuşma geri getirilemez.

| Yerel klasör | İçerik |
| --- | --- |
| `bilgisayar/kayitlar/ham/` | Tarih/saat içeren özgün mikrofon WAV'ları |
| `bilgisayar/kayitlar/islenmis/` | Sıralı işlenmiş WAV'lar |
| `bilgisayar/kayitlar/yanit/` | Sıralı asistan WAV'ları |

Klasörler gerektiğinde oluşturulur. Ses kayıtları otomatik silinmez ve disk
kullanımı büyür. Metinler terminale yazılır; bu klasörlere metin/JSON kaydı
yapılmaz. Qwen konuşma geçmişi süreç belleğinde sınırlı tutulur.
Kayıtlar kişisel veri içerebilir; `.gitignore` bunların Git'e eklenmesini engeller.

## Yardımcı araçlar

`bilgisayar` klasöründe aşağıdaki araçlar da parametresiz çalışır:

```powershell
.\.venv\Scripts\python.exe metne_cevir.py
.\.venv\Scripts\python.exe whisper_dene.py
```

İlki aynı klasördeki `kayit.wav` dosyasını, yoksa en yeni ham kaydı seçer.
İkincisi en yeni üç ham kaydı ses iyileştirmeden geçirip çözümler.
USB ile bağımsız kayıt denemesi için [Pico rehberine](raspberry/README.md) bakın.

## Bilinen sınırlamalar ve doğrulama

- Sürekli dinleme, uyandırma sözcüğü veya eşzamanlı konuşma/yanıt yoktur.
- Önce kayıt tamamlanır, ardından aktarım ve işleme yapılır. BLE ve CPU nedeniyle gecikme oluşur.
- Dört saniyelik tampon, yanıt WAV boyutu ve oynatma bekleme süresi sınırlıdır.
- BLE eşleştirme/şifreleme veya uygulama seviyesinde kimlik doğrulama kodda yapılandırılmamıştır.
  Bu prototip hassas görüşmeleri koruyan bir ürün olarak değerlendirilmemelidir.
- Geliştirme geçmişinde mevcut bir ses kaydı Whisper ile başarıyla çözümlendi.
  Bu paylaşım sırasında canlı Pico–mikrofon–hoparlör testi tekrarlanmadı.
- Paylaşım hazırlığının kontrolleri [doğrulama notunda](docs/DOGRULAMA.md) açıklanır.

Qwen3'e geçiş daha önce değerlendirildi; bu sürümde uygulanmış değildir.
`ollama pull qwen3:8b`, `bilgisayar/yerel_yanit.py` içindeki `MODEL` değerinin
değiştirilmesi ve desteklenen model/API için `"think": false` seçeneğinin
değerlendirilmesi ayrı bir geliştirme adımıdır. Qwen3 ile canlı test yapıldığı iddia edilmez.

## Geliştirme geçmişi ve lisans

Deneme aşamalarından bugünkü yapıya geçiş için
[Geliştirme süreci](docs/GELISTIRME_SURECI.md) belgesine bakın.

Bu repodaki proje kodları ve belgeleri [MIT lisansı](LICENSE) ile paylaşılır.
Bağımlılıkların, model ağırlıklarının, MicroPython firmware'inin ve Windows ses
bileşenlerinin kendi koşulları geçerlidir; proje lisansı bunları yeniden lisanslamaz.
Kaynaklar ve üçüncü taraf notları [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) içindedir.

## Garanti ve sorumluluk bildirimi

PicoTalk AI eğitim ve deney amaçlı bir prototiptir. Kod ve bağlantı rehberi
mevcut haliyle sunulur; belirli bir amaç için uygunluk, hatasız çalışma veya
donanım uyumluluğu garantisi verilmez. Kullanıcı kendi kartının, mikrofonunun,
amfisinin, hoparlörünün ve güç kaynağının özelliklerini kontrol etmekten ve
kurulumu doğru yapmaktan sorumludur.

Yürürlükteki hukukun izin verdiği ölçüde geliştiriciler, projenin kullanımı veya
yanlış bağlantı/besleme nedeniyle oluşabilecek donanım hasarı, veri kaybı ve
diğer zararlardan sorumluluk kabul etmez. Esas lisans metni [LICENSE](LICENSE)
dosyasıdır. Bu bildirim kanunen sınırlandırılamayan sorumlulukları ortadan
kaldırdığı şeklinde yorumlanmamalıdır.
