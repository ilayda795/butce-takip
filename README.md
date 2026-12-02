# Bütçe Takip Uygulaması
Flask + SQLite ile kullanıcı girişli gelir-gider takip uygulaması.

## Kurulum
    python -m venv venv
    venv\Scripts\activate        (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    copy .env.example .env       (Mac/Linux: cp .env.example .env)
    python database.py           # tabloları oluşturur
    python app.py                # http://127.0.0.1:5000
