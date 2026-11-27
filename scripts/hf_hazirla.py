"""Hugging Face gated dataset paketini hazırlar → hf/yukle/ klasörü (sürükleyip HF'e yükle).

- Açık sete (nexa-bench) ayrılan 40 soru ÇIKARILIR: gizli set ile açık set çakışmaz.
- Sadece kendi çektiğim fotoğraflar (foto_kaynagi=kendi) dosya olarak konur:
  küçültülür, konum dahil EXIF silinir, 23'te yüzler pikselleştirilir, 24'te plakalar bulanıklaştırılır.
- İnternetten alınan fotoğrafların soruları kalır ama fotoğraf dosyası konmaz (telif); `gorsel` sütunu boş.
- sonuclar/skor_tablosu.md varsa kartın Skorlar bölümüne eklenir.

Kullanım:  python scripts/puanla.py   (önce)
           python scripts/hf_hazirla.py
"""
import csv
import shutil
from collections import Counter

from PIL import Image, ImageFilter

from ortak import CIKTI, KOK, SORULAR, oku

ACIK = set("""F07-6 F08-4 F08-7 F08-9 F09-2 F09-6 F10-2 F10-4 F11-3 F11-4 F11-6 F11-I3 F12-3 F12-8 F13-5 F13-6
F22-6 F22-8 F22-I2 F24-6 F24-7 F24-9 F24-I1 F24-I2 F24-I3 F25-4 F25-5 F25-6 F25-I1 F25-I2 F25-I3
F26-1 F26-2 F26-3 F26-I2 F26-I3 F27-2 F27-3 F27-9 F27-I2""".split())

# Görsel boyutuna göre oran (sol, üst, sağ, alt)
YUZ_23 = [(0.375, 0.6469, 0.4833, 0.7344), (0.7208, 0.6219, 0.8125, 0.6906), (0.7875, 0.6406, 0.8875, 0.7125),
          (0.2083, 0.6531, 0.275, 0.7219), (0.2292, 0.6406, 0.3125, 0.7031), (0.6958, 0.7438, 0.7417, 0.7844),
          (0.9583, 0.675, 1.0, 0.7562)]
PLAKA_24 = [(0.895, 0.734, 0.9525, 0.749), (0.6875, 0.741, 0.741, 0.7556)]

HEDEF = KOK / "hf" / "yukle"
GORSEL = KOK / "gizli" / "gorseller"


def kutu(im, oran):
    w, h = im.size
    return tuple(int(round(v * s)) for v, s in zip(oran, (w, h, w, h)))


