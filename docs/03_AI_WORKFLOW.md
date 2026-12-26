# Yapay Zeka Kullanım ve Hata Günlüğü

## Kullanılan YZ Araçları

Aralık 2026 ders uyarlaması ve 26 Aralık 2026 teslim öncesi inceleme için Codex kullanıldı. Codex notebook'taki gereksinimleri çıkardı; FastAPI, React, Docker ve test düzenini inceledi; kullanıcının seçtiği düzeltmeleri uyguladı. Mayıs–Haziran geliştirme dönemine ilişkin doğrulanmış araç kaydı bu belgede bulunmuyor.

## Başarılı Prompt Örnekleri

- **“bu projeyi oluşturdu ai ama olurmu bi baksana sorun problem varmı”**: Kod, CI ve notebook karşılaştırıldı. Eksik teslim alanları, başarısız iş görünümü ve altyazısız çıktının başarılı sayılması tespit edildi.
- **“ama projeyi ai kontrol edicek lütfen dosyaları dikkatli oku”**: Kullanıcı, genel yorum yerine rubriğe dayalı inceleme istedi. Notebook tekrar okundu; Git sürecinin toplam notun %25'lik kod/Git kategorisinin bir parçası olduğu ve eski commit'ler için açık bir otomatik ret kuralı bulunmadığı netleştirildi.
- **“tamam o halde ilk 3 ünü yap canlıya alma işine bakacağım”**: Kullanıcı README açıklamasının netleştirilmesini, gerçek hata düzeltmelerinin test/commit/PR ile kaydedilmesini ve bu incelemenin günlüğe yazılmasını onayladı. Canlı dağıtım ve demo kullanıcıda bırakıldı.

## YZ Hataları ve İnsan Müdahalesi

### Vaka 1 · Otomatik değerlendirme hakkında kanıtsız yorum

Codex ilk yorumunda “hoca eski proje hakkında sorabilir” varsayımına ağırlık verdi. Kullanıcı, değerlendirmeyi YZ'nin yapacağını vurgulayıp dosyaların dikkatle yeniden okunmasını istedi. Bunun üzerine Codex yorumu notebook'un gerçek maddeleriyle sınırlandırdı: PR ve zamana yayılmış geçmiş bekleniyor; eski projenin yeniden kullanımı için açık bir ret kuralı verilmiyor; değerlendirme modelinin kodu/prompt'u bilinmiyor. Bu vakadaki insan müdahalesi, kullanıcının yorumun dayanağını sorgulayıp yeniden inceleme istemesidir.

### Vaka 2 · Başarısız işi hâlâ üretiliyor gösteren React görünümü

API `failed` döndürüp sorgulamayı durdurmasına rağmen önceki arayüz yalnızca `completed` ve diğer durumlar arasında ayrım yapıyordu. Sonuç, hata mesajının yanında dönen simge ve “Üretiliyor...” etiketiydi. Ayrı başarısız görünümü, genel hata alanı ve konuyu forma geri taşıyan yeniden deneme düğmesi eklendi. React bileşen testleri başarısız durumda spinner/video olmamasını ve yeniden deneme düğmesini doğrular.

### Vaka 3 · Altyazı hatasını başarıya dönüştürme

Önceki FFmpeg hata kolu, altyazısız geçici videoyu nihai MP4 olarak kaydediyordu. Böylece PRD'deki altyazı gereksinimi karşılanmadan iş `completed` olabiliyordu. Bu davranış kaldırıldı: eksik/boş altyazı reddedilir; FFmpeg altyazı hatasında iş `failed` olur ve kısmi MP4 temizlenir. Başarısız altyazı işlemi testte oluşturularak `video_url` değerinin boş ve MP4 çıktısının yok olduğu doğrulanır. Yerel sistem FFmpeg'inin altyazı filtresini içermemesi de bu kontrolün gerekliliğini gösterdi; başarılı entegrasyon testi libass destekli FFmpeg ile çalıştırıldı.

### Vaka 4 · İzin ve kota kontrolü eksikliği

Önceki API, sunucunun sağlayıcı anahtarlarıyla kimlik doğrulamadan üretim ve silmeye izin veriyordu. Kullanıcının düzeltme onayıyla Bearer demo kodu, aynı anda tek iş ve silmeden bağımsız saatlik kabul kaydı eklendi. Yanlış/eksik kod, boş yapılandırma, eşzamanlı istek ve silerek kota aşma senaryoları test edilir. Yeniden başlatmada yarım işler hata durumuna alınır.

Teknik kod teşhisleri, düzeltmeler ve komutla doğrulama Codex tarafından yapıldı. Kullanıcının doğrulanmış katkısı kapsamı belirlemek, otomatik değerlendirme yorumunu sorgulamak ve düzeltmelere karar vermektir; kullanıcının bu testleri bizzat çalıştırdığı veya henüz yapılmamış canlı doğrulamayı tamamladığı iddia edilmez.

### Önceki uyarlamadan kayıt

Önceki günlükte Codex'in Pillow ve imageio-ffmpeg bağımlılık satırlarını birleştirdiği, `pip install` hatası sonrasında listeyi düzeltip kurulumu tekrar çalıştırdığı kayıtlıdır. Bu da asistanın kendi kontrolüyle düzelttiği bir hatadır.
