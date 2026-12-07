# Bütçe Takip Uygulaması
Flask + SQLite ile kullanıcı girişli gelir-gider takip uygulaması.

## Kurulum
    python -m venv venv
    venv\Scripts\activate        (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    copy .env.example .env       (Mac/Linux: cp .env.example .env)
    python database.py           # tabloları oluşturur
    python app.py                # http://127.0.0.1:5000

## Hafta 2: Hesap sistemi
- Kayıt, giriş, çıkış, profil (bilgi güncelle, şifre değiştir, hesabı sil)
- Şifreler `werkzeug` ile hash'lenir, oturum `session` ile tutulur
- CSRF koruması: `security.py` içinde, her POST formunda gizli token
- İlk kayıt olan kullanıcı `admin` olur; `/admin/kullanicilar` sayfasından kullanıcıları yönetir
- Yeni kullanıcıya varsayılan kategoriler eklenir

## Hafta 3: Gelir/gider ve bütçe
- İşlem ekle, düzenle, sil, aylık listele (`/islemler`)
- Kategoriler ve aylık limit: %80 sarı, %100 kırmızı uyarı (`/kategoriler`)
- Ana sayfada aylık özet, geçen ayla karşılaştırma, finansal sağlık skoru
- Tasarruf hedefleri ve ilerleme çubuğu (`/hedefler`)
- Hesaplamalar `services/hesaplar.py` içinde (Hafta 5'te agent bunları kullanacak)