def isle(kaynak, hedef):
    im = Image.open(kaynak).convert("RGB")
    im.thumbnail((1600, 1600))
    ad = kaynak.name
    if ad.startswith("23_"):
        for o in YUZ_23:  # pikselleştir: kişiler sayılabilir kalır, yüzler tanınmaz
            b = kutu(im, o)
            r = im.crop(b)
            r = r.resize((max(1, r.width // 14), max(1, r.height // 14))).resize(r.size, Image.NEAREST)
            im.paste(r, b)
    if ad.startswith("24_"):
        for o in PLAKA_24:
            b = kutu(im, o)
            im.paste(im.crop(b).filter(ImageFilter.GaussianBlur(10)), b)
    im.save(hedef.with_suffix(".jpg"), quality=88)  # EXIF yazılmaz
    return hedef.with_suffix(".jpg").name


def main():
    sorular = [s for s in oku(SORULAR) if s.get("dogru_cevap", "").strip() and s["id"] not in ACIK]
    if HEDEF.exists():
        shutil.rmtree(HEDEF)
    (HEDEF / "gorseller").mkdir(parents=True)

    yeni_ad = {}
    for s in sorular:
        kendi = (s.get("foto_kaynagi") or "").strip() == "kendi"
        g = s["gorsel"]
        if kendi and g not in yeni_ad:
            yeni_ad[g] = "gorseller/" + isle(GORSEL / g, HEDEF / "gorseller" / g)
        s["gorsel_dosyasi"] = yeni_ad.get(g, "")
        s["foto_kaynagi"] = "kendi" if kendi else "başka kaynak (dosya paylaşılmadı)"

    alanlar = ["id", "kaynak", "kategori", "zorluk", "gorsel_dosyasi", "foto_kaynagi", "soru", "dogru_cevap", "puanlama"]
    with open(HEDEF / "sorular.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorular)

    # Kart
    kay = Counter(s["kaynak"] for s in sorular)
    kat_z = Counter((s["kategori"], s["zorluk"]) for s in sorular)
    kats = ["sayma", "renk_konum", "turkce_yazi"]
    dagilim = "| kategori | zorluk 1 | zorluk 2 | zorluk 3 |\n|---|---|---|---|\n" + "\n".join(
        f"| {k} | " + " | ".join(str(kat_z[(k, z)]) for z in "123") + " |" for k in kats)
    kendi_soru = sum(1 for s in sorular if s["gorsel_dosyasi"])
    skor = (CIKTI / "skor_tablosu.md").read_text(encoding="utf-8") if (CIKTI / "skor_tablosu.md").exists() \
        else "_Skor tablosu: GitHub reposundaki sonuclar/ klasörü._"
    sablon = (KOK / "hf" / "README.md").read_text(encoding="utf-8")
    on_bilgi = sablon.split("---", 2)[1]
    kart = f"""---{on_bilgi}---

# Görsel Anlama — Sayma ve Sahne Sadakati (TR)

Görsel anlayan yapay zekâ modellerinin (VLM) Türkçe sorularla fotoğrafları ne kadar doğru okuduğunu ölçen gizli set:
nesne sayma, renk/konum ve Türkçe tabela/yazı okuma. NEXA Fellowship Week 4 kapsamında hazırlandı.

**Sorular gizli, skorlar açık.** Erişim isteği elle onaylanır.

## İçerik

- `sorular.csv`: {len(sorular)} soru. `kaynak` sütununda {kay['insan']} soru `insan`, {kay['ai']} soru `ai` etiketli; iki grup ayrı raporlanır.
- `gorseller/`: kendi çektiğim fotoğraflar ({len(yeni_ad)} dosya, {kendi_soru} soru). Küçültüldü, konum dahil EXIF silindi;
  sınıf fotoğrafında yüzler pikselleştirildi, park yeri fotoğrafında plakalar bulanıklaştırıldı.
- Benim çekmediğim fotoğrafların {len(sorular) - kendi_soru} sorusu sette var, fotoğraf dosyaları telif nedeniyle paylaşılmadı
  (`foto_kaynagi` sütunu).
- Açık demo set (50 soru) ayrı: github.com/nexa-lab-ai/nexa-bench → `sorular/tuana0410.csv`. İki set çakışmaz.

| Sütun | Açıklama |
|---|---|
| `id` | madde kimliği |
| `kaynak` | `insan` / `ai` |
| `kategori` | `sayma`, `renk_konum`, `turkce_yazi` |
| `zorluk` | 1–3 |
| `gorsel_dosyasi` | `gorseller/` içindeki dosya (boşsa paylaşılmadı) |
| `soru`, `dogru_cevap`, `puanlama` | `tam_eslesme`: alternatifler dikey çizgiyle ayrılır; `sayisal`: tam sayı |

## Dağılım

{dagilim}

## Skorlar

Skorlar 193 soruluk tam set üzerinde hesaplandı (açık sete ayrılan sorular dahil).

{skor}

## Kod

https://github.com/tuana0410/gorsel-sayma-bench

## Lisans

CC BY-NC 4.0
"""
    (HEDEF / "README.md").write_text(kart, encoding="utf-8")
    print(f"Hazır: {HEDEF}  ·  {len(sorular)} soru  ·  {len(yeni_ad)} fotoğraf")


if __name__ == "__main__":
    main()
