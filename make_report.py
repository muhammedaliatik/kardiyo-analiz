"""
Ödev raporunu (Rapor.docx) model_meta.json içindeki gerçek sonuçlardan üretir.
Çalıştırma:  python make_report.py
"""
import json
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "model", "model_meta.json"), encoding="utf-8") as fh:
    M = json.load(fh)

T = M["test_metrics"]
D = M["dataset"]
best = M["comparison"][M["best_model"]]

doc = Document()
for s in doc.sections:
    s.top_margin = s.bottom_margin = Cm(1.8)
    s.left_margin = s.right_margin = Cm(2.0)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.paragraph_format.space_after = Pt(4)


def heading(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(12)
    r.font.color.rgb = RGBColor(0xC6, 0x2F, 0x3B)


def para(text):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def bullet(bold, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(1)
    p.add_run(bold).bold = True
    p.add_run(text)


# Başlık
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Makine Öğrenmesi Modelinin Web Uygulaması Olarak Sunulması:\nKalp Hastalığı Risk Tahmini")
r.bold = True
r.font.size = Pt(15)
info = doc.add_paragraph()
info.alignment = WD_ALIGN_PARAGRAPH.CENTER
info.add_run("Ad Soyad: Muhammed Ali Atik   |   Öğrenci No: 23181616601   |   Ders: Yapay Zekâya Giriş").italic = True

links = doc.add_paragraph()
links.alignment = WD_ALIGN_PARAGRAPH.CENTER
links.paragraph_format.space_after = Pt(6)
r_demo_lbl = links.add_run("Canlı Demo: ")
r_demo_lbl.bold = True
r_demo = links.add_run("https://kardiyo-analiz.onrender.com")
r_demo.font.color.rgb = RGBColor(0x0D, 0x94, 0x88)
r_demo.bold = True
links.add_run("   |   ")
r_gh_lbl = links.add_run("GitHub: ")
r_gh_lbl.bold = True
r_gh = links.add_run("https://github.com/muhammedaliatik/kardiyo-analiz")
r_gh.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)

heading("1. Problem ve Amaç")
para("Kalp-damar hastalıkları dünyada önde gelen ölüm nedenlerindendir ve erken risk tespiti hayati "
     "önem taşır. Bu çalışmada, hastaya ait 13 klinik ölçümden kalp hastalığı olup olmadığını tahmin "
     "eden bir ikili sınıflandırma modeli eğitilmiş ve bu model, kullanıcıların tarayıcı üzerinden "
     "değer girip anında olasılık tahmini alabileceği bir Flask web uygulamasına dönüştürülmüştür (deployment).")

heading("2. Veri Seti")
para(f"UCI Machine Learning Repository'deki Heart Disease (Cleveland) veri seti kullanılmıştır. Veri setinde "
     f"{D['rows']} hasta ve {D['features']} özellik bulunur: yaş, cinsiyet, göğüs ağrısı tipi, istirahat kan "
     f"basıncı, kolesterol, açlık kan şekeri, istirahat EKG'si, maksimum nabız, egzersize bağlı angina, ST "
     f"depresyonu, ST eğimi, floroskopide görülen damar sayısı ve talyum testi sonucu. Orijinal hedef değişken "
     f"0-4 arası hastalık derecesidir; 0 \"sağlıklı\", 1-4 \"hasta\" olacak şekilde ikili hale getirilmiştir "
     f"(Sağlıklı: {D['class_counts']['0']}, Hasta: {D['class_counts']['1']} – dengeli bir dağılım). "
     f"Veride {D['missing_values']} eksik değer ('?') bulunmaktadır. Klinik açıdan anlamlı, tablosal, temiz "
     f"ve literatürde sıkça kullanılan bir veri seti olduğu için tercih edilmiştir.")

heading("3. Yöntem ve Model")
para(f"Veri, %80 eğitim ({D['train_size']}) ve %20 test ({D['test_size']}) olarak tabakalı biçimde ayrılmıştır. "
     "Ön işleme adımları (eksik değerler için medyan/en sık değer ataması, sayısal özelliklerde "
     "standartlaştırma, kategorik özelliklerde one-hot kodlama) model ile birlikte tek bir scikit-learn "
     "Pipeline'ı içinde tanımlanmıştır. Böylece çapraz doğrulamada veri sızıntısı önlenmiş ve web "
     "uygulamasında ham kullanıcı girdisi doğrudan modele verilebilmiştir. Beş farklı algoritma, "
     "GridSearchCV ile hiperparametre araması yapılarak 5 katlı tabakalı çapraz doğrulamada ROC-AUC "
     "metriğiyle karşılaştırılmıştır:")

rows = sorted(M["comparison"].items(), key=lambda kv: kv[1]["cv_auc_mean"], reverse=True)
table = doc.add_table(rows=1, cols=5)
table.style = "Light Grid Accent 2"
hdr = ["Model", "CV ROC-AUC", "Test ROC-AUC", "Test Doğruluk", "Test F1"]
for cell, text in zip(table.rows[0].cells, hdr):
    cell.text = text
for key, r_ in rows:
    cells = table.add_row().cells
    name = r_["name"] + (" (seçilen)" if key == M["best_model"] else "")
    vals = [name, f"{r_['cv_auc_mean']:.3f} ± {r_['cv_auc_std']:.3f}", f"{r_['test']['roc_auc']:.3f}",
            f"{r_['test']['accuracy']:.3f}", f"{r_['test']['f1']:.3f}"]
    for c, v in zip(cells, vals):
        c.text = v
for row in table.rows:
    for c in row.cells:
        for p in c.paragraphs:
            p.paragraph_format.space_after = Pt(0)
            for run in p.runs:
                run.font.size = Pt(9.5)

params = ", ".join(f"{k}={v}" for k, v in best["best_params"].items())
para("")
para(f"Model seçimi, test setine bakılarak değil çapraz doğrulama skoruna göre yapılmış ve en yüksek "
     f"ortalama ROC-AUC değerini veren {M['best_model_name']} ({params}) seçilmiştir. Modeller arasındaki "
     f"farkın küçük olması, basit ve yorumlanabilir bir modelin bu problem için yeterli olduğunu "
     f"göstermektedir; doğrusal model ayrıca tıbbi bir uygulamada açıklanabilirlik avantajı sağlar. "
     f"Seçilen model test setinde %{T['accuracy']*100:.1f} doğruluk, {T['roc_auc']:.3f} ROC-AUC, "
     f"%{T['recall']*100:.1f} duyarlılık (recall) ve %{T['precision']*100:.1f} kesinlik elde etmiştir. "
     f"Tıbbi taramada hasta bireyi kaçırmamak önemli olduğundan yüksek duyarlılık olumlu bir sonuçtur. "
     f"Permütasyon önemine göre en etkili özellikler: "
     + ", ".join(d["label"] for d in M["feature_importance"][:4]) + ". "
     "Son model, seçilen hiperparametrelerle tüm veri üzerinde yeniden eğitilip joblib ile kaydedilmiştir.")

doc.add_picture(os.path.join(BASE, "static", "img", "model_comparison.png"), width=Cm(11))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

heading("4. Teknoloji Seçimi ve Gerekçesi")
bullet("Python + scikit-learn: ", "Tablosal veride klasik ML algoritmaları, Pipeline, GridSearchCV ve "
       "değerlendirme metriklerini tek bir tutarlı API ile sunar; küçük veri setleri için derin öğrenmeye gerek yoktur.")
bullet("Flask: ", "Streamlit'e göre arayüz üzerinde tam kontrol sağlar (özel HTML/CSS tasarım, çok sayfalı yapı, "
       "form doğrulama, HTTP hata sayfaları). Ayrıca aynı model bir JSON REST API (/api/predict) olarak da "
       "sunulabilmiştir; bu sayede model başka uygulamalara da entegre edilebilir. Hafif ve öğrenmesi kolaydır.")
bullet("joblib: ", "Ön işleme + model Pipeline'ını tek dosyada saklayıp uygulama açılırken bir kez yüklemek için kullanılmıştır.")
bullet("Bulut Yayını (Render.com): ", "Uygulama gunicorn WSGI sunucusu ile https://kardiyo-analiz.onrender.com "
       "adresinde canlıya alınmıştır (ücretsiz bulut planında sunucu uyku modundaysa ilk açılış ~30 sn sürebilir).")

heading("5. Web Uygulamasının Özellikleri")
bullet("Girdi: ", "Modelin ihtiyaç duyduğu 13 özelliğin tamamı, gruplandırılmış bir formdan girilir; kategorik "
       "değerler kod yerine anlaşılır Türkçe seçeneklerle (ör. \"Tipik angina\") sunulur.")
bullet("Çıktı: ", "Hastalık olasılığı yüzde olarak dairesel gösterge ile, sınıf adı (\"Kalp hastalığı VAR/YOK\"), risk "
       "seviyesi (düşük/orta/yüksek) ve öneri metni ile gösterilir. Ayrıca sonucu en çok etkileyen faktörler "
       "riski artıran/azaltan olarak listelenir.")
bullet("Hata yönetimi: ", "Boş alan, sayısal olmayan değer, tam sayı olmayan değer, tıbbi olarak makul aralık dışındaki "
       "değer ve geçersiz seçim için alan bazında anlamlı Türkçe mesajlar gösterilir (ör. \"'İstirahat Kan Basıncı' "
       "80 ile 220 mmHg arasında olmalıdır (girdiğiniz: 500)\"). Doğrulama hem tarayıcıda (JavaScript) hem "
       "sunucuda yapılır; ondalık ayırıcı olarak virgül kabul edilir; yaşa göre olağandışı nabız gibi tutarsız "
       "değerlerde uyarı verilir. 404/405/500 durumları için özel hata sayfaları vardır.")
bullet("Model Hakkında sayfası: ", "Veri seti, yöntem, model karşılaştırma tablosu, ROC eğrileri, karmaşıklık matrisi ve "
       "özellik önemi grafikleri kullanıcıya şeffaf biçimde sunulur.")

heading("6. Sonuç ve Sınırlılıklar")
para("Çalışmada uçtan uca bir makine öğrenmesi süreci (veri hazırlama, model karşılaştırma, değerlendirme, kaydetme "
     "ve Render.com üzerinde canlı web uygulaması olarak yayınlama) gerçekleştirilmiştir. Veri setinin küçük (303 kayıt) "
     "ve tek merkezli olması modelin genellenebilirliğini sınırlar; uygulama yalnızca eğitim amaçlıdır ve tıbbi teşhis "
     "yerine geçmez. İleride daha büyük çok merkezli veri setleri ve olasılık kalibrasyonu eklenebilir.")

out = os.path.join(BASE, "Rapor.docx")
doc.save(out)
print("Oluşturuldu:", out)
