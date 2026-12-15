"""
Kalp Hastalığı Risk Tahmini - Flask web uygulaması.

Çalıştırma:
    python app.py           ->  http://127.0.0.1:5000
"""
import json
import os

import joblib
import pandas as pd
from flask import Flask, jsonify, render_template, request

from features import FEATURE_SPECS, FEATURES, GROUP_ORDER, validate_input

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model", "model.joblib")
META_PATH = os.path.join(BASE_DIR, "model", "model_meta.json")

app = Flask(__name__)

if not os.path.exists(MODEL_PATH):
    raise SystemExit("Model dosyası bulunamadı. Önce 'python train.py' komutunu çalıştırın.")

MODEL = joblib.load(MODEL_PATH)
with open(META_PATH, encoding="utf-8") as fh:
    META = json.load(fh)

# Demo için hazır örnek hastalar (veri setindeki gerçek kayıtlara dayanır)
EXAMPLES = {
    "dusuk": {"age": 41, "sex": 0, "cp": 2, "trestbps": 130, "chol": 204, "fbs": 0,
              "restecg": 2, "thalach": 172, "exang": 0, "oldpeak": 1.4, "slope": 1,
              "ca": 0, "thal": 3},
    "yuksek": {"age": 67, "sex": 1, "cp": 4, "trestbps": 160, "chol": 286, "fbs": 0,
               "restecg": 2, "thalach": 108, "exang": 1, "oldpeak": 1.5, "slope": 2,
               "ca": 3, "thal": 3},
}


@app.context_processor
def inject_meta():
    # Tüm şablonlarda (hata sayfaları dahil) model bilgisine erişim
    return {"meta": META}


def grouped_fields():
    groups = {g: [] for g in GROUP_ORDER}
    for name, spec in FEATURE_SPECS.items():
        groups[spec["group"]].append((name, spec))
    return groups


def risk_level(p):
    if p < 0.30:
        return {"key": "low", "text": "Düşük Risk",
                "advice": "Model, kalp hastalığı olasılığını düşük görmektedir. "
                          "Yine de düzenli kontroller ve sağlıklı yaşam önemlidir."}
    if p < 0.60:
        return {"key": "mid", "text": "Orta Risk",
                "advice": "Sonuç sınırda. Bir kardiyoloji uzmanına danışılması ve "
                          "ek tetkikler yapılması önerilir."}
    return {"key": "high", "text": "Yüksek Risk",
            "advice": "Model, kalp hastalığı olasılığını yüksek görmektedir. "
                      "En kısa sürede bir kardiyoloji uzmanına başvurulması önerilir."}


def explain(clean, top_n=6):
    """
    Modelden bağımsız basit açıklama: veri setindeki "tipik hasta"dan
    (sayısal özelliklerde medyan, kategoriklerde en sık değer) yola çıkıp
    yalnızca TEK bir özelliği kullanıcının değeriyle değiştiririz ve
    olasılığın ne kadar değiştiğine bakarız. Pozitif = riski artırıyor.
    (Tipik hasta orta risk bölgesinde olduğu için olasılık 0 veya 1'e
    yapışmaz ve etkiler daha net görünür.)
    """
    reference = META["reference_values"]
    rows = [dict(reference)]
    for f in FEATURES:
        modified = dict(reference)
        modified[f] = clean[f]
        rows.append(modified)
    probas = MODEL.predict_proba(pd.DataFrame(rows, columns=FEATURES))[:, 1]
    ref_proba, probas = probas[0], probas[1:]

    effects = []
    for f, p in zip(FEATURES, probas):
        delta = p - ref_proba
        if abs(delta) < 0.005:
            continue
        spec = FEATURE_SPECS[f]
        value = clean[f]
        shown = spec["choices"][value] if spec["type"] == "choice" else \
            f"{value} {spec.get('unit', '')}".strip()
        effects.append({"label": spec["label"], "value": shown, "delta": float(delta)})
    effects.sort(key=lambda e: abs(e["delta"]), reverse=True)
    return effects[:top_n]


def predict(clean):
    X = pd.DataFrame([clean], columns=FEATURES)
    proba = float(MODEL.predict_proba(X)[0, 1])
    return {
        "probability": proba,
        "percent": round(proba * 100, 1),
        "class_name": "Kalp hastalığı VAR" if proba >= 0.5 else "Kalp hastalığı YOK",
        "class_id": int(proba >= 0.5),
        "risk": risk_level(proba),
        "factors": explain(clean),
    }


@app.route("/", methods=["GET"])
def index():
    example = request.args.get("ornek")
    if example in EXAMPLES:
        values = dict(EXAMPLES[example])
    else:
        values = {k: request.args[k] for k in FEATURES if k in request.args}
    return render_template("index.html", groups=grouped_fields(), values=values,
                           errors={}, active_example=example, meta=META)


@app.route("/predict", methods=["POST"])
def predict_form():
    raw = request.form.to_dict()
    clean, errors, warnings = validate_input(raw)
    if errors:
        return render_template("index.html", groups=grouped_fields(), values=raw,
                               errors=errors, active_example=None, meta=META), 400
    result = predict(clean)
    summary = []
    for name, spec in FEATURE_SPECS.items():
        v = clean[name]
        shown = spec["choices"][v] if spec["type"] == "choice" else \
            f"{v} {spec.get('unit', '')}".strip()
        summary.append((spec["label"], shown))
    return render_template("result.html", result=result, warnings=warnings,
                           summary=summary, values=clean, meta=META)


@app.route("/model", methods=["GET"])
def model_info():
    return render_template("model.html", meta=META)


@app.route("/api/predict", methods=["POST"])
def api_predict():
    """JSON API:  POST {"age": 54, "sex": 1, ...}  ->  tahmin sonucu"""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False,
                        "error": "Geçerli bir JSON nesnesi gönderilmelidir."}), 400
    clean, errors, warnings = validate_input(data)
    if errors:
        return jsonify({"ok": False, "errors": errors}), 400
    result = predict(clean)
    return jsonify({"ok": True, "input": clean, "warnings": warnings, **result})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404,
                           message="Aradığınız sayfa bulunamadı."), 404


@app.errorhandler(405)
def method_not_allowed(_):
    return render_template("error.html", code=405,
                           message="Bu sayfaya bu yöntemle erişilemez. "
                                   "Lütfen formu kullanarak tahmin yapın."), 405


@app.errorhandler(500)
def server_error(_):
    return render_template("error.html", code=500,
                           message="Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin."), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "0.0.0.0")
    app.run(debug=False, host=host, port=port)
