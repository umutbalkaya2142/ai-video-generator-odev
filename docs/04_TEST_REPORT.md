# Test ve Kalite Güvencesi Raporu

## Test Stratejisi

Birim testleri konu metninin kırpıldığını ve sahne sayısının sınırlandığını kontrol eder. FastAPI entegrasyon testleri boş girdi, eksik sağlayıcı anahtarları, bilinmeyen hikaye, sürmekte olan işin silinmesi ve dış servis hatası durumlarında API yanıtlarını doğrular. Başarılı akışta dış servislerin yerine küçük test görselleri ve sessiz ses verisi konur. Gerçek MP4 derlenir, HTTP ile indirilir ve silme akışı doğrulanır.

## Çalıştırma Komutları

```bash
python -m pip install -r requirements-dev.txt
python -m ruff check src/backend tests
python -m pytest -q
npm --prefix src/frontend ci
npm --prefix src/frontend run lint
npm --prefix src/frontend run build
docker build -t ai-video-generator .
```

Altyazı işlemi için sistemde FFmpeg bulunmalıdır. CI ve Docker ortamları `IMAGEIO_FFMPEG_EXE` değişkenini sistem FFmpeg yoluna ayarlar.

## Test Sonuçları

- Yerelde 11 Python testi geçti. MP4 üretimi ve altyazı gömme adımı entegrasyon testinde doğrulandı.
- Ruff, ESLint ve Vite üretim derlemesi geçti.
- Docker imajı derlendi. Konteynerde ana sayfa, JavaScript paketi, `/api/stories` ve `/health` HTTP 200 döndü. Üretim isteği boş API anahtarlarıyla HTTP 503 döndü.
- GitHub Actions koşu adresi, değişiklikler GitHub’a gönderilip hat tamamlandığında `SUBMISSION.json` içine eklenecek.

## Bilinen Kısıtlar

Otomatik testler dış servisleri temsil eden test verileri kullanır. Gerçek Gemini, Pollinations ve Edge TTS isteğini içeren canlı senaryo, dağıtım tamamlandıktan sonra doğrulanmalıdır. Uygulama geçmişi tek örnekte ortaktır. Sunucu yeniden başladığında süreç içi işler kaldıkları yerden devam etmez.
