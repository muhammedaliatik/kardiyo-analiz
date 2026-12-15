"""
Özellik (feature) tanımları ve girdi doğrulama.

Bu modül hem eğitim betiği (train.py) hem de web uygulaması (app.py)
tarafından ortak kullanılır. Böylece modelin beklediği özellikler ile
arayüzün topladığı özellikler her zaman birebir aynı kalır.
"""

# UCI Cleveland Heart Disease veri setindeki sütun sırası
COLUMNS = [
    "age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
    "thalach", "exang", "oldpeak", "slope", "ca", "thal", "num",
]
TARGET = "num"

NUMERIC_FEATURES = ["age", "trestbps", "chol", "thalach", "oldpeak", "ca"]
CATEGORICAL_FEATURES = ["cp", "restecg", "slope", "thal"]
BINARY_FEATURES = ["sex", "fbs", "exang"]
FEATURES = [c for c in COLUMNS if c != TARGET]

# Her özellik için arayüz ve doğrulama bilgisi.
#   type: "number" -> sayısal giriş, "choice" -> seçim kutusu
#   min/max: kabul edilen aralık (tıbbi olarak makul sınırlar)
#   choices: {kod: açıklama}
FEATURE_SPECS = {
    "age": {
        "label": "Yaş", "unit": "yıl", "type": "number", "step": 1,
        "min": 18, "max": 100, "integer": True, "group": "Genel Bilgiler",
        "help": "Hastanın yaşı.",
    },
    "sex": {
        "label": "Cinsiyet", "type": "choice", "group": "Genel Bilgiler",
        "choices": {1: "Erkek", 0: "Kadın"},
        "help": "Biyolojik cinsiyet.",
    },
    "cp": {
        "label": "Göğüs Ağrısı Tipi", "type": "choice", "group": "Belirtiler",
        "choices": {
            1: "Tipik angina",
            2: "Atipik angina",
            3: "Angina dışı ağrı",
            4: "Asemptomatik (ağrı yok)",
        },
        "help": "Hastanın şikâyet ettiği göğüs ağrısının türü.",
    },
    "exang": {
        "label": "Egzersize Bağlı Angina", "type": "choice", "group": "Belirtiler",
        "choices": {0: "Hayır", 1: "Evet"},
        "help": "Egzersiz sırasında göğüs ağrısı oluşuyor mu?",
    },
    "trestbps": {
        "label": "İstirahat Kan Basıncı", "unit": "mmHg", "type": "number", "step": 1,
        "min": 80, "max": 220, "integer": True, "group": "Ölçümler",
        "help": "Hastaneye girişte ölçülen büyük (sistolik) tansiyon.",
    },
    "chol": {
        "label": "Serum Kolesterol", "unit": "mg/dl", "type": "number", "step": 1,
        "min": 100, "max": 600, "integer": True, "group": "Ölçümler",
        "help": "Kandaki toplam kolesterol düzeyi.",
    },
    "fbs": {
        "label": "Açlık Kan Şekeri > 120 mg/dl", "type": "choice", "group": "Ölçümler",
        "choices": {0: "Hayır", 1: "Evet"},
        "help": "Açlık kan şekeri 120 mg/dl'nin üzerinde mi?",
    },
    "thalach": {
        "label": "Ulaşılan Maksimum Nabız", "unit": "atım/dk", "type": "number", "step": 1,
        "min": 60, "max": 220, "integer": True, "group": "Efor Testi",
        "help": "Efor (stres) testinde ulaşılan en yüksek kalp atım hızı.",
    },
    "oldpeak": {
        "label": "ST Depresyonu (oldpeak)", "unit": "mm", "type": "number", "step": 0.1,
        "min": 0.0, "max": 7.0, "integer": False, "group": "Efor Testi",
        "help": "Egzersizle oluşan, istirahate göre ST segment çökmesi.",
    },
    "slope": {
        "label": "ST Segment Eğimi", "type": "choice", "group": "Efor Testi",
        "choices": {1: "Yukarı eğimli", 2: "Düz", 3: "Aşağı eğimli"},
        "help": "Egzersizin zirvesindeki ST segmentinin eğimi.",
    },
    "restecg": {
        "label": "İstirahat EKG Sonucu", "type": "choice", "group": "Tetkik Sonuçları",
        "choices": {
            0: "Normal",
            1: "ST-T dalga anormalliği",
            2: "Sol ventrikül hipertrofisi",
        },
        "help": "Dinlenme halindeki elektrokardiyografi bulgusu.",
    },
    "ca": {
        "label": "Floroskopide Boyanan Ana Damar Sayısı", "type": "choice",
        "group": "Tetkik Sonuçları",
        "choices": {0: "0", 1: "1", 2: "2", 3: "3"},
        "help": "Floroskopi ile görüntülenen ana damar sayısı (0-3).",
    },
    "thal": {
        "label": "Talyum Stres Testi", "type": "choice", "group": "Tetkik Sonuçları",
        "choices": {3: "Normal", 6: "Sabit defekt", 7: "Geri dönüşümlü defekt"},
        "help": "Talyum sintigrafisi sonucu.",
    },
}

