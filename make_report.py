"""
Ödev raporunu (Rapor.docx) model_meta.json içindeki gerçek sonuçlardan üretir.
Kapak sayfası, Gazi Üniversitesi rapor şablonuna göre hazırlanır.

Çalıştırma:  python make_report.py
"""
import json
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "model", "model_meta.json"), encoding="utf-8") as fh:
    M = json.load(fh)

# ---- Rapor bilgileri ---------------------------------------------------------
STUDENT_NAME = "Muhammed Ali ATİK"
STUDENT_NO = "23181616601"
COURSE = "BMT 436 / YAPAY ZEKAYA GİRİŞ"
TERM = "2026-2027 GÜZ YARIYILI"
INSTRUCTOR = "Prof. Dr. Hüseyin POLAT"
TITLE = "Makine Öğrenmesi Modelinin Web Uygulaması Olarak Sunulması: Kalp Hastalığı Risk Tahmini"
CITY_DATE = "ANKARA – ARALIK 2026"
DEMO_URL = "https://kardiyo-analiz.onrender.com"
GITHUB_URL = "https://github.com/muhammedaliatik/kardiyo-analiz"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
BLUE = RGBColor(0x2F, 0x54, 0x96)
BLACK = RGBColor(0, 0, 0)
GREY = RGBColor(0x6B, 0x72, 0x80)
FONT = "Times New Roman"

T = M["test_metrics"]
D = M["dataset"]
best = M["comparison"][M["best_model"]]

doc = Document()

# ---- Genel stil ----------------------------------------------------------------
normal = doc.styles["Normal"]
normal.font.name = FONT
normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
normal.font.size = Pt(11)
normal.paragraph_format.space_after = Pt(4)
normal.paragraph_format.line_spacing = 1.08

sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.5)
sec.left_margin = sec.right_margin = Cm(2.5)
sec.header_distance = sec.footer_distance = Cm(1.25)
sec.different_first_page_header_footer = True  # kapakta üst/alt bilgi yok


# ---- Yardımcılar ---------------------------------------------------------------
def spacing(p, before=0, after=0, line=None):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if line:
        pf.line_spacing = line


def run(p, text, size=11, bold=False, italic=False, color=None):
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    r.font.size = Pt(size)
    r.font.name = FONT
    if color is not None:
        r.font.color.rgb = color
    return r


def centered(text, size, color=BLACK, before=0, after=2, bold=True, line=1.1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    spacing(p, before, after, line)
    run(p, text, size, bold=bold, color=color)
    return p


def hyperlink(p, url, text, size=11, color="0563C1", bold=False):
    """Paragrafa tıklanabilir köprü ekler."""
    r_id = p.part.relate_to(
        url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), r_id)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        fonts.set(qn(a), FONT)
    rpr.append(fonts)
    if bold:
        rpr.append(OxmlElement("w:b"))
    c = OxmlElement("w:color")
    c.set(qn("w:val"), color)
    rpr.append(c)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rpr.append(u)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size * 2)))
    rpr.append(sz)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    h.append(r)
    p._p.append(h)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_borders(cell, color="2F5496", size=8):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{edge}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), str(size))
        b.set(qn("w:color"), color)
        borders.append(b)
    tcPr.append(borders)


def bottom_border(p, color="2F5496", size=8):
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), str(size))
    b.set(qn("w:space"), "3")
    b.set(qn("w:color"), color)
    bdr.append(b)
    pPr.append(bdr)


