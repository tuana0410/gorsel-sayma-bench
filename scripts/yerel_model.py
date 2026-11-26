"""Task 6 · Yerel model: Ollama'daki görsel modelle 30 soruyu çalıştırır.

Kurulum (bir kez):
  1) https://ollama.com adresinden Ollama'yı kur.
  2) Terminalde:  ollama pull qwen2.5vl:3b      (≈3 GB; olmazsa: gemma3:4b ya da llava:7b)
Çalıştır:
  python scripts/yerel_model.py --model qwen2.5vl:3b

Ne yapar:
  - gizli/sorular.csv içinden 3 kategori × 3 zorluk karışık 30 soru seçer (gizli/yerel_30.txt'ye yazar,
    aynı 30 soru bulut modelleriyle karşılaştırmada da kullanılır)
  - her fotoğrafı, o fotoğrafın seçilen sorularıyla tek mesajda modele gönderir (bulutla aynı prompt)
  - cevapları puanlar, gizli/sonuclar_yerel.csv'ye yazar
  - donanım, model boyutu ve karşılaştırma tablosunu ekrana basar (Task 6 tablosu için)
İnternet gerekmez (model indirildikten sonra).
"""
import argparse
import base64
import csv
import json
import os
import platform
import random
import re
import time
import urllib.request
from collections import defaultdict

from ortak import KOK, SONUCLAR, SORULAR, oku, puanla

OLLAMA = "http://localhost:11434"
PROMPT = ("Bu fotoğrafa bak ve soruları kısa cevapla. Sayı soruluyorsa yalnızca rakam yaz. "
          "Her cevabı soru numarasıyla, ayrı satırda yaz.\n\n")


def istek(yol, veri=None, zaman=600):
    req = urllib.request.Request(OLLAMA + yol, data=json.dumps(veri).encode() if veri else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=zaman) as r:
        return json.loads(r.read())


def otuz_sec(sorular, n=30, tohum=42):
    """3 kategori × 3 zorluk hücresinden sırayla çekerek dengeli 30 soru."""
    hucre = defaultdict(list)
    for s in sorular:
        hucre[(s["kategori"], s["zorluk"])].append(s)
    rnd = random.Random(tohum)
    for v in hucre.values():
        rnd.shuffle(v)
    secilen, anahtarlar = [], sorted(hucre)
    while len(secilen) < n and any(hucre.values()):
        for k in anahtarlar:
            if hucre[k] and len(secilen) < n:
                secilen.append(hucre[k].pop())
    return secilen


def ayristir(metin):
    cevap = {}
    for satir in metin.splitlines():
        m = re.match(r"^\s*\**\s*(\d{1,2})\s*[.):\-–]\s*\**\s*(.*)$", satir)
        if m and m.group(1) not in cevap:
            cevap[m.group(1)] = m.group(2).replace("**", "").strip()
    return cevap


