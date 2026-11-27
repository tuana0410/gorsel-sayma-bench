"""Bulut modellerini ÜCRETSİZ kotalarla çalıştırır. Kart gerekmez.

Anahtarlar (PowerShell'de, her yeni terminalde bir kez):
  $env:GEMINI_API_KEY="AIza..."          # aistudio.google.com → Get API key
  $env:MISTRAL_API_KEY="..."             # console.mistral.ai → API Keys (Free mode)
  $env:OPENROUTER_API_KEY="sk-or-..."    # openrouter.ai → Keys (kredi YÜKLEME, sadece ':free' modeller)

Kullanım:
  python scripts/calistir.py --saglayici gemini --listele                 # model adlarını gör
  python scripts/calistir.py --saglayici gemini --model <ad> --dene       # 1 fotoğrafla dene
  python scripts/calistir.py --saglayici gemini --model <ad>              # tüm sorular
  (açık ağırlıklı yerel modeller için: scripts/yerel_model.py)

Ne yapar:
  - her fotoğrafı, o fotoğrafın sorularıyla TEK mesajda gönderir (yerel_model.py ile aynı istem)
  - cevabı puanlar, gizli/sonuclar.csv'ye EKLER (yarıda kesilirse tekrar çalıştır, kaldığı yerden devam eder)
  - OpenRouter'ın bildirdiği gerçek maliyeti 'tahmini_maliyet' sütununa yazar
"""
import argparse
import base64
import http.client
import csv
import json
import mimetypes
import os
import time
import urllib.error
import urllib.request
from collections import defaultdict

from ortak import KOK, SONUCLAR, SORULAR, oku, puanla
from yerel_model import PROMPT, ayristir

# Hepsi OpenAI uyumlu; hepsinin ÜCRETSİZ kotası var.
SAGLAYICI = {
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),        # yalnız ':free' biten modeller ücretsiz
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),                  # Free mode, telefon doğrulaması
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),  # AI Studio ücretsiz katman
    "ollama": ("http://localhost:11434/v1", None),                               # kendi bilgisayarın, anahtar yok
}
API, ANAHTAR = SAGLAYICI["openrouter"]
ALANLAR = ["soru_id", "model", "cevap", "dogru_mu", "sure_sn", "tahmini_maliyet", "not", "elle_puan"]


def istek(yol, veri=None, zaman=600):
    basliklar = {"Content-Type": "application/json"}
    if ANAHTAR:
        anahtar = os.environ.get(ANAHTAR)
        if not anahtar:
            raise SystemExit(f"{ANAHTAR} tanımlı değil (dosyanın başındaki kuruluma bak).")
        basliklar["Authorization"] = f"Bearer {anahtar}"
    req = urllib.request.Request(API + yol, data=json.dumps(veri).encode() if veri else None, headers=basliklar)
    with urllib.request.urlopen(req, timeout=zaman) as r:
        ham = r.read()
    try:
        return json.loads(ham)
    except ValueError:
        raise SystemExit(f"Sunucu JSON döndürmedi ({API + yol}): {ham[:300]!r}")


