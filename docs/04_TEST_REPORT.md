# Test ve Kalite Güvencesi Raporu

## Test Stratejisi

Birim testleri konu metninin kırpıldığını ve sahne sayısının sınırlandığını kontrol eder. Demo kodu için eksik/yanlış erişim ve boş yapılandırma; kota için silmeden bağımsız sınır, eski kayıtların dışlanması ve eşzamanlı iki istek; yeniden başlatmada yarım işlerin sonlandırılması doğrulanır. FastAPI entegrasyon testleri boş girdi, eksik sağlayıcı anahtarları, bilinmeyen hikaye, sürmekte olan işin silinmesi ve dış servis hatası durumlarında API yanıtlarını doğrular. Başarılı akışta dış servislerin yerine küçük test görselleri ve sessiz ses verisi konur. Gerçek MP4 derlenir, HTTP ile indirilir ve silme akışı doğrulanır. Ayrıca FFmpeg altyazı hatası oluşturulur; işin başarısız olduğu ve kısmi MP4 dosyasının yayımlanmadığı doğrulanır. React bileşenleri sunucuda render edilerek başarısız işte hata/yeniden deneme görünümü, çalışan işte spinner ve biten işte video oynatıcı kontrol edilir.

## Çalıştırma Komutları

```bash
python -m pip install -r requirements-dev.txt
python -m ruff check src/backend tests
python -m pytest -q
npm --prefix src/frontend ci
npm --prefix src/frontend run lint
npm --prefix src/frontend test
npm --prefix src/frontend run build
docker build -t ai-video-generator .
```

Altyazı işlemi için libass ve `subtitles` filtresi içeren FFmpeg bulunmalıdır. `ffmpeg -filters` çıktısında `subtitles` satırını kontrol edin. Yerel testte imageio-ffmpeg paketinin libass destekli binary dosyası kullanıldı; bu bilgisayardaki Homebrew FFmpeg altyazı filtresini içermiyor. Gerekiyorsa `IMAGEIO_FFMPEG_EXE` değerini libass destekli binary yoluna ayarlayın. CI ve Docker ortamları `IMAGEIO_FFMPEG_EXE` değişkenini sistem FFmpeg yoluna ayarlar.

## Test Sonuçları

- 26 Aralık 2026 incelemesinde yerelde **21 Python testi geçti**. MP4 üretimi, altyazı gömme, hata durumları, erişim, kota, eşzamanlılık ve yeniden başlatma doğrulandı. MoviePy/ImageIO ve Starlette/httpx kullanımına ilişkin 4 deprecation uyarısı var; test hatası yok.
- Ruff, ESLint, **2 React bileşen testi** ve Vite üretim derlemesi geçti. Güncellenen kilit dosyasından temiz `npm ci` kurulumu **0 güvenlik açığı** bildirdi.
- Önceki main sürümünün GitHub Actions backend, frontend ve Docker kontrolleri başarılıydı. Bu inceleme makinesinde Docker çalıştırılamadığı için yeni imaj doğrulaması PR üzerindeki `container` CI işine bırakıldı; bu dal için yerelde Docker derlendiği iddia edilmez.
- GitHub Actions koşu adresi, değişiklikler GitHub’a gönderilip hat tamamlandığında `SUBMISSION.json` içine eklenecek.

## Bilinen Kısıtlar

Otomatik testler dış servisleri temsil eden test verileri kullanır. Gerçek Gemini, Pollinations ve Edge TTS isteğini içeren canlı senaryo, dağıtım tamamlandıktan sonra doğrulanmalıdır. Uygulama geçmişi tek örnekte ortaktır. Sunucu yeniden başladığında süreç içi işler kaldıkları yerden devam etmez; başlangıçta başarısız olarak işaretlenir. Demo kodu ortak erişim sağlar; kullanıcı hesabı ve kişisel sahiplik yoktur. Geçmiş ve medya herkese açıktır. Eşzamanlılık koruması tek worker/tek konteyner içindir. Üretim denemeleri kalıcı kota tablosunda tutulur.
