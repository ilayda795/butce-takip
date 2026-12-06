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