def listele(saglayici):
    modeller = istek("/models")["data"]
    if saglayici != "openrouter":
        print("Modeller (fotoğraf okuyanları seç: gemini-*, pixtral/mistral-small/medium):\n")
        for m in sorted(modeller, key=lambda m: m["id"]):
            print("  " + m["id"].removeprefix("models/"))
        return
    gorsel = [m for m in modeller if "image" in (m.get("architecture", {}).get("input_modalities") or [])]
    gorsel.sort(key=lambda m: m["id"])
    bedava = [m for m in gorsel if m["id"].endswith(":free")]
    print(f"Fotoğraf okuyabilen ÜCRETSİZ modeller ({len(bedava)}):\n")
    for m in bedava:
        print("  " + m["id"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--saglayici", default="openrouter", choices=list(SAGLAYICI))
    ap.add_argument("--bekle", type=float, default=6, help="istekler arası saniye (ücretsiz kotalar için)")
    ap.add_argument("--listele", action="store_true")
    ap.add_argument("--dene", action="store_true", help="yalnızca ilk fotoğraf")
    ap.add_argument("--gorseller", default=str(KOK / "gizli" / "gorseller"))
    a = ap.parse_args()
    global API, ANAHTAR
    API, ANAHTAR = SAGLAYICI[a.saglayici]
    if a.listele:
        return listele(a.saglayici)
    if not a.model:
        raise SystemExit("--model <id> ver (id'leri görmek için --listele)")

    sorular = [s for s in oku(SORULAR) if s.get("dogru_cevap", "").strip()
               and s.get("silindi", "").lower() not in ("true", "1", "evet")]
    yapilan = set()
    if SONUCLAR.exists() and SONUCLAR.stat().st_size:
        yapilan = {(r["model"], r["soru_id"]) for r in oku(SONUCLAR)}
    grup = defaultdict(list)
    for s in sorular:
        if (a.model, s["id"]) not in yapilan:
            grup[s["gorsel"]].append(s)
    if not grup:
        return print(f"{a.model}: tüm sorular zaten yapılmış.")
    if a.dene:
        grup = dict(list(grup.items())[:1])

    yeni_dosya = not SONUCLAR.exists() or SONUCLAR.stat().st_size == 0
    with open(SONUCLAR, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR)
        if yeni_dosya:
            w.writeheader()
        top_dogru = top_adet = top_maliyet = 0.0
        for gorsel, qs in grup.items():
            yol = os.path.join(a.gorseller, gorsel)
            if not os.path.exists(yol):
                print(f"  ! {gorsel} bulunamadı, atlandı"); continue
            tur = mimetypes.guess_type(yol)[0] or "image/jpeg"
            b64 = base64.b64encode(open(yol, "rb").read()).decode()
            mesaj = PROMPT + "\n".join(f"{k}. {s['soru'].strip()}" for k, s in enumerate(qs, 1))
            govde = {"model": a.model, "temperature": 0, "max_tokens": 8192,
                     "messages": [{"role": "user", "content": [
                         {"type": "text", "text": mesaj},
                         {"type": "image_url", "image_url": (f"data:{tur};base64,{b64}" if a.saglayici == "mistral"
                                                       else {"url": f"data:{tur};base64,{b64}"})}]}]}
            y = None
            for deneme in range(10):
                try:
                    t0 = time.time(); y = istek("/chat/completions", govde); sure = time.time() - t0
                    break
                except urllib.error.HTTPError as e:
                    hata = e.read().decode(errors="ignore")[:200]
                    if e.code == 429 and "day" in hata.lower():
                        raise SystemExit(f"Günlük ücretsiz kota doldu ({gorsel}). Yarın aynı komutu çalıştır, kaldığı yerden devam eder.")
                    if e.code in (429, 500, 502, 503, 504):
                        bekle = min(60 * (deneme + 1), 300)
                        print(f"  … model yoğun ({e.code}), {bekle} sn bekleniyor [{deneme + 1}/10]")
                        time.sleep(bekle); continue
                    raise SystemExit(f"Hata {e.code} ({gorsel}): {hata}")
                except (OSError, http.client.HTTPException) as e:  # zaman aşımı, bağlantı koptu vb.
                    print(f"  … bağlantı sorunu ({type(e).__name__}), 60 sn bekleniyor [{deneme + 1}/10]"); time.sleep(60)
            if y is None:
                print(f"  ! {gorsel} atlandı (model hep yoğundu). Komutu sonra tekrar çalıştırınca bu fotoğrafı yapar.")
                continue
            secim = y["choices"][0]
            metin = (secim["message"].get("content") or "")
            kesildi = secim.get("finish_reason") == "length"
            if kesildi:  # model sınır içinde bitiremedi: verebildiği cevaplar puanlanır, gerisi boş = yanlış
                print(f"  ! {gorsel}: cevap token sınırında kesildi, verilen kadarı kaydediliyor")
            if a.dene:
                print(f"  {gorsel}: {len(qs)} soru · {sure:.1f} sn\n\n--- Modelin ham cevabı ---\n{metin}")
                print("\n(Deneme kaydedilmedi. Düzgünse --dene olmadan çalıştır.)")
                return
            maliyet = float((y.get("usage") or {}).get("cost") or 0)
            cevap = ayristir(metin, len(qs))
            for k, s in enumerate(qs, 1):
                c = cevap.get(str(k), "")
                p = puanla(s, c)
                w.writerow({"soru_id": s["id"], "model": a.model, "cevap": c, "dogru_mu": f"{p:.2f}",
                            "sure_sn": f"{sure / len(qs):.2f}", "tahmini_maliyet": f"{maliyet / len(qs):.6f}",
                            "not": f"{a.saglayici} · temperature=0" + (" · token sınırında kesildi" if kesildi else ""), "elle_puan": ""})
                top_dogru += p; top_adet += 1
            f.flush(); top_maliyet += maliyet
            print(f"  {gorsel}: {len(qs)} soru · {sure:.1f} sn · ${maliyet:.4f}")
            time.sleep(a.bekle)
    print(f"\n{a.model}: %{top_dogru / max(top_adet, 1) * 100:.1f} doğru · {int(top_adet)} soru · ${top_maliyet:.3f}")


if __name__ == "__main__":
    main()
