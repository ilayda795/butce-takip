# Bütçe Takip Uygulaması

Flask ve SQLite ile yazılmış, kullanıcı girişli bir bütçe takip uygulaması. Gelir ve giderleri takip eder, aylık ödemeleri hatırlatır, harcamaları analiz eder ve yapay zekâ ile konuşabilir.

## Özellikler
- **Hesap sistemi:** kayıt, giriş, profil, şifre değiştirme, hesap silme, admin paneli. Şifreler hash'lenir, formlar CSRF korumalıdır, her kullanıcı sadece kendi verisini görür.
- **Gelir/gider:** ekleme, düzenleme, silme, aylık liste, arama/filtreleme, CSV dışa aktarma.
- **Bütçe:** kategori limitleri (%80 sarı, %100 kırmızı uyarı), aylık özet, geçen ayla karşılaştırma, finansal sağlık skoru, tasarruf hedefleri.
- **Ödemeler:** aylık tekrarlayan ödemeler (tek tıkla gider işleme dahil), borç/taksit takibi (ödenen taksiti otomatik gider olarak kaydetme dahil), yaklaşan ödemeler listesi.
- **Analiz:** ay sonu tahmini, alışılmadık harcama tespiti (ortalama + 2 standart sapma), abonelik tespiti.
- **Grafikler:** kategori dağılımı ve son 6 ay gelir/gider (Chart.js).
- **Yapay zekâ:** cümleyle işlem ekleme (LLM), araç çağıran asistan (agent), aylık tavsiye, yüklenen PDF ekstreye soru sorma (RAG).

## Kurulum
    python -m venv venv
    venv\Scripts\activate            (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    copy .env.example .env           (Mac/Linux: cp .env.example .env)
    python demo_veri.py              # isteğe bağlı: demo / demo1234 kullanıcısı ve örnek veri
    python app.py                    # http://127.0.0.1:5000

Yapay zekâ özellikleri için `.env` dosyasına `GEMINI_API_KEY=...` satırı eklenir. Anahtar olmadan uygulamanın geri kalanı çalışır.

## Testler
    pytest

## Proje yapısı
- `database.py`: tablolar (8 tablo). Her tabloda `kullanici_id` vardır.
- `services/`: iş mantığı ve SQL. Route'lar sadece formu alır, servisi çağırır.
- `routes/`: sayfa adresleri (Flask Blueprint).
- `templates/`, `static/`: HTML ve CSS.
- `security.py`: CSRF, giriş ve admin kontrolü.
- `services/agent.py`: agent. Araçları sunucu çalıştırır, `kullanici_id`'yi sunucu sabitler.
- `services/belgeler.py`: RAG (parçalama + BM25 arama + yapay zekâ cevabı).

## Tasarım kararları
- **Sayıları kod hesaplar, yapay zekâ sadece yorumlar.** Tavsiye ve agent cevapları araç/sayı sonuçlarına dayanır.
- **RAG'da BM25:** gömme (embedding) ve vektör veritabanı yerine anahtar kelime tabanlı arama kullanıldı. Ek kurulum gerektirmez, Türkçe karakterlerde tutarlıdır.
- **Parametreli SQL:** tüm sorgular `?` ile yazıldığı için SQL injection mümkün değildir.
- **CSV injection önlemi:** `=`, `+`, `-`, `@` ile başlayan hücrelerin başına `'` konur.

## Gelecek çalışmalar
Bkz. `TODO.md`.
