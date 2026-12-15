"""
Model eğitim betiği.

Adımlar:
 1. UCI Cleveland Heart Disease verisini oku, '?' değerlerini eksik veri olarak işaretle
 2. Hedefi ikili hale getir (0 = hastalık yok, 1-4 = hastalık var)
 3. Eğitim / test ayrımı (%80 / %20, tabakalı)
 4. Ön işleme + model tek bir scikit-learn Pipeline içinde (veri sızıntısı olmaz)
 5. 5 farklı algoritma, GridSearchCV + 5 katlı tabakalı çapraz doğrulama ile karşılaştırılır
 6. ROC-AUC'ye göre en iyi model seçilir, test setinde değerlendirilir
 7. Model (joblib), metrikler (json) ve grafikler (png) kaydedilir

Çalıştırma:  python train.py
"""
import json
import os
from datetime import datetime

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")  # joblib çekirdek uyarısını sustur

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn import __version__ as sklearn_version
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score,
    recall_score, roc_auc_score, roc_curve,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC

from features import (
    BINARY_FEATURES, CATEGORICAL_FEATURES, COLUMNS, FEATURE_SPECS, FEATURES,
    NUMERIC_FEATURES, TARGET,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "processed.cleveland.data")
MODEL_DIR = os.path.join(BASE_DIR, "model")
IMG_DIR = os.path.join(BASE_DIR, "static", "img")
RANDOM_STATE = 42

MODEL_NAMES_TR = {
    "logreg": "Lojistik Regresyon",
    "knn": "K-En Yakın Komşu",
    "svm": "Destek Vektör Makinesi",
    "rf": "Rastgele Orman",
    "gb": "Gradient Boosting",
}


def load_data():
    df = pd.read_csv(DATA_PATH, header=None, names=COLUMNS, na_values="?")
    df["target"] = (df[TARGET] > 0).astype(int)
    return df.drop(columns=[TARGET])


def build_preprocessor():
    numeric = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    binary = SimpleImputer(strategy="most_frequent")
    return ColumnTransformer([
        ("num", numeric, NUMERIC_FEATURES),
        ("cat", categorical, CATEGORICAL_FEATURES),
        ("bin", binary, BINARY_FEATURES),
    ])


def candidate_models():
    """Her model için (tahminci, hiperparametre ızgarası)."""
    return {
        "logreg": (LogisticRegression(max_iter=2000, random_state=RANDOM_STATE),
                   {"clf__C": [0.01, 0.1, 1, 10]}),
        "knn": (KNeighborsClassifier(),
                {"clf__n_neighbors": [5, 9, 15, 21], "clf__weights": ["uniform", "distance"]}),
        "svm": (SVC(probability=True, random_state=RANDOM_STATE),
                {"clf__C": [0.1, 1, 10], "clf__kernel": ["linear", "rbf"]}),
        "rf": (RandomForestClassifier(random_state=RANDOM_STATE),
               {"clf__n_estimators": [200, 400], "clf__max_depth": [None, 4, 8],
                "clf__min_samples_leaf": [1, 3]}),
        "gb": (GradientBoostingClassifier(random_state=RANDOM_STATE),
               {"clf__n_estimators": [100, 200], "clf__learning_rate": [0.05, 0.1],
                "clf__max_depth": [2, 3]}),
    }


def evaluate(model, X, y):
    proba = model.predict_proba(X)[:, 1]
    pred = (proba >= 0.5).astype(int)
    return {
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred),
        "recall": recall_score(y, pred),
        "f1": f1_score(y, pred),
        "roc_auc": roc_auc_score(y, proba),
    }, proba, pred


