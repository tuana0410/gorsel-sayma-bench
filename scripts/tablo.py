"""Hocanın istediği biçimde karşılaştırma tablosu üretir:
satırlar = ölçülen yetenekler (gruplu), sütunlar = modeller, her satırın en iyisi mavi.

Önce puanla.py çalıştır (sonuclar/skor_tablosu.csv oluşur). Kullanım:
    python scripts/tablo.py                       # sonuclar/karsilastirma.png + .html
    python scripts/tablo.py --girdi ornek.csv --cikti ornek   # deneme verisiyle
"""
import argparse
import html
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from ortak import CIKTI, MODELLER, oku

# (grup, satır adı, alt etiket, skor_tablosu sütunu)
SATIRLAR = [
    ("Genel", "Tüm sorular", "doğruluk", "genel"),
    ("Yetenek", "Sayma", "nesne/kişi sayısı", "sayma"),
    ("", "Renk / konum", "renk, sol-sağ, var-yok", "renk_konum"),
    ("", "Türkçe yazı okuma", "tabela, tahta, ekran", "turkce_yazi"),
    ("Zorluk", "Kolay", "zorluk 1", "zorluk1"),
    ("", "Orta", "zorluk 2", "zorluk2"),
    ("", "Zor", "zorluk 3", "zorluk3"),
    ("Soru kaynağı", "kaynak = insan", "", "insan"),
    ("", "kaynak = ai", "", "ai"),
]
MAVI, MAVI_KENAR, GRI = "#a8d1ff", "#3b82f6", "#e5e7eb"


def deger(r, k):
    try:
        return float(r[k])
    except (KeyError, TypeError, ValueError):
        return None


def ciz(tablo, firmalar, yol, baslik):
    modeller = [r["model"] for r in tablo]
    n = len(modeller)
    sol, grup_g, ad_g, alt_g, kol_g, sat_y = 0.0, 1.5, 2.2, 1.9, 1.35, 0.5
    toplam_g = grup_g + ad_g + alt_g + kol_g * n
    toplam_y = sat_y * (len(SATIRLAR) + 1.6)
    fig, ax = plt.subplots(figsize=(toplam_g * 0.95, toplam_y * 0.95 + 0.6))
    ax.set_xlim(0, toplam_g); ax.set_ylim(toplam_y, -0.6); ax.axis("off")
    ax.text(0, -0.35, baslik, fontsize=13, weight="bold", va="center")

    x0 = grup_g + ad_g + alt_g
    y = 0
    ax.text(grup_g, y + 0.4, "Ölçüm", fontsize=10.5, va="center")
    for j, m in enumerate(modeller):
        cx = x0 + kol_g * (j + 0.5)
        ax.text(cx, y + 0.28, m, fontsize=9.5, ha="center", va="center", weight="bold")
        ax.text(cx, y + 0.58, firmalar.get(m, ""), fontsize=8, ha="center", va="center", color="#6b7280")
    y += 0.8
    ax.plot([0, toplam_g], [y, y], color="#9ca3af", lw=1)

    for i, (grup, ad, alt, k) in enumerate(SATIRLAR):
        degerler = [deger(r, k) for r in tablo]
        gecerli = [v for v in degerler if v is not None]
        en_iyi = max(gecerli) if gecerli else None
        if grup:
            ax.plot([0, toplam_g], [y, y], color="#9ca3af", lw=1) if i else None
            ax.text(0.05, y + sat_y / 2, grup, fontsize=9.5, va="center", color="#374151")
        else:
            ax.plot([grup_g, toplam_g], [y, y], color="#d1d5db", lw=0.8)
        ax.text(grup_g, y + sat_y / 2, ad, fontsize=10.5, va="center")
        ax.text(x0 - 0.1, y + sat_y / 2, alt, fontsize=8, va="center", ha="right", color="#6b7280")
        for j, v in enumerate(degerler):
            cx = x0 + kol_g * j
            enmi = v is not None and en_iyi is not None and abs(v - en_iyi) < 0.05
            if enmi:
                ax.add_patch(Rectangle((cx + 0.03, y + 0.03), kol_g - 0.06, sat_y - 0.06,
                                       facecolor=MAVI, edgecolor=MAVI_KENAR, lw=1.2))
            ax.text(cx + kol_g / 2, y + sat_y / 2, "—" if v is None else f"{v:.1f}%",
                    fontsize=10.5, ha="center", va="center", weight="bold" if enmi else "normal")
        y += sat_y
    ax.plot([0, toplam_g], [y, y], color="#9ca3af", lw=1)
    madde = tablo[0].get("madde", "") if tablo else ""
    ax.text(0, y + 0.35, f"Yöntem: her model aynı soruları aynı istemle yanıtladı; puanlama kodla (scripts/puanla.py). "
            f"Mavi = satırın en iyisi. Model başına madde: {madde}.", fontsize=8, color="#6b7280", va="center")
    fig.tight_layout()
    fig.savefig(yol.with_suffix(".png"), dpi=170, facecolor="white")


