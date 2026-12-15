# KardiyoAnaliz – Kalp Hastalığı Risk Tahmini Web Uygulaması

UCI Heart Disease (Cleveland) tablosal veri seti üzerinde eğitilmiş bir makine öğrenmesi modelinin **Flask** ile interaktif web uygulamasına dönüştürülmüş ve bulutta canlıya alınmış (deploy edilmiş) halidir.

- 🌐 **Canlı Demo:** [https://kardiyo-analiz.onrender.com](https://kardiyo-analiz.onrender.com)  
  *(Not: Ücretsiz Render.com sunucusu 15 dakika hareketsizlikten sonra uyku moduna geçer; ilk açılış ~30 saniye sürebilir.)*
- 💻 **GitHub Deposu:** [https://github.com/muhammedaliatik/kardiyo-analiz](https://github.com/muhammedaliatik/kardiyo-analiz)

## Proje İçeriği

- **`data/processed.cleveland.data`** – UCI Cleveland Kalp Hastalığı veri seti (303 kayıt, 13 klinik özellik)
- **`features.py`** – Ortak özellik tanımları ve girdi doğrulama kuralları
- **`train.py`** – Ön işleme + 5 algoritmanın `GridSearchCV` (5-katlı çapraz doğrulama) ile karşılaştırılması, en iyi modelin seçilmesi, metriklerin ve grafiklerin üretilmesi
- **`app.py`** – Flask web sunucusu (form tahmini, sonuç açıklama, model bilgi sayfası ve `/api/predict` JSON API)
- **`templates/` & `static/`** – Klinik karar destek arayüzü (HTML/CSS/JS) ve model performans grafikleri
- **`test_app.py`** – Girdi doğrulama, sayfa yükleme ve API uç noktaları için 15 birim testi
- **`Procfile` & `.python-version`** – Render.com / Gunicorn canlı sunucu yapılandırması

## Yerelde Kurulum ve Çalıştırma

1. Gerekli kütüphaneleri yükleyin:
   ```powershell
   pip install -r requirements.txt
   ```

2. (İsteğe bağlı) Modeli sıfırdan yeniden eğitmek için:
   ```powershell
   python train.py
   ```

3. Web uygulamasını başlatın:
   ```powershell
   python app.py
   ```
   Tarayıcınızdan **http://127.0.0.1:5000** adresine gidin.

4. Birim testlerini çalıştırmak için:
   ```powershell
   python -m unittest -v
   ```
