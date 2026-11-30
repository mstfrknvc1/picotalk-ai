# Geliştirme süreci

Bu belge geliştiricinin aktardığı çalışma geçmişi ile paylaşım hazırlanırken
incelenen kaynak kodu ayırır. Tarihi belirsiz denemelere tarih veya sürüm
numarası atanmamıştır. Git geçmişi bu ilk kaynak paylaşımından başlar;
aşağıdaki aşamaların eski commit'lerle kaydedildiği iddia edilmez.

## 1. Mikrofon ve ilk WAV kaydı

INMP441, Pico'nun I2S pinlerine bağlandı. Ses önce RAM'de tutulup WAV dosyasına
yazıldı. USB üzerinden tek kayıt alma aracı geliştirildi. Bu araç güncel
kaynaklarda `raspberry/pico_kayit.py` olarak bulunur.

## 2. Pico W, Bluetooth ve bas-konuş

Bluetooth destekli MicroPython firmware'i kullanıldı; mikrofon kaydı Windows'a
Bluetooth LE ile gönderildi. GP14 butonu kayıt başlatma/bırakma akışına eklendi.
Dört saniyelik RAM tamponu dolduğunda buton bırakılmadan mevcut kaydın işlenmesi
sağlandı. Yeni kayıt için bırakıp tekrar basma davranışı eklendi.

## 3. Konuşma tanıma: Vosk'tan Whisper'a

Başlangıçta Vosk denendi. Sonrasında Whisper `small`, `faster-whisper`
üzerinden CPU'da `int8` hesaplamayla kullanılmaya başlandı. Güncel bağımlılık
listesi ve kaynak paylaşımı Vosk içermez.

## 4. Yanıt üretimi: bulut denemelerinden yerel Qwen'e

Gemini ve OpenAI seçenekleri denendi. Son akış, Ollama üzerinden yerel
`qwen2.5-coder:7b` modeline sabitlendi. Böylece ana asistan akışında API
anahtarı gereksinimi kaldırıldı. Eski Gemini yardımcı modülü bu repoya alınmadı.

## 5. Seslendirme ve Pico hoparlörü

Windows Türkçe metin okuma sesi kullanıldı; Tolga öncelikli seçildi.
Aktarılacak sesin boyutunu azaltmak için 8 kHz mono IMA ADPCM WAV üretildi.
MAX98357A ve hoparlör eklenerek bilgisayarda oluşturulan yanıtın Pico'da
çalınması sağlandı. Yanıt da aynı RAM tamponuna alındığından boyut sınırı korundu.

## 6. Ses kalitesini iyileştirme

Geliştiricinin aktardığı üç kayıt incelemesinde başlangıç kırpılması görüldü.
Bilgisayara başlangıç darbesi temizleme, düşük frekans uğultusu azaltma ve
seviye düzenleme eklendi. Pico tarafında başlangıçtaki 120 ms atıldı ve eski
bit kaydırmaya göre kazanç yaklaşık 6 dB azaltıldı. Bunlar kırpılmış konuşma
ayrıntılarını geri getiren bir yöntem olarak değerlendirilmedi.

## 7. Sade başlatma ve dosya düzeni

Motor, sağlayıcı ve çalışma modu seçen komut satırı parametreleri kaldırıldı.
Ana akış `bilgisayar/main.py` ile parametresiz çalışır hale geldi:
ses kaydı → ses iyileştirme → Whisper → yerel Qwen → seslendirme → Pico hoparlörü.
Bilgisayar ve Pico kaynakları ayrı klasörlerde toplandı. Kayıtlar `ham/`,
`islenmis/`, `yanit/` altında ayrıldı; yardımcı araçlar kayıtları otomatik seçer.
Geliştirici bu düzenlemeler öncesinde yerel yedek alındığını belirtti.

## 8. Kontroller, rapor ve devre belgeleri

Geliştirme sırasında Python sözdizimi kontrolleri yapıldığı ve mevcut bir ses
kaydının Whisper ile başarıyla çözümlendiği bildirildi. Devre şeması, isimler
ve güncel kod kutuları proje raporunda düzenlendi. Kişisel/akademik rapor ve
ham ses kayıtları bu kamuya açık kaynak paylaşımına dahil edilmedi.
Canlı Pico bağlantısı son model/akış düzenlemesinde yeniden test edilmedi.

## 9. Qwen3 değerlendirmesi ve Ollama bağlantı sorunu

Mevcut model adının `bilgisayar/yerel_yanit.py` içindeki `MODEL` sabitinde
bulunduğu belirlendi. `qwen3:8b` indirme ve bu sabiti değiştirme adımları
konuşuldu; sesli asistan için düşünme modunu kapatmak üzere `"think": false`
seçeneği değerlendirildi. İndirme sırasında `127.0.0.1:11434` bağlantı hatası
görüldü; önce `ollama serve`, sonra başka pencerede `ollama pull qwen3:8b`
çalıştırılması anlatıldı. **İncelenen güncel kod hâlâ Qwen2.5-Coder kullanır.**
Qwen3 indirmesinin veya geçişinin tamamlandığı doğrulanmamıştır.

## 10. GitHub için kaynak paylaşımı

Çalışan yerel klasörlerden ayrı bir paylaşım kopyası hazırlandı. Yalnızca ana
akışın kaynakları, bağımlılık listeleri ve yeniden yazılmış kurulum belgeleri
alındı. Dört saniye sınırı ve RAM hesabı, bilgisayarın açık kalma gereksinimi,
yanıt boyutu, doğrulama sınırları ve yerel kayıt davranışı açıklandı.
MIT lisansı, üçüncü taraf kaynak notları ve hassas/büyük dosyaları dışlayan
`.gitignore` eklendi. Bu hazırlık tek başına GitHub'a yayımlandığı anlamına gelmez.
