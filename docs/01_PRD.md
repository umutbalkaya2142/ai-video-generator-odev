# Ürün Gereksinim Dokümanı (PRD)

## Problem

Kısa içerik üretiminde senaryo, sahne görselleri, seslendirme ve altyazı ayrı araçlarda hazırlanır. Kullanıcı bunları birleştirmek ve her çıktı için aynı işlemleri tekrarlamak zorunda kalır.

## Hedef Kitle

Türkçe kısa video hazırlayan içerik üreticileri, öğrenciler ve eğitimciler.

## Kullanıcı Hikayeleri

- Bir içerik üreticisi olarak konu, tür ve sahne sayısı seçerek tek işlemle dikey MP4 oluşturmak istiyorum.
- Bir eğitimci olarak altyazılı Türkçe videoyu önizlemek ve indirip derste kullanmak istiyorum.
- Bir kullanıcı olarak üretim aşamasını ve başarısız olan işin sonucunu görmek istiyorum.
- Bir kullanıcı olarak daha önce oluşturduğum videoları açmak ve tamamlanan veya başarısız bir kaydı silebilmek istiyorum.

## MVP Kapsamı

- Türkçe konu, tür ve 3–10 sahneyle üretim formu. API 1–10 sahneyi kabul eder.
- Gemini senaryosu, Pollinations sahne görselleri, Edge TTS seslendirmesi ve senkron altyazı.
- Video işleme durumu, MP4 önizleme ve indirme, SQLite tabanlı geçmiş.
- Dış servis veya altyazı hatalarında sonlanan iş durumu, hata ekranı, yeniden deneme formu, girdi doğrulaması ve `/health`.
- Demo koduyla üretim/silme erişimi, aynı anda tek iş ve saatlik kabul sınırı.
- Sunucu yeniden başlatıldığında yarım kalan işleri başarısız olarak sonlandırma.
- Trend konu önerileri ve yapılandırılabilen yerel fon müziği.

## Kapsam Dışı

Kullanıcı hesapları, kişiye özel kütüphane, sosyal medya otomatik yayını, video editörü ve dağıtık görev kuyruğu.
