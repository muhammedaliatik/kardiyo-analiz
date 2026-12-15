"""
Uygulama testleri.   Çalıştırma:  python -m unittest -v
"""
import unittest

from app import EXAMPLES, app
from features import validate_input


class ValidationTests(unittest.TestCase):
    def test_valid_input(self):
        clean, errors, _ = validate_input({k: str(v) for k, v in EXAMPLES["yuksek"].items()})
        self.assertEqual(errors, {})
        self.assertEqual(clean["age"], 67)

    def test_missing_field(self):
        data = dict(EXAMPLES["dusuk"]); data.pop("chol")
        _, errors, _ = validate_input(data)
        self.assertIn("chol", errors)
        self.assertIn("boş bırakılamaz", errors["chol"])

    def test_non_numeric(self):
        data = dict(EXAMPLES["dusuk"], age="kırk")
        _, errors, _ = validate_input(data)
        self.assertIn("sayısal", errors["age"])

    def test_out_of_range(self):
        data = dict(EXAMPLES["dusuk"], trestbps=500)
        _, errors, _ = validate_input(data)
        self.assertIn("arasında olmalıdır", errors["trestbps"])

    def test_invalid_choice(self):
        data = dict(EXAMPLES["dusuk"], cp=9)
        _, errors, _ = validate_input(data)
        self.assertIn("geçersiz seçim", errors["cp"])

    def test_decimal_comma_accepted(self):
        data = dict(EXAMPLES["dusuk"], oldpeak="1,4")
        clean, errors, _ = validate_input(data)
        self.assertEqual(errors, {})
        self.assertEqual(clean["oldpeak"], 1.4)

    def test_integer_required(self):
        data = dict(EXAMPLES["dusuk"], age="45.5")
        _, errors, _ = validate_input(data)
        self.assertIn("tam sayı", errors["age"])

    def test_plausibility_warning(self):
        data = dict(EXAMPLES["yuksek"], thalach=210)  # 67 yaş için çok yüksek nabız
        _, errors, warnings = validate_input(data)
        self.assertEqual(errors, {})
        self.assertTrue(warnings)


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_pages_load(self):
        for url in ["/", "/model", "/?ornek=dusuk"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_form_prediction(self):
        r = self.client.post("/predict", data=EXAMPLES["yuksek"])
        self.assertEqual(r.status_code, 200)
        self.assertIn("Tahmin Sonucu", r.get_data(as_text=True))

    def test_form_errors_shown(self):
        r = self.client.post("/predict", data={"age": "abc"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("hata bulundu", r.get_data(as_text=True))

    def test_api_ok_and_risk_ordering(self):
        low = self.client.post("/api/predict", json=EXAMPLES["dusuk"]).get_json()
        high = self.client.post("/api/predict", json=EXAMPLES["yuksek"]).get_json()
        self.assertTrue(low["ok"] and high["ok"])
        self.assertLess(low["probability"], 0.3)
        self.assertGreater(high["probability"], 0.6)

    def test_api_bad_json(self):
        r = self.client.post("/api/predict", data="bozuk", content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_404(self):
        self.assertEqual(self.client.get("/yok").status_code, 404)

    def test_get_predict_405(self):
        self.assertEqual(self.client.get("/predict").status_code, 405)


if __name__ == "__main__":
    unittest.main()