def html_yaz(tablo, firmalar, yol, baslik):
    modeller = [r["model"] for r in tablo]
    bas = "".join(f"<th>{html.escape(m)}<br><small>{html.escape(firmalar.get(m, ''))}</small></th>" for m in modeller)
    govde = []
    for grup, ad, alt, k in SATIRLAR:
        degerler = [deger(r, k) for r in tablo]
        en = max([v for v in degerler if v is not None], default=None)
        hucre = "".join(
            f'<td class="{"best" if v is not None and en is not None and abs(v - en) < 0.05 else ""}">'
            f'{"—" if v is None else f"{v:.1f}%"}</td>' for v in degerler)
        govde.append(f'<tr class="{"g" if grup else ""}"><td class="grp">{html.escape(grup)}</td>'
                     f'<td>{html.escape(ad)}</td><td class="alt">{html.escape(alt)}</td>{hucre}</tr>')
    yol.with_suffix(".html").write_text(f"""<!DOCTYPE html><html lang="tr"><meta charset="utf-8">
<title>{html.escape(baslik)}</title><style>
body{{font-family:system-ui,sans-serif;margin:24px;color:#111}}table{{border-collapse:collapse}}
th,td{{padding:9px 14px;border-bottom:1px solid #e5e7eb;text-align:center}}
th{{border-bottom:2px solid #9ca3af;font-weight:600}}th small{{color:#6b7280;font-weight:400}}
td:nth-child(-n+3){{text-align:left}}.grp{{color:#374151;font-size:.9em}}.alt{{color:#6b7280;font-size:.8em}}
tr.g td{{border-top:1.5px solid #9ca3af}}td.best{{background:#a8d1ff;font-weight:700;outline:1.5px solid #3b82f6}}
</style><h2>{html.escape(baslik)}</h2><table><tr><th></th><th>Ölçüm</th><th></th>{bas}</tr>{''.join(govde)}</table>
<p style="color:#6b7280;font-size:.85em">Mavi = satırın en iyisi. Puanlama kodla yapıldı (scripts/puanla.py).</p>""",
                                          encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--girdi", default=str(CIKTI / "skor_tablosu.csv"))
    p.add_argument("--cikti", default=str(CIKTI / "karsilastirma"))
    p.add_argument("--baslik", default="Türkçe Görsel Anlama Benchmark — model karşılaştırması")
    a = p.parse_args()
    tablo = sorted(oku(a.girdi), key=lambda r: -(deger(r, "genel") or 0))
    try:
        firmalar = {r["model"]: r["firma"] for r in oku(MODELLER)}
    except FileNotFoundError:
        firmalar = {}
    yol = Path(a.cikti); yol.parent.mkdir(parents=True, exist_ok=True)
    ciz(tablo, firmalar, yol, a.baslik)
    html_yaz(tablo, firmalar, yol, a.baslik)
    print(f"Kaydedildi: {yol.with_suffix('.png')}, {yol.with_suffix('.html')}")
