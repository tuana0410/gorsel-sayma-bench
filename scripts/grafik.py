"""İki grafik üretir (sonuclar/ altına):
  1) model × kategori ısı haritası
  2) doğruluk vs. doğru cevap başına maliyet (Task 4 · 04)

Önce puanla.py çalıştır. Kullanım:  python scripts/grafik.py
"""
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ortak import CIKTI, MODELLER, SONUCLAR, SORULAR, oku, tekrarsiz

sorular = {s["id"]: s for s in oku(SORULAR)}
satirlar = tekrarsiz(oku(SONUCLAR))
tablo = [r for r in oku(CIKTI / "skor_tablosu.csv") if int(r["madde"]) >= 50]  # çok az soru cevaplayan model grafiğe girmez
kat = ["sayma", "renk_konum", "turkce_yazi"]
etiket = ["Sayma", "Renk / konum", "Türkçe yazı"]

# 1) Isı haritası
modeller = [r["model"] for r in tablo]
veri = [[float(r[k]) if r[k] else float("nan") for k in kat] for r in tablo]
fig, ax = plt.subplots(figsize=(7, 0.5 * len(modeller) + 1.5))
im = ax.imshow(veri, cmap="viridis", vmin=0, vmax=100, aspect="auto")
ax.set_xticks(range(3), etiket); ax.set_yticks(range(len(modeller)), modeller)
for i, satir in enumerate(veri):
    for j, v in enumerate(satir):
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", color="white" if v < 60 else "black", fontsize=10)
ax.set_title("Görsel anlama: sayma ve sahne sadakati — doğruluk (%)")
fig.colorbar(im, ax=ax, fraction=0.04)
fig.tight_layout(); fig.savefig(CIKTI / "isi_haritasi.png", dpi=160)

# 2) Doğruluk vs maliyet (Task 4 · 04) — ücretsizse soru başına süre
def sayi(x):
    try: return float((x or "0").replace(",", "."))
    except ValueError: return 0.0
maliyet = defaultdict(float); sure = defaultdict(list); dogru_adet = defaultdict(float)
for r in satirlar:
    maliyet[r["model"]] += sayi(r.get("tahmini_maliyet"))
    sure[r["model"]].append(sayi(r.get("sure_sn")))
    dogru_adet[r["model"]] += float(r["dogru_mu"])

fig, ax = plt.subplots(figsize=(7, 4.5))
ucretsiz = all(v == 0 for v in maliyet.values())
for r in tablo:
    m = r["model"]; dogru = float(r["genel"])
    x = (sum(sure[m]) / len(sure[m])) if ucretsiz else (maliyet[m] / dogru_adet[m] if dogru_adet[m] else 0)
    ax.scatter(x, dogru, s=60); ax.annotate(m, (x, dogru), textcoords="offset points", xytext=(5, 4), fontsize=8)
ax.set_xlabel("Ortalama süre / soru (sn)" if ucretsiz else "Doğru madde başına maliyet ($)")
ax.set_ylabel("Doğruluk (%)"); ax.set_ylim(0, 100); ax.grid(alpha=.3)
ax.set_title("Doğruluk ve maliyet")
fig.tight_layout(); fig.savefig(CIKTI / "dogruluk_maliyet.png", dpi=160)
print("Kaydedildi: sonuclar/isi_haritasi.png, sonuclar/dogruluk_maliyet.png")
