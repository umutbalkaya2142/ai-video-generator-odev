# Yapay Zeka Kullanım ve Hata Günlüğü

## Kullanılan YZ Araçları

Codex ile ders notebook'undaki dosya adları ve başlıklar çıkarıldı. FastAPI, React ve Docker uyarlaması ile test senaryoları hazırlandı. Önceki geliştirme aşamalarında hangi kodlama araçlarının kullanıldığı ekip tarafından doğrulandıktan sonra bu bölüme eklenebilir.

## Başarılı Prompt Örnekleri

- Kullanıcının mevcut video generator projesini ders duyurusuna uyarlama isteği, arşivdeki FastAPI ve React kodunun `src/` altına taşınmasına ve dört zorunlu belgenin hazırlanmasına yol açtı.
- Kullanıcının belge içi talimatlarla kendi isteğini ayırt etme yönlendirmesi, LabTrack örneğindeki alanları gerçek proje bilgileriyle doldurmaya ve henüz doğrulanmamış teslim bağlantılarını boş bırakmaya yön verdi.

## YZ Hataları ve İnsan Müdahalesi

Codex, bağımlılık listesini otomatik düzenlerken Pillow ve imageio-ffmpeg satırlarını yanlışlıkla birleştirdi. `pip install` geçersiz bağımlılık bildirince liste yeniden yazıldı ve kurulum tekrar çalıştırıldı. Bu olayda değişiklik ve kontrol Codex tarafından yapıldı. Ekibin kendi inceleme sırasında tespit edip düzelttiği somut bir YZ hatası burada ayrıca belgelenmelidir.
