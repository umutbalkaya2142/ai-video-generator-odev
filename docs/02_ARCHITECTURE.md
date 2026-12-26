# Sistem Mimarisi ve Tasarım

## Sistem Mimarisi

```mermaid
flowchart LR
    Browser["React arayüzü"] --> API["FastAPI ve arka plan görevi"]
    API --> DB[("SQLite")]
    API --> Gemini["Gemini: senaryo"]
    API --> Pollinations["Pollinations: görseller"]
    API --> TTS["Edge TTS: ses ve altyazı"]
    API --> RSS["Google Trends ve Google News RSS"]
    API --> Renderer["MoviePy ve FFmpeg"]
    Renderer --> Media[("Medya dizini")]
    API --> Media
```

FastAPI Docker dağıtımında derlenmiş React arayüzünü ve `/media` dosyalarını aynı adresten sunar. Arayüz, üretim başladıktan sonra iş durumunu düzenli olarak sorgular.

## Veritabanı Şeması (ERD)

```mermaid
erDiagram
    STORIES {
        integer id PK
        string topic
        text story_text
        string video_path
        string status_message
        datetime created_at
    }
    GENERATION_ATTEMPTS {
        integer id PK
        datetime created_at
    }
```

`video_path` tamamlanmış MP4 dosyasının uygulama içi adresidir. Üretim sırasında boştur. Başarısız işler durum mesajından tanınır. `GENERATION_ATTEMPTS` kabul edilmiş üretimlerin zamanını saklar; hikaye silinse de bu kayıt kalır ve saatlik sınır silme yoluyla aşılamaz. İki tablo arasında silmeyle kaskadlanan ilişki yoktur.

## API Özeti

| Yöntem ve yol | İşlev |
| --- | --- |
| `GET /health` | Veritabanı bağlantısını kontrol eder ve uygulamanın durumunu döner. |
| `POST /api/generate` | Konu ve sahne sayısını doğrular, iş kimliği döner. Bearer demo kodu ister. Geçersiz girdi 422, eksik yapılandırma 503, yanlış/eksik kod 401, aktif iş veya saatlik sınır 429 döner. |
| `GET /api/status/{story_id}` | `processing`, `completed` veya `failed` durumunu döner. |
| `GET /api/stories` | Üretim geçmişini listeler. |
| `DELETE /api/stories/{story_id}` | Bearer demo kodu ister; kaydı ve medyasını siler. Devam eden işler için 409 döner. Kota kaydı silinmez. |
| `GET /api/trends` | Türe göre RSS tabanlı konu önerileri getirir. |
| `GET /api/balance` | Bearer demo koduyla Pollinations bakiyesini okur. |

## Mimari Kararlar (ADR)

### ADR-01 · Metadata için SQLite

Video işlerinin geçmişi tek uygulama sürecinde saklanır. SQLite, yerel geliştirmede ve tek konteynerli dağıtımda ek veritabanı hizmeti gerektirmez. Bulut ortamında kalıcılık için veritabanı ve medya diske bağlanır.

### ADR-02 · Mevcut arka plan işlerinin korunması

FastAPI arka plan görevi, tarayıcıya iş kimliğini video tamamlanmadan döner. Üretim adımlarının hataları veritabanına yazılır ve arayüz son durumu gösterir. Süreç yeniden başladığında yarım işler otomatik devam etmez; başlangıçta `failed` durumuna geçirilir. Aynı anda bir iş çalışır. Kabul kontrolü ve veritabanı kaydı aynı süreç kilidi altında yapılır; tek worker/tek konteyner şarttır. Altyazı gömme hatası işin başarısız olmasıyla sonuçlanır ve kısmi MP4 yayımlanmaz.

### ADR-03 · Aynı adresten frontend ve API

Vite derlemesi FastAPI tarafından sunulur. Tarayıcı `/api` ve `/media` için göreli adresler kullanır. Yerel Vite geliştirme sunucusu istekleri FastAPI'ye yönlendirir.


### ADR-04 · Ortak demo kodu ve üretim sınırı

Üretim maliyetli, silme ise kalıcı bir işlemdir. Bu iki işlem ve hesap bakiyesi FastAPI `HTTPBearer` ile sunucudaki `DEMO_ACCESS_TOKEN` değerine karşı doğrulanır; kod ayarlanmamışsa erişim kapalıdır. Tarayıcı kodu yalnızca bellekte tutar. Ana sayfa, geçmiş, durum bilgisi ve medya ortak ve herkese açıktır; bu model kişisel içerik için tasarlanmamıştır. Son 60 dakikadaki kabul edilmiş işler `MAX_JOBS_PER_HOUR` ile sınırlanır (varsayılan 5). Başarısız ve silinmiş işler de kotada sayılır. Çoklu worker/örnek için dağıtık kilit ve görev kuyruğu gerekir; bu sürüm tek worker kullanır.
