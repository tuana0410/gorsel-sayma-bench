"""Modellerin ham cevaplarından (sonuclar.csv 'cevap' sütunu) puanları kodla hesaplar.

- dogru_mu sütununu yeniden yazar (elle girilen değere güvenmez)
- sonuclar/ altına açık paylaşılabilir özet tablolar üretir (soru metni İÇERMEZ)

Kullanım:  python scripts/puanla.py
"""
import csv
from collections import defaultdict

from ortak import CIKTI, SONUCLAR, SORULAR, oku, puanla, tekrarsiz, turkce_karakter_hatasi

sorular = {s["id"]: s for s in oku(SORULAR)}
ham = oku(SONUCLAR)
satirlar = tekrarsiz(ham)
eksik = [r for r in satirlar if r["soru_id"] not in sorular]
if eksik:
    print(f"{len(eksik)} cevap, sorular.csv'de olmayan (silinmiş) sorulara ait; puanlamaya katılmadı.")
    satirlar = [r for r in satirlar if r["soru_id"] in sorular]
if len(ham) != len(satirlar):
    print(f"{len(ham) - len(satirlar)} tekrarlı satır çıkarıldı (aynı model aynı soru, ilki tutuldu).")
CIKTI.mkdir(exist_ok=True)

for r in satirlar:
    r["dogru_mu"] = f"{puanla(sorular[r['soru_id']], r['cevap'], r.get('elle_puan', '')):.2f}"

with open(SONUCLAR, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
    w.writeheader(); w.writerows(satirlar)


def tablo(anahtar):
    toplam = defaultdict(float); adet = defaultdict(int)
    for r in satirlar:
        s = sorular[r["soru_id"]]
        k = anahtar(r, s)
        toplam[k] += float(r["dogru_mu"]); adet[k] += 1
    return {k: (toplam[k] / adet[k] * 100, adet[k]) for k in toplam}


modeller = sorted({r["model"] for r in satirlar})
kategoriler = ["sayma", "renk_konum", "turkce_yazi"]
genel = tablo(lambda r, s: r["model"])
mk = tablo(lambda r, s: (r["model"], s["kategori"]))
mz = tablo(lambda r, s: (r["model"], s["zorluk"]))
mi = tablo(lambda r, s: (r["model"], s["kaynak"]))

sirali = sorted(modeller, key=lambda m: -genel[m][0])
with open(CIKTI / "skor_tablosu.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["model", "genel", *kategoriler, "zorluk1", "zorluk2", "zorluk3", "insan", "ai", "madde"])
    for m in sirali:
        g = lambda t, k: f"{t[k][0]:.1f}" if k in t else ""
        w.writerow([m, f"{genel[m][0]:.1f}", *[g(mk, (m, k)) for k in kategoriler],
                    *[g(mz, (m, z)) for z in "123"], g(mi, (m, "insan")), g(mi, (m, "ai")), genel[m][1]])

# Markdown tablo (README / HF kartı / portföy için)
md = ["| # | Model | Genel | Sayma | Renk/Konum | Türkçe yazı | İnsan | AI | Soru |", "|---|---|---|---|---|---|---|---|---|"]
for i, m in enumerate([m for m in sirali if genel[m][1] >= 50], 1):
    h = lambda t, k: f"{t[k][0]:.0f}%" if k in t else "–"
    md.append(f"| {i} | {m} | **{genel[m][0]:.0f}%** | {h(mk,(m,'sayma'))} | {h(mk,(m,'renk_konum'))} | "
              f"{h(mk,(m,'turkce_yazi'))} | {h(mi,(m,'insan'))} | {h(mi,(m,'ai'))} | {genel[m][1]} |")
(CIKTI / "skor_tablosu.md").write_text("\n".join(md) + "\n", encoding="utf-8")

# Türkçe karakter teşhisi: yazı yanlış ama yalnızca ş/ğ/ı/İ yüzünden
tk = defaultdict(lambda: [0, 0])
for r in satirlar:
    s = sorular[r["soru_id"]]
    if s["kategori"] == "turkce_yazi" and s["puanlama"] == "tam_eslesme":
        tk[r["model"]][1] += 1
        tk[r["model"]][0] += turkce_karakter_hatasi(s, r["cevap"])

print("\n".join(md))
print("\nTürkçe karakter yüzünden yanlış yazılan tabelalar (model: hata/toplam):")
for m in sirali:
    if tk[m][1]:
        print(f"  {m}: {tk[m][0]}/{tk[m][1]}")
ins = [float(r["dogru_mu"]) for r in satirlar if sorular[r["soru_id"]]["kaynak"] == "insan"]
ais = [float(r["dogru_mu"]) for r in satirlar if sorular[r["soru_id"]]["kaynak"] == "ai"]
if ins and ais:
    print(f"\nİnsan soruları ort. %{sum(ins)/len(ins)*100:.1f} · AI soruları ort. %{sum(ais)/len(ais)*100:.1f}"
          f" → daha zor olan: {'insan' if sum(ins)/len(ins) < sum(ais)/len(ais) else 'AI'}")
doymus = [m for m in modeller if genel[m][0] >= 95]
if len(doymus) == len(modeller):
    print("\n⚠ Bütün modeller %95+ — benchmark doymuş. Zorluk 3 madde ekle, tekrar koş.")
