# AI Video Generator

## Proje Özeti

Kullanıcı Türkçe bir konu ve video türü seçer. Uygulama bir senaryo yazar, sahne görsellerini oluşturur, Türkçe seslendirme ile altyazıyı birleştirir ve indirilebilir bir MP4 üretir. İşin durumu ve üretilen videolar arayüzden izlenebilir.

## Canlı Erişim

- [Canlı uygulama](https://xxmustafacoo.tr/tasbaris/)
- [Uygulama durumu](https://xxmustafacoo.tr/tasbaris/health)

## Kurulum ve Çalıştırma

1. `.env.example` dosyasını kökte `.env` adıyla kopyalayın. PowerShell komutu `Copy-Item .env.example .env`.
2. `.env` içindeki `GEMINI_API_KEY` ve `POLLINATIONS_API_KEY` alanlarını doldurun. `DEMO_ACCESS_TOKEN` için uzun, rastgele bir erişim kodu belirleyin; bu değeri repoya eklemeyin.
3. `docker compose up --build` komutunu çalıştırın.
4. Uygulamayı [localhost:8000](http://localhost:8000), durum kontrolünü [localhost:8000/health](http://localhost:8000/health) adresinde açın. Üretim, silme ve bakiye sorgulama için yan menüye demo erişim kodunu girin.

SQLite ve medya, Compose tarafından oluşturulan `video-data` biriminde saklanır. Fon müziği için kullanma iznine sahip olduğunuz bir ses dosyasını sunucuya bağlayın ve konteyner içindeki yolunu `BACKGROUND_MUSIC_FILE` ile tanımlayın. Üretim formunda müziği açabilirsiniz.

### Yerel geliştirme

Kökteki `.env` dosyasını hazırladıktan sonra Python 3.12, Node.js 24 ve FFmpeg kurulu bir makinede Windows için `setup.bat` ile kurulumu yapıp `start.bat` ile başlatın. Linux ve macOS için `bash setup.sh` ve `bash start.sh` kullanın. Vite arayüzü [localhost:5173](http://localhost:5173) adresinde çalışır.

Test ve lint komutları [test raporunda](docs/04_TEST_REPORT.md) yer alır.

### Demo erişimi ve üretim sınırı

Ana sayfa, geçmiş, durum bilgisi ve medya herkese açıktır; hassas veya kişisel içerik yüklemeyin. Üretim, silme ve bakiye sorgulama uçları `Authorization: Bearer <DEMO_ACCESS_TOKEN>` ister. Kod arayüzde yalnızca bellekte tutulur; sayfa yenilenince tekrar girilir. Bu ortak demo kodu kullanıcı hesabı veya kişiye özel sahiplik sağlamaz. İnternette HTTPS kullanın ve kodu yalnızca demo katılımcılarıyla paylaşın.

Aynı anda bir üretim kabul edilir. `MAX_JOBS_PER_HOUR` (varsayılan 5) son 60 dakikadaki kabul edilmiş işleri sınırlar; başarısız işler de sayılır ve video silmek kotayı geri getirmez. Uygulamayı **tek konteyner ve tek Uvicorn worker** ile çalıştırın. Sunucu yeniden başlayınca yarım kalan işler hata durumuna geçer; yeniden deneme yeni bir iştir.

### Canlı dağıtım ve teslim

Dockerfile ile dağıtın ve sağlayıcı ayarlarında iki API anahtarını ve `DEMO_ACCESS_TOKEN` değerini tanımlayın. Uygulama sağlayıcının `PORT` değişkenini kullanır. Üretim geçmişini kalıcı tutmak için yazılabilir bir disk bağlayın ve `DATABASE_FILE` ile `MEDIA_DIR` yollarını bu diske yönlendirin. Canlı ortamda yeni bir MP4 üretin, çıktıyı oynatın ve `/health` adresini kontrol edin.

Liste dışı 3–5 dakikalık demo kaydının ilk 20 saniyesinde canlı adresi gösterin. Ardından canlı `/docs` ekranında **Authorize** düğmesinden demo kodunu girerek boş konuya verilen 422 yanıtını ve geçerli bir konunun MP4 üretimine kadar olan akışını gösterin. Son bölümde başarılı GitHub Actions koşusunu, proje dizinini ve kullanılan YZ aracını gösterin. Videodaki gerçek başlangıç zamanlarını ve ekip bilgilerini `SUBMISSION.json` dosyasına ekleyin.

Son depo sürümünden `npx repomix --output repo_bundle.txt` ile kaynak özetini, `git log --pretty=format:"%h | %ad | %an | %s" --date=short --stat > git_history.txt` ile geçmişi alın. İki metin dosyasını ve doldurulmuş `SUBMISSION.json` dosyasını `EkipAdi_Teslim.zip` içinde paketleyin.

## Geliştirme Süreci

AI Video Generator'ın senaryo, görsel, seslendirme ve video birleştirme özellikleri Mayıs–Haziran 2026 tarihli geliştirme geçmişinde yer alır. Aralık 2026 çalışmasında uygulama `src/` düzenine taşınmış; otomatik testler, Docker, GitHub Actions ve ders dokümantasyonu eklenmiştir. Teslim öncesi incelemede hata ekranı, altyazı doğrulaması, demo erişimi, üretim sınırı ve kesintiye uğrayan işler üzerinde ayrıca çalışılmıştır.

İlk geliştirme kaynağı [tasbaris/ai-video-generator](https://github.com/tasbaris/ai-video-generator) deposudur. Bu depodaki commit yazarları ve tarihler korunur; ders kapsamındaki değişiklikler ilgili commit ve PR'larda izlenebilir.
