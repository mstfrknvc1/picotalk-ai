# Kaynaklar ve üçüncü taraf bileşenler

Kök `LICENSE`, bu repodaki proje kodları ve belgelere uygulanır. Kurulumda
indirilen paketler, modeller, firmware ve işletim sistemi bileşenlerinin
lisanslarını değiştirmez. Bu repo bu bileşenlerin ikililerini veya model
ağırlıklarını içermez.

| Bileşen | Kullanım / kaynak |
| --- | --- |
| faster-whisper / CTranslate2 | Whisper çıkarımı: [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) |
| Whisper / small model | Konuşma tanıma: [OpenAI Whisper](https://github.com/openai/whisper), [dönüştürülmüş model](https://huggingface.co/Systran/faster-whisper-small) |
| Qwen2.5-Coder-7B-Instruct | Yerel yanıt modeli: [resmî model kartı ve Apache-2.0 bildirimi](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct) |
| Ollama | Yerel model servisi: [ollama/ollama](https://github.com/ollama/ollama) |
| Bleak | Bluetooth LE istemcisi: [hbldh/bleak](https://github.com/hbldh/bleak) |
| MicroPython / mpremote | Pico çalışma ortamı ve USB yükleme: [micropython/micropython](https://github.com/micropython/micropython) |
| NumPy / Python / PyWinRT | Sayısal işlemler, WAV dönüşümü ve Windows API erişimi; paketlerin kendi lisansları geçerlidir |
| Windows Türkçe ses bileşeni | Sisteme ayrıca kurulur; bu projeyle dağıtılmaz. Windows/Microsoft koşulları geçerlidir |

Python paketlerinin tam geliştirme ortamı sürüm kaydı
`bilgisayar/requirements-lock.txt` dosyasındadır. Paketleri yeniden dağıtırken
ilgili sürümlerin lisans ve bildirim dosyalarını ayrıca inceleyin.

## Devre çizimi ve görsel bileşenler

`docs/assets/picotalk-ai-devre.png`, proje raporundaki devre çizimidir.
Çizim aracı ve bileşen görselleri için kaynak:
[Cirkit Designer](https://www.cirkitdesigner.com/). Görseldeki araç işareti
korunmuştur. Üçüncü taraf bileşen görselleri ve araç markası üzerindeki haklar
ilgili sahiplerine aittir; projenin MIT lisansı bu hakları yeniden lisanslamaz.

## İlk incelenen örnek

Geliştirme başlangıcında INMP441–ESP32–Vosk örneği incelendi:
[Shivp1413/INMP441_Esp32_VOSK_STT](https://github.com/Shivp1413/INMP441_Esp32_VOSK_STT).
Bu referans, geliştirme geçmişini belirtmek içindir; Pico sürümünün yerine
geçmez. Örneğin kaynakları, firmware'i, ekran görüntüleri veya README'si
bu repoya kopyalanmamıştır. Yalnızca bu örneğe bağlantı verilmesi, örneğin
herhangi bir dosyasını proje lisansı altında yeniden lisanslamaz.
