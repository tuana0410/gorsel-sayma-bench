"""LLM-as-judge (Task 4 · 03): açık uçlu ("bu resim ne anlatıyor?") cevapları hem sen hem bir hakem
model puanlar; bu script iki puanın ne kadar uyuştuğunu hesaplar.

gizli/hakem.csv:  soru_id, model, hakem_model, hakem_puan
Senin puanın:     gizli/sonuclar.csv → elle_puan sütunu

Kullanım:  python scripts/uyum.py
"""
from ortak import KOK, SONUCLAR, oku

benim = {(r["soru_id"], r["model"]): r.get("elle_puan", "").strip() for r in oku(SONUCLAR)}
ayni = yakin = n = 0
for h in oku(KOK / "gizli" / "hakem.csv"):
    b = benim.get((h["soru_id"], h["model"]), "")
    if not b or not h["hakem_puan"].strip():
        continue
    fark = abs(float(b) - float(h["hakem_puan"]))
    n += 1; ayni += fark == 0; yakin += fark <= 1

print(f"Karşılaştırılan cevap: {n} (hedef ≥20)")
if n:
    print(f"Birebir aynı puan : %{ayni/n*100:.1f}")
    print(f"En fazla 1 fark   : %{yakin/n*100:.1f}")
