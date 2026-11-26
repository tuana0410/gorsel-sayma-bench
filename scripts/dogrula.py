"""Soru setinin ve sonuç dosyasının Week 4 kurallarına uyup uymadığını kontrol eder.

Kullanım:  python scripts/dogrula.py
"""
import sys
from collections import Counter

from ortak import KATEGORILER, PUANLAMALAR, SONUCLAR, SORULAR, oku

hatalar, uyarilar = [], []
sorular = oku(SORULAR)
idler = Counter(s["id"] for s in sorular)

for s in sorular:
    sid = s["id"]
    if idler[sid] > 1:
        hatalar.append(f"{sid}: id tekrar ediyor")
    if s["kaynak"] not in {"insan", "ai"}:
        hatalar.append(f"{sid}: kaynak insan|ai olmalı")
    if s["kategori"] not in KATEGORILER:
        hatalar.append(f"{sid}: bilinmeyen kategori '{s['kategori']}'")
    if s["zorluk"] not in {"1", "2", "3"}:
        hatalar.append(f"{sid}: zorluk 1-3 olmalı")
    if s["puanlama"] not in PUANLAMALAR:
        hatalar.append(f"{sid}: puanlama tam_eslesme|sayisal|rubrik olmalı")
    if not s["dogru_cevap"].strip():
        hatalar.append(f"{sid}: dogru_cevap boş — cevabı modelleri denemeden önce yaz")
    if not s.get("gorsel", "").strip():
        hatalar.append(f"{sid}: gorsel (dosya adı) boş")
    if s["puanlama"] == "sayisal" and not s["dogru_cevap"].strip().isdigit():
        hatalar.append(f"{sid}: sayisal sorunun cevabı tam sayı olmalı")

insan = [s for s in sorular if s["kaynak"] == "insan"]
ai = [s for s in sorular if s["kaynak"] == "ai"]
gorsel_insan = {s["gorsel"] for s in insan}

def oran3(grup):
    return sum(s["zorluk"] == "3" for s in grup) / len(grup) if grup else 0

print(f"İnsan sorusu  : {len(insan):>4}  (hedef ≥100)  · görsel: {len(gorsel_insan)}")
print(f"AI sorusu     : {len(ai):>4}  (hedef 40–80)")
print(f"Zorluk 3 oranı: insan %{oran3(insan)*100:.0f} · ai %{oran3(ai)*100:.0f}  (hedef ≥%20)")
print("Kategori × zorluk (insan):", dict(Counter((s['kategori'], s['zorluk']) for s in insan)))

if len(insan) < 100: uyarilar.append("insan sorusu 100'ün altında")
if not 40 <= len(ai) <= 80: uyarilar.append("AI sorusu 40–80 aralığında değil")
if insan and oran3(insan) < 0.2: uyarilar.append("insan setinde zorluk 3 oranı %20'nin altında")
if len({s['kategori'] for s in insan}) < 3: uyarilar.append("insan setinde 3 kategori yok")

if SONUCLAR.exists():
    sonuclar = oku(SONUCLAR)
    bilinmeyen = {r["soru_id"] for r in sonuclar} - set(idler)
    if bilinmeyen:
        hatalar.append(f"sonuclar.csv'de sorular.csv'de olmayan id'ler: {sorted(bilinmeyen)[:5]}")
    modeller = {r["model"] for r in sonuclar}
    print(f"Sonuç satırı  : {len(sonuclar)} · model: {len(modeller)} (hedef ≥10)")
    if len(modeller) < 10: uyarilar.append("10'dan az model")

for u in uyarilar: print("UYARI:", u)
for h in hatalar: print("HATA :", h)
print("✓ Format hatası yok." if not hatalar else f"✗ {len(hatalar)} hata.")
sys.exit(1 if hatalar else 0)