def main():
    os.makedirs(MODEL_DIR, exist_ok=True)
    os.makedirs(IMG_DIR, exist_ok=True)

    df = load_data()
    X, y = df[FEATURES], df["target"]
    print(f"Veri: {len(df)} satır, {X.shape[1]} özellik, "
          f"eksik değer: {int(X.isna().sum().sum())}, "
          f"sınıf dağılımı: {y.value_counts().to_dict()}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    results, fitted = {}, {}

    print("\nModel karşılaştırması (5 katlı CV, ROC-AUC):")
    for key, (estimator, grid) in candidate_models().items():
        pipe = Pipeline([("prep", build_preprocessor()), ("clf", estimator)])
        search = GridSearchCV(pipe, grid, cv=cv, scoring="roc_auc", n_jobs=1)
        search.fit(X_train, y_train)
        best_idx = search.best_index_
        test_metrics, proba, _ = evaluate(search.best_estimator_, X_test, y_test)
        results[key] = {
            "name": MODEL_NAMES_TR[key],
            "cv_auc_mean": float(search.cv_results_["mean_test_score"][best_idx]),
            "cv_auc_std": float(search.cv_results_["std_test_score"][best_idx]),
            "best_params": {k.replace("clf__", ""): v for k, v in search.best_params_.items()},
            "test": {k: float(v) for k, v in test_metrics.items()},
        }
        fitted[key] = (search.best_estimator_, proba)
        print(f"  {MODEL_NAMES_TR[key]:<25} CV AUC = {results[key]['cv_auc_mean']:.3f} "
              f"± {results[key]['cv_auc_std']:.3f} | Test AUC = {test_metrics['roc_auc']:.3f} "
              f"| Test Doğruluk = {test_metrics['accuracy']:.3f}")

    # Model seçimi test setine değil, çapraz doğrulama skoruna göre yapılır
    best_key = max(results, key=lambda k: results[k]["cv_auc_mean"])
    best_model, best_proba = fitted[best_key]
    print(f"\nSeçilen model: {MODEL_NAMES_TR[best_key]}")

    test_metrics, _, test_pred = evaluate(best_model, X_test, y_test)
    cm = confusion_matrix(y_test, test_pred)

    # Permütasyon önemi: orijinal 13 özellik düzeyinde, modelden bağımsız
    perm = permutation_importance(best_model, X_test, y_test, scoring="roc_auc",
                                  n_repeats=30, random_state=RANDOM_STATE)
    importance = sorted(
        [{"feature": f, "label": FEATURE_SPECS[f]["label"],
          "mean": float(m), "std": float(s)}
         for f, m, s in zip(FEATURES, perm.importances_mean, perm.importances_std)],
        key=lambda d: d["mean"], reverse=True)

    # Final model: seçilen hiperparametrelerle tüm veride yeniden eğitilir
    final_model = best_model.fit(X, y)
    joblib.dump(final_model, os.path.join(MODEL_DIR, "model.joblib"))

    # Arayüzde "neden bu tahmin?" açıklaması için referans (tipik) değerler
    reference = {}
    for f in FEATURES:
        if f in NUMERIC_FEATURES and FEATURE_SPECS[f]["type"] == "number":
            reference[f] = float(X[f].median())
        else:
            reference[f] = int(X[f].mode().iloc[0])

    meta = {
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "sklearn_version": sklearn_version,
        "dataset": {
            "name": "UCI Heart Disease (Cleveland)",
            "rows": int(len(df)), "features": len(FEATURES),
            "missing_values": int(X.isna().sum().sum()),
            "class_counts": {str(k): int(v) for k, v in y.value_counts().sort_index().items()},
            "train_size": int(len(X_train)), "test_size": int(len(X_test)),
        },
        "best_model": best_key,
        "best_model_name": MODEL_NAMES_TR[best_key],
        "test_metrics": {k: float(v) for k, v in test_metrics.items()},
        "confusion_matrix": cm.tolist(),
        "comparison": results,
        "feature_importance": importance,
        "reference_values": reference,
    }
    with open(os.path.join(MODEL_DIR, "model_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)

    make_plots(results, fitted, y_test, cm, importance)
    print("\nKaydedildi: model/model.joblib, model/model_meta.json, static/img/*.png")


def make_plots(results, fitted, y_test, cm, importance):
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Calibri", "Arial", "DejaVu Sans"],
        "font.size": 10,
        "axes.edgecolor": "#cbd5e1",
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": "#334155",
        "xtick.color": "#475569",
        "ytick.color": "#1e293b",
        "figure.facecolor": "#ffffff",
        "axes.facecolor": "#ffffff",
    })

    # 1) Model karşılaştırma
    keys = sorted(results, key=lambda k: results[k]["cv_auc_mean"])
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    means = [results[k]["cv_auc_mean"] for k in keys]
    stds = [results[k]["cv_auc_std"] for k in keys]
    colors = ["#e11d48" if k == keys[-1] else "#94a3b8" for k in keys]
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#cbd5e1", zorder=0)
    bars = ax.barh([results[k]["name"] for k in keys], means, height=0.58,
                   xerr=stds, color=colors, capsize=3, zorder=3,
                   error_kw={"ecolor": "#334155", "lw": 1.1})
    for bar, m, s in zip(bars, means, stds):
        ax.text(m + s + 0.008, bar.get_y() + bar.get_height() / 2,
                f"{m:.3f}", va="center", fontsize=9.5, fontweight="bold", color="#0f172a")
    ax.set_xlim(0.72, 1.01)
    ax.set_xlabel("ROC-AUC (5 Katlı Çapraz Doğrulama)")
    ax.set_title("Algoritma Performans Karşılaştırması", fontsize=11.5, fontweight="bold",
                 color="#0f172a", pad=12)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "model_comparison.png"), dpi=180)
    plt.close(fig)

    # 2) ROC eğrileri
    palette = {"logreg": "#e11d48", "rf": "#0d9488", "svm": "#2563eb",
               "knn": "#d97706", "gb": "#7c3aed"}
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    ax.grid(True, linestyle="--", alpha=0.4, color="#cbd5e1")
    for k in sorted(fitted, key=lambda x: results[x]["test"]["roc_auc"], reverse=True):
        _, proba = fitted[k]
        fpr, tpr, _ = roc_curve(y_test, proba)
        lw = 2.4 if k == "logreg" else 1.4
        alpha = 1.0 if k == "logreg" else 0.78
        ax.plot(fpr, tpr, lw=lw, alpha=alpha, color=palette.get(k, "#64748b"),
                label=f"{results[k]['name']} (AUC = {results[k]['test']['roc_auc']:.3f})")
    ax.plot([0, 1], [0, 1], "--", color="#94a3b8", lw=1.1, label="Rastgele Sınıflandırıcı (0.500)")
    ax.set_xlabel("Yanlış Pozitif Oranı (1 - Özgüllük)")
    ax.set_ylabel("Doğru Pozitif Oranı (Duyarlılık)")
    ax.set_title("Test Seti ROC Eğrileri", fontsize=11.5, fontweight="bold",
                 color="#0f172a", pad=12)
    ax.legend(fontsize=8.3, loc="lower right", frameon=True, facecolor="#f8fafc", edgecolor="#e2e8f0")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "roc_curves.png"), dpi=180)
    plt.close(fig)

    # 3) Karmaşıklık matrisi
    fig, ax = plt.subplots(figsize=(4.8, 4.2))
    ax.imshow(cm, cmap="Reds", vmin=0, vmax=max(cm.max(), 1) * 1.15)
    labels = ["Sağlıklı (0)", "Hasta (1)"]
    ax.set_xticks([0, 1], labels)
    ax.set_yticks([0, 1], labels)
    ax.set_xlabel("Model Tahmini", labelpad=8)
    ax.set_ylabel("Gerçek Klinik Durum", labelpad=8)
    cell_tags = [["Doğru Negatif", "Yanlış Pozitif"], ["Yanlış Negatif", "Doğru Pozitif"]]
    for i in range(2):
        for j in range(2):
            high = cm[i, j] > cm.max() / 2
            ax.text(j, i - 0.08, f"{cm[i, j]}", ha="center", va="center", fontsize=18,
                    fontweight="bold", color="white" if high else "#0f172a")
            ax.text(j, i + 0.22, cell_tags[i][j], ha="center", va="center", fontsize=8.5,
                    color="#ffe4e6" if high else "#64748b")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title("Karmaşıklık Matrisi (Test Seti, n=61)", fontsize=11.5, fontweight="bold",
                 color="#0f172a", pad=12)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "confusion_matrix.png"), dpi=180)
    plt.close(fig)

    # 4) Özellik önemi
    top = importance[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#cbd5e1", zorder=0)
    bar_colors = ["#0d9488" if d["mean"] > 0.01 else "#94a3b8" for d in top]
    ax.barh([d["label"] for d in top], [d["mean"] for d in top], height=0.62,
            xerr=[d["std"] for d in top], color=bar_colors, capsize=2.5, zorder=3,
            error_kw={"ecolor": "#334155", "lw": 1.0})
    ax.axvline(0, color="#0f172a", lw=0.9, zorder=4)
    ax.set_xlabel("ROC-AUC Skorundaki Ortalama Düşüş")
    ax.set_title("Permütasyon Özellik Önemi (Test Seti)", fontsize=11.5, fontweight="bold",
                 color="#0f172a", pad=12)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "feature_importance.png"), dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    np.random.seed(RANDOM_STATE)
    main()