def donanim():
    bilgi = {"işletim sistemi": f"{platform.system()} {platform.release()}",
             "işlemci": platform.processor() or platform.machine()}
    try:
        import psutil  # pip install psutil (isteğe bağlı)
        bilgi["RAM"] = f"{psutil.virtual_memory().total / 2**30:.1f} GB"
        bilgi["çekirdek"] = str(psutil.cpu_count(logical=False))
    except ImportError:
        bilgi["RAM"] = "psutil yok — Görev Yöneticisi > Performans'tan bak"
    return bilgi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5vl:3b")
    ap.add_argument("--gorseller", default=str(KOK / "gizli" / "gorseller"),
                    help="Fotoğraf klasörü (mümkünse orijinal fotoğraflar)")
    args = ap.parse_args()

    sorular = [s for s in oku(SORULAR) if s.get("dogru_cevap", "").strip() and s["puanlama"] != "rubrik"]
    liste_yolu = KOK / "gizli" / "yerel_30.txt"
    if liste_yolu.exists():
        idler = liste_yolu.read_text(encoding="utf-8").split()
        secilen = [s for s in sorular if s["id"] in idler]
    else:
        secilen = otuz_sec(sorular)
        liste_yolu.write_text("\n".join(s["id"] for s in secilen), encoding="utf-8")
    print(f"{len(secilen)} soru seçildi (gizli/yerel_30.txt)")

    try:
        modeller = {m["name"]: m for m in istek("/api/tags")["models"]}
    except Exception:
        raise SystemExit("Ollama'ya ulaşılamadı. Ollama uygulaması açık mı? (ollama serve)")
    if args.model not in modeller:
        raise SystemExit(f"{args.model} indirilmemiş. Önce:  ollama pull {args.model}")
    boyut = modeller[args.model].get("size", 0) / 2**30

    grup = defaultdict(list)
    for s in secilen:
        grup[s["gorsel"]].append(s)

    satirlar, toplam_sure = [], 0.0
    for gorsel, qs in grup.items():
        yol = os.path.join(args.gorseller, gorsel)
        if not os.path.exists(yol):
            print(f"  ! {gorsel} bulunamadı, atlandı")
            continue
        resim = base64.b64encode(open(yol, "rb").read()).decode()
        mesaj = PROMPT + "\n".join(f"{k}. {s['soru'].strip()}" for k, s in enumerate(qs, 1))
        t0 = time.time()
        yanit = istek("/api/chat", {"model": args.model, "stream": False,
                                    "messages": [{"role": "user", "content": mesaj, "images": [resim]}]})
        sure = time.time() - t0
        toplam_sure += sure
        cevap = ayristir(yanit["message"]["content"])
        for k, s in enumerate(qs, 1):
            c = cevap.get(str(k), "")
            satirlar.append({"soru_id": s["id"], "model": f"ollama/{args.model}", "cevap": c,
                             "dogru_mu": f"{puanla(s, c):.2f}", "sure_sn": f"{sure / len(qs):.2f}",
                             "tahmini_maliyet": "0", "not": "yerel · internet yok", "elle_puan": ""})
        print(f"  {gorsel}: {len(qs)} soru, {sure:.1f} sn")

    cikti = KOK / "gizli" / "sonuclar_yerel.csv"
    with open(cikti, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader()
        w.writerows(satirlar)

    dogru = sum(float(r["dogru_mu"]) for r in satirlar)
    print(f"\nYerel model {args.model}: %{dogru / len(satirlar) * 100:.1f} doğru · "
          f"{toplam_sure / len(satirlar):.2f} sn/soru · 0 TL · model {boyut:.1f} GB")
    for k, v in donanim().items():
        print(f"  {k}: {v}")

    # Aynı 30 soruda bulut modelleriyle karşılaştırma
    if SONUCLAR.exists():
        ids = {r["soru_id"] for r in satirlar}
        bulut = defaultdict(lambda: [0.0, 0, 0.0, 0.0])
        sor = {s["id"]: s for s in oku(SORULAR)}
        for r in oku(SONUCLAR):
            if r["soru_id"] in ids and r["soru_id"] in sor:
                b = bulut[r["model"]]
                b[0] += puanla(sor[r["soru_id"]], r["cevap"])
                b[1] += 1
                b[2] += float(r.get("sure_sn") or 0)
                b[3] += float(r.get("tahmini_maliyet") or 0)
        if bulut:
            print("\n| Model | Doğruluk | sn/soru | Maliyet (30 soru) | Donanım |\n|---|---|---|---|---|")
            print(f"| ollama/{args.model} | %{dogru / len(satirlar) * 100:.0f} | "
                  f"{toplam_sure / len(satirlar):.1f} | 0 | kendi bilgisayarım |")
            for m, (d, n, s, c) in sorted(bulut.items(), key=lambda x: -x[1][0] / x[1][1])[:3]:
                print(f"| {m} | %{d / n * 100:.0f} | {s / n:.1f} | ${c:.3f} | bulut |")
    print(f"\nKaydedildi: {cikti}")


if __name__ == "__main__":
    main()
