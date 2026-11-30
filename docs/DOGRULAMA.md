# Paylaşım doğrulaması

Bu not, kaynak paylaşımı hazırlanırken yapılan kontrolleri açıklar.

- Paylaşımda bulunan 10 Python dosyası AST ayrıştırmasıyla sözdizimi açısından kontrol edildi.
- Her Python dosyasının SHA-256 özeti yerel güncel kaynakla karşılaştırıldı; içerikler eşleşti.
- Pico ve bilgisayar ana programlarında `RATE = 16000` ve `MAX_SECONDS = 4`
  değerlerinin uyumlu olduğu kontrol edildi: PCM tamponu 128.000 bayt.
- Paylaşım kopyasına ses kayıtları, DPAPI anahtarları, UF2 ikilisi ve RAR
  arşivleri alınmadığı kontrol edildi. Modeller ve sanal ortam da dahil edilmedi.
- Belgelerdeki yerel Markdown bağlantıları ve `.gitignore` dışlama kuralları kontrol edildi.

Yeni bir sanal ortamda internetten paket kurulumu denendi; PyPI bağlantısı
DNS/ağ erişimi hatasıyla sonuçlandığından tamamlanamadı. Bu sonuç,
`requirements.txt` veya `requirements-lock.txt` için temiz kurulum başarısı
olarak değerlendirilmez. Kilit dosyası geliştirme ortamının sürüm kaydıdır.

Bu paylaşım sırasında mikrofon, BLE bağlantısı ve Pico hoparlörüyle uçtan uca
donanım denemesi tekrarlanmadı. Geliştirme geçmişindeki mevcut ses kaydıyla
Whisper çözümleme sonucu, burada tekrarlanmış yeni bir testten ayrı tutulur.
Gecikme, asgari sistem belleği veya farklı firmware sürümleri için ölçüm yapılmadı.
