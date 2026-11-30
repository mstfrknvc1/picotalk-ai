# Bilgisayar tarafı

Kurulum, devre bağlantıları ve dört saniyelik sınır için [ana README](../README.md).
Komutlar bu klasörde çalıştırılır:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Önce Ollama'yı başlatın, `qwen2.5-coder:7b` modelini indirin ve Windows'a
Türkçe metin okuma sesini yükleyin. Whisper small ilk kullanımda indirilir.

| Dosya | Görev |
| --- | --- |
| `main.py` | BLE kayıt alımı, sabit asistan akışı ve yanıtın Pico'ya gönderilmesi |
| `metne_cevir.py` | Whisper small, CPU int8; tek WAV çözümleme aracı |
| `yerel_yanit.py` | Yerel Ollama/Qwen, Windows sesi, IMA ADPCM WAV üretimi |
| `ses_iyilestir.py` | Başlangıç darbesi, uğultu ve ses seviyesi düzenleme |
| `ses_deposu.py` | Kayıt klasörleri ve sıralı dosya oluşturma |
| `yanit_arsivi.py` | Yanıt WAV'larını saklama |
| `whisper_dene.py` | En yeni üç ham kaydı işleyerek çözümleme |

`asistan_yanit.py` adlı eski Gemini modülü ana akışta kullanılmadığından bu
kaynak paylaşımına dahil edilmedi. Anahtar, model, sanal ortam ve kişisel kayıtlar
da dahil değildir.
