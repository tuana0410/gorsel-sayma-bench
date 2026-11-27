"""Ortak yardımcılar: CSV okuma, Türkçe-duyarlı normalize ve puanlama."""
import csv
import re
import unicodedata
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SORULAR = KOK / "gizli" / "sorular.csv"
SONUCLAR = KOK / "gizli" / "sonuclar.csv"
MODELLER = KOK / "modeller.csv"
CIKTI = KOK / "sonuclar"

KATEGORILER = {"sayma", "renk_konum", "turkce_yazi"}
PUANLAMALAR = {"tam_eslesme", "sayisal", "rubrik"}


def oku(yol):
    with open(yol, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tekrarsiz(satirlar):
    """Aynı model aynı soruyu iki kez cevapladıysa (iki pencerede aynı model çalıştıysa) ilkini tutar."""
    gorulen, kalan = set(), []
    for r in satirlar:
        k = (r["model"], r["soru_id"])
        if k not in gorulen:
            gorulen.add(k); kalan.append(r)
    return kalan


def tr_kucuk(s):
    """Türkçe-duyarlı küçük harf: İ→i, I→ı. Böylece 'ISTANBUL' ≠ 'İSTANBUL' kalır."""
    s = unicodedata.normalize("NFC", s.strip())
    s = s.replace("İ", "i").replace("I", "ı")
    s = s.lower()
    return re.sub(r"\s+", " ", s).strip(" .!\"'")


def ascii_katla(s):
    """Türkçe karakterleri ASCII'ye indirger (yalnızca 'karakter hatası' teşhisi için)."""
    tablo = str.maketrans("çğıöşüâîû", "cgiosuaiu")
    return tr_kucuk(s).translate(tablo)


def rubrik_max(dogru_cevap):
    sayilar = [int(x) for x in re.findall(r"(\d+)\s*=", dogru_cevap)]
    return max(sayilar) if sayilar else 1


SAYI_KELIME = {"sıfır":0,"bir":1,"iki":2,"üç":3,"dört":4,"beş":5,"altı":6,"yedi":7,"sekiz":8,"dokuz":9,
               "on":10,"on bir":11,"on iki":12,"on üç":13,"on dört":14,"on beş":15,"yirmi":20}


def sayi_ayikla(metin):
    """Modelin serbest cevabından ilk sayıyı çıkarır: '3', 'Resimde 3 kişi var', 'üç kişi' → 3."""
    m = re.search(r"\d+", metin)
    if m:
        return int(m.group())
    t = tr_kucuk(metin)
    for kelime in sorted(SAYI_KELIME, key=len, reverse=True):
        if re.search(rf"(?<!\w){kelime}(?!\w)", t):
            return SAYI_KELIME[kelime]
    return None


def puanla(soru, cevap, elle_puan=""):
    """0–1 arası puan. cevap = modelin ham metin çıktısı. rubrik sorularda elle_puan kullanılır."""
    cevap = (cevap or "").strip()
    tur = soru["puanlama"]
    if tur == "rubrik":
        try:
            p = float(str(elle_puan).replace(",", "."))
        except ValueError:
            return 0.0
        return max(0.0, min(1.0, p / rubrik_max(soru["dogru_cevap"])))
    if not cevap:
        return 0.0
    if tur == "sayisal":
        n = sayi_ayikla(cevap)
        return 1.0 if n is not None and n == int(soru["dogru_cevap"]) else 0.0
    # tam_eslesme: cevap ya birebir aynı ya da doğru cevabı bir kelimenin BAŞINDA içeriyor.
    # Türkçe ek alır: "mavi" → "mavidir", "sol" → "solunda", "bebek arabası" → "bebek arabasını".
    # Kelimenin ortasında geçmesi sayılmaz ("sol" ≠ "konsol"). 3 harften kısa cevaplarda ek kabul edilmez.
    t = tr_kucuk(cevap)
    for a in soru["dogru_cevap"].split("|"):
        a = tr_kucuk(a)
        if not a:
            continue
        son = r"\w*" if len(a) >= 3 else r"(?!\w)"
        if t == a or re.search(rf"(?<!\w){re.escape(a)}{son}", t):
            return 1.0
    return 0.0


def turkce_karakter_hatasi(soru, cevap):
    """Yazı yanlış ama yalnızca Türkçe karakterler yüzünden mi yanlış? (ör. ŞIFA vs ŞİFA)"""
    if soru["kategori"] != "turkce_yazi" or soru["puanlama"] != "tam_eslesme":
        return False
    if puanla(soru, cevap) == 1.0 or not cevap:
        return False
    t = ascii_katla(cevap)
    return any(ascii_katla(a) in t for a in soru["dogru_cevap"].split("|"))