# Formun ekranda görüneceği grup sırası
GROUP_ORDER = ["Genel Bilgiler", "Belirtiler", "Ölçümler", "Efor Testi", "Tetkik Sonuçları"]


def _fmt(v):
    """Sayıyı gereksiz '.0' olmadan yazdırır."""
    return str(int(v)) if float(v).is_integer() else str(v)


def validate_input(raw):
    """
    Kullanıcıdan gelen ham veriyi (dict, değerler string olabilir) doğrular.

    Dönüş: (temiz_veri: dict, hatalar: dict[alan -> mesaj], uyarılar: list[str])
    Hata varsa temiz_veri eksik olabilir; çağıran taraf hataları göstermelidir.
    """
    clean, errors, warnings = {}, {}, []
    if raw is None:
        raw = {}

    for name in FEATURES:
        spec = FEATURE_SPECS[name]
        label = spec["label"]
        value = raw.get(name)
        text = "" if value is None else str(value).strip()

        if text == "":
            errors[name] = f"'{label}' alanı boş bırakılamaz."
            continue

        # Türkçe klavyede ondalık ayırıcı olarak virgül yazılabilir
        text = text.replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            errors[name] = f"'{label}' sayısal bir değer olmalıdır (girdiğiniz: '{value}')."
            continue

        if number != number or number in (float("inf"), float("-inf")):  # NaN / sonsuz
            errors[name] = f"'{label}' geçerli bir sayı olmalıdır."
            continue

        if spec["type"] == "choice":
            if number not in spec["choices"]:
                options = ", ".join(spec["choices"].values())
                errors[name] = f"'{label}' için geçersiz seçim. Seçenekler: {options}."
                continue
            clean[name] = int(number)
        else:
            if spec.get("integer") and not number.is_integer():
                errors[name] = f"'{label}' tam sayı olmalıdır (girdiğiniz: {value})."
                continue
            if not (spec["min"] <= number <= spec["max"]):
                unit = f" {spec['unit']}" if spec.get("unit") else ""
                errors[name] = (
                    f"'{label}' {_fmt(spec['min'])} ile {_fmt(spec['max'])}{unit} "
                    f"arasında olmalıdır (girdiğiniz: {_fmt(number)})."
                )
                continue
            clean[name] = int(number) if spec.get("integer") else round(number, 1)

    # Hata olmasa bile tıbbi olarak tutarsız görünen durumlar için uyarılar
    if not errors:
        predicted_max_hr = 220 - clean["age"]
        if clean["thalach"] > predicted_max_hr + 25:
            warnings.append(
                f"Girilen maksimum nabız ({clean['thalach']}), yaşa göre beklenen "
                f"üst sınırın (~{predicted_max_hr}) oldukça üzerinde. Lütfen değeri kontrol edin."
            )
        if clean["trestbps"] >= 180:
            warnings.append("İstirahat kan basıncı çok yüksek görünüyor (≥180 mmHg).")
        if clean["chol"] >= 400:
            warnings.append("Kolesterol değeri olağandışı derecede yüksek (≥400 mg/dl).")

    return clean, errors, warnings