def links_box(width_cm, title_size=10.5, link_size=11, note=True):
    """Canlı demo ve GitHub bağlantılarını içeren çerçeveli kutu."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(width_cm)
    shade_cell(cell, "EEF3FA")
    cell_borders(cell)

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    spacing(p, 4, 2)
    run(p, "UYGULAMAYA ERİŞİM", title_size, bold=True, color=BLUE)

    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    spacing(p, 2, 1)
    run(p, "Canlı Demo:  ", link_size, bold=True)
    hyperlink(p, DEMO_URL, DEMO_URL, link_size, bold=True)

    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    spacing(p, 1, 3 if note else 5)
    run(p, "GitHub Kaynak Kodu:  ", link_size, bold=True)
    hyperlink(p, GITHUB_URL, GITHUB_URL, link_size)

    if note:
        p = cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        spacing(p, 0, 4)
        run(p, "Ücretsiz bulut sunucusunda barındırıldığı için uyku modundaysa ilk açılış ~30 saniye sürebilir.",
            9, italic=True, color=GREY)
    return tbl


def heading(text):
    p = doc.add_paragraph()
    spacing(p, 9, 4, 1.1)
    p.paragraph_format.keep_with_next = True
    run(p, text, 13, bold=True, color=BLUE)
    bottom_border(p)
    return p


def para(text, after=4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    spacing(p, 0, after)
    run(p, text)
    return p


def bullet(bold_text, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    spacing(p, 0, 2)
    run(p, bold_text, bold=True)
    run(p, text)


# =================================================================================
# KAPAK SAYFASI
# =================================================================================
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
spacing(p, 24, 10)
p.add_run().add_picture(os.path.join(BASE, "assets", "gazi_logo.png"), width=Cm(4.6))

centered("T.C.", 13, NAVY)
centered("GAZİ ÜNİVERSİTESİ", 14, NAVY)
centered("TEKNOLOJİ FAKÜLTESİ", 13, NAVY)
centered("BİLGİSAYAR MÜHENDİSLİĞİ BÖLÜMÜ", 13, NAVY, after=30)

centered(COURSE, 15, before=6, after=4)
centered(f"DÖNEM ÖDEVİ RAPORU  •  {TERM}", 11.5, NAVY, after=20)

centered(TITLE, 16, before=4, after=24, line=1.2)

links_box(14.5, note=False)

centered(STUDENT_NAME, 14, before=30, after=4)
centered(STUDENT_NO, 14, after=26)

centered("Ders Sorumlusu", 11.5, GREY, bold=False, after=1)
centered(INSTRUCTOR, 13, after=30)

centered(CITY_DATE, 12, NAVY, after=0)

# Kapak sonrası yeni sayfa
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ---- Üst / alt bilgi (2. sayfadan itibaren) --------------------------------------
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
run(hp, "BMT 436 Yapay Zekâya Giriş — Kalp Hastalığı Risk Tahmini Web Uygulaması",
    9.5, italic=True, color=GREY)
bottom_border(hp, "D0D7E2", 4)

fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
for kind, text in (("begin", None), (None, " PAGE "), ("separate", None), (None, "1"), ("end", None)):
    r = fp.add_run()
    r.font.size = Pt(10)
    if kind:
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), kind)
        r._r.append(fc)
    elif text == " PAGE ":
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = text
        r._r.append(it)
    else:
        r.text = text

# =================================================================================
# RAPOR GÖVDESİ
# =================================================================================
links_box(16.0, title_size=10, link_size=10.5, note=True)

heading("1. Problem ve Amaç")
para("Kalp-damar hastalıkları dünyada önde gelen ölüm nedenlerindendir ve erken risk tespiti hayati önem "
     "taşır. Bu çalışmada, yapay zekânın bir alt dalı olan makine öğrenmesi kullanılarak hastaya ait 13 klinik "
     "ölçümden kalp hastalığı olup olmadığını tahmin eden bir ikili sınıflandırma modeli eğitilmiş ve bu model, "
     "kullanıcıların tarayıcı üzerinden değer girip anında olasılık tahmini alabileceği bir Flask web "
     "uygulamasına dönüştürülerek bulutta canlıya alınmıştır (deployment).")

heading("2. Veri Seti")
para(f"UCI Machine Learning Repository'deki Heart Disease (Cleveland) veri seti kullanılmıştır. Veri setinde "
     f"{D['rows']} gerçek hasta kaydı ve {D['features']} özellik bulunur: yaş, cinsiyet, göğüs ağrısı tipi, "
     f"istirahat kan basıncı, kolesterol, açlık kan şekeri, istirahat EKG'si, maksimum nabız, egzersize bağlı "
     f"angina, ST depresyonu, ST eğimi, floroskopide görülen damar sayısı ve talyum testi sonucu. 0-4 arasındaki "
     f"hedef değişken; 0 \"sağlıklı\", 1-4 \"hasta\" olacak şekilde ikili hale getirilmiştir (Sağlıklı: "
     f"{D['class_counts']['0']}, Hasta: {D['class_counts']['1']} – dengeli dağılım). Veride {D['missing_values']} "
     f"eksik değer bulunmaktadır. Klinik açıdan anlamlı, tablosal ve literatürde sıkça kullanılan bir veri seti "
     f"olduğu için tercih edilmiştir.")

heading("3. Yöntem ve Model")
para(f"Veri, %80 eğitim ({D['train_size']}) ve %20 test ({D['test_size']}) olarak tabakalı biçimde ayrılmıştır. "
     "Eksik değer ataması (medyan / en sık değer), sayısal özelliklerde standartlaştırma ve kategorik "
     "özelliklerde one-hot kodlama, model ile birlikte tek bir scikit-learn Pipeline'ı içinde tanımlanmıştır; "
     "böylece çapraz doğrulamada veri sızıntısı önlenmiş ve web uygulamasında ham kullanıcı girdisi doğrudan "
     "modele verilebilmiştir. Beş algoritma, GridSearchCV ile hiperparametre araması yapılarak 5 katlı tabakalı "
     "çapraz doğrulamada ROC-AUC metriğiyle karşılaştırılmıştır (Tablo 1).", after=3)

cap = doc.add_paragraph()
cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
spacing(cap, 2, 2)
cap.paragraph_format.keep_with_next = True
run(cap, "Tablo 1. ", 9.5, bold=True)
run(cap, "Algoritmaların çapraz doğrulama ve test seti performansları", 9.5, italic=True)

rows = sorted(M["comparison"].items(), key=lambda kv: kv[1]["cv_auc_mean"], reverse=True)
table = doc.add_table(rows=1, cols=5)
table.style = "Table Grid"
table.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr = ["Model", "CV ROC-AUC", "Test ROC-AUC", "Test Doğruluk", "Test F1"]
for cell, text in zip(table.rows[0].cells, hdr):
    shade_cell(cell, "2F5496")
    cp = cell.paragraphs[0]
    run(cp, text, 9.5, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
for key, r_ in rows:
    cells = table.add_row().cells
    winner = key == M["best_model"]
    vals = [r_["name"] + (" (seçilen)" if winner else ""),
            f"{r_['cv_auc_mean']:.3f} ± {r_['cv_auc_std']:.3f}", f"{r_['test']['roc_auc']:.3f}",
            f"{r_['test']['accuracy']:.3f}", f"{r_['test']['f1']:.3f}"]
    for c, v in zip(cells, vals):
        if winner:
            shade_cell(c, "E8EEF8")
        run(c.paragraphs[0], v, 9.5, bold=winner)
for row in table.rows:
    for i, c in enumerate(row.cells):
        c.width = Cm(5.0) if i == 0 else Cm(2.9)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
        spacing(c.paragraphs[0], 1, 1, 1.0)
table.autofit = False

params = ", ".join(f"{k}={v}" for k, v in best["best_params"].items())
p = para(f"Model seçimi test setine bakılarak değil, çapraz doğrulama skoruna göre yapılmış ve en yüksek ortalama "
     f"ROC-AUC değerini veren {M['best_model_name']} ({params}) seçilmiştir. Modeller arasındaki farkın küçük "
     f"olması, basit ve yorumlanabilir bir modelin bu problem için yeterli olduğunu göstermektedir; doğrusal model "
     f"ayrıca tıbbi bir uygulamada açıklanabilirlik avantajı sağlar. Seçilen model test setinde "
     f"%{T['accuracy']*100:.1f} doğruluk, {T['roc_auc']:.3f} ROC-AUC, %{T['recall']*100:.1f} duyarlılık ve "
     f"%{T['precision']*100:.1f} kesinlik elde etmiştir. Taramada hasta bireyi kaçırmamak önemli olduğundan yüksek "
     f"duyarlılık olumlu bir sonuçtur. Permütasyon önemine göre en etkili özellikler: "
     + ", ".join(d["label"] for d in M["feature_importance"][:4]) + ". "
     "Son model, seçilen hiperparametrelerle tüm veri üzerinde yeniden eğitilip joblib ile kaydedilmiştir.")
p.paragraph_format.space_before = Pt(6)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
spacing(p, 2, 0)
p.paragraph_format.keep_with_next = True
p.add_run().add_picture(os.path.join(BASE, "static", "img", "model_comparison.png"), width=Cm(9.0))
cap = doc.add_paragraph()
cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
spacing(cap, 0, 4)
run(cap, "Şekil 1. ", 9.5, bold=True)
run(cap, "Algoritmaların 5 katlı çapraz doğrulama ROC-AUC karşılaştırması", 9.5, italic=True)

heading("4. Teknoloji Seçimi ve Gerekçesi")
bullet("Python + scikit-learn: ", "Tablosal veride klasik makine öğrenmesi algoritmalarını, Pipeline, GridSearchCV "
       "ve değerlendirme metriklerini tek ve tutarlı bir API ile sunar; 303 kayıtlık veri için derin öğrenmeye "
       "gerek yoktur.")
bullet("Flask: ", "Streamlit'e göre arayüz üzerinde tam kontrol sağlar (özel HTML/CSS tasarım, çok sayfalı yapı, "
       "form doğrulama, HTTP hata sayfaları). Aynı model ayrıca bir JSON REST API (/api/predict) olarak da "
       "sunulmuş, böylece başka uygulamalara entegre edilebilir hale getirilmiştir.")
bullet("joblib: ", "Ön işleme + model Pipeline'ını tek dosyada saklamak için kullanılmıştır.")
bullet("Gunicorn + Render.com: ", "Uygulama, üretim ortamına uygun Gunicorn WSGI sunucusu ile Render.com bulut "
       "platformunda yayınlanmıştır; GitHub deposuna yapılan her güncelleme otomatik olarak canlı siteye aktarılır.")
bullet("unittest + Matplotlib: ", "Girdi doğrulama, sayfalar ve API için 15 otomatik test yazılmış; model "
       "performans grafikleri Matplotlib ile üretilmiştir.")

heading("5. Web Uygulamasının Özellikleri")
bullet("Girdi: ", "Modelin ihtiyaç duyduğu 13 özelliğin tamamı, beş başlık altında gruplandırılmış bir formdan "
       "girilir. Kategorik değerler anlaşılır Türkçe seçeneklerle sunulur; sayısal alanlarda birim ve kabul "
       "aralığı gösterilir. Hızlı deneme için veri setinden alınmış gerçek örnek vakalar bulunur.")
bullet("Çıktı: ", "Hastalık olasılığı yüzde olarak gösterge üzerinde, sınıf adı (\"Kalp hastalığı VAR/YOK\"), "
       "risk seviyesi (düşük/orta/yüksek) ve öneri metniyle sunulur. Sonucu en çok etkileyen faktörler riski "
       "artıran/azaltan olarak listelenir; sonuç yazdırılabilir veya PDF olarak kaydedilebilir.")
bullet("Hata yönetimi: ", "Boş alan, sayısal olmayan değer, tam sayı olmayan değer, makul aralık dışındaki değer "
       "ve geçersiz seçim için alan bazında anlamlı Türkçe mesajlar gösterilir (ör. \"'İstirahat Kan Basıncı' 80 "
       "ile 220 mmHg arasında olmalıdır (girdiğiniz: 500)\"). Doğrulama hem tarayıcıda hem sunucuda yapılır; "
       "tutarsız değerlerde (ör. yaşa göre olağandışı nabız) uyarı verilir; 404/405/500 için özel hata sayfaları "
       "vardır.")
bullet("Model Performansı sayfası: ", "Veri seti künyesi, Pipeline mimarisi, karşılaştırma tablosu, ROC eğrileri, "
       "karmaşıklık matrisi ve özellik önemi grafikleri kullanıcıya şeffaf biçimde sunulur.")

heading("6. Sonuç ve Sınırlılıklar")
para("Çalışmada uçtan uca bir yapay zekâ uygulaması geliştirilmiştir: veri hazırlama, model karşılaştırma, "
     "değerlendirme, modelin kaydedilmesi ve web uygulaması olarak bulutta canlıya alınması. Veri setinin küçük "
     "(303 kayıt) ve tek merkezli olması modelin genellenebilirliğini sınırlar; uygulama yalnızca eğitim "
     "amaçlıdır ve tıbbi teşhis yerine geçmez. İleride daha büyük ve çok merkezli veri setleri ile olasılık "
     "kalibrasyonu eklenebilir.")

import sys

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "Rapor.docx")
try:
    doc.save(out)
except PermissionError:
    raise SystemExit(f"'{out}' kaydedilemedi. Dosya Word'de açıksa kapatıp tekrar deneyin.")
print("Oluşturuldu:", out)
