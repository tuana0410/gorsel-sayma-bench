"""Bir modelin sonuçlarını gizli/sonuclar.csv'den siler (o modeli baştan çalıştırmak için).
Kullanım:  python scripts/sil_model.py ollama/moondream:latest"""
import csv
import sys

from ortak import SONUCLAR, oku

if len(sys.argv) != 2:
    raise SystemExit("Kullanım: python scripts/sil_model.py <model adı>  (adları görmek için: python scripts/durum.py)")
model = sys.argv[1]
satirlar = oku(SONUCLAR)
kalan = [r for r in satirlar if r["model"] != model]
if len(kalan) == len(satirlar):
    raise SystemExit(f"'{model}' bulunamadı. Adları görmek için: python scripts/durum.py")
with open(SONUCLAR, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
    w.writeheader(); w.writerows(kalan)
print(f"{model}: {len(satirlar) - len(kalan)} satır silindi.")
