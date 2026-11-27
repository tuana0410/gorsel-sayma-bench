"""Hangi model kaç soruyu bitirdi? Kullanım:  python scripts/durum.py"""
from collections import defaultdict

from ortak import SONUCLAR, SORULAR, oku, tekrarsiz

toplam = len([s for s in oku(SORULAR) if s.get("dogru_cevap", "").strip()])
adet, puan = defaultdict(int), defaultdict(float)
for r in tekrarsiz(oku(SONUCLAR)):
    adet[r["model"]] += 1
    puan[r["model"]] += float(r["dogru_mu"] or 0)

print(f"{'model':<32}{'soru':>10}{'doğru':>9}   durum")
for m in sorted(adet, key=lambda m: -adet[m]):
    bitti = "BİTTİ" if adet[m] >= toplam else f"{toplam - adet[m]} eksik"
    print(f"{m:<32}{adet[m]:>5}/{toplam:<4}{puan[m] / adet[m] * 100:>8.1f}%   {bitti}")
print(f"\nBiten model: {sum(adet[m] >= toplam for m in adet)} / {len(adet)}")
