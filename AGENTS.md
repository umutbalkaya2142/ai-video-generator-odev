# Yapay Zeka Kodlama Asistanı Kuralları

- Uygulama kodunu `src/`, otomatik testleri `tests/` altında tutun.
- FastAPI uç noktalarının sözleşmesini değiştirirken React istemcisini ve ilgili testleri güncelleyin.
- Yeni özelliklerde ilgili birim veya entegrasyon testini ekleyin. CI testlerinde dış servisleri yerel test verileriyle temsil edin.
- API anahtarlarını ortam değişkenlerinden okuyun ve örnek değişkenleri boş değerlerle `.env.example` içinde belgeleyin.
- Göndermeden önce `python -m ruff check src/backend tests`, `python -m pytest -q`, `npm --prefix src/frontend run lint` ve `npm --prefix src/frontend run build` çalıştırın.
- YZ katkılarını ve insan doğrulamasını `docs/03_AI_WORKFLOW.md` dosyasına gerçekleşen örnekler üzerinden kaydedin.
