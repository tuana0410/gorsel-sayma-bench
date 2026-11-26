# Görsel Anlama Benchmark'ı — Sayma ve Sahne Sadakati (TR)

NEXA Fellowship · Week 4 · Tuana Metdar

Yapay zeka modellerine **kendi çektiğim fotoğrafları** verip soru soruyorum: "Bu resimde kaç kişi var?",
"Tabelada ne yazıyor?", "Kırmızı araba solda mı sağda mı?". Modeller resmi gerçekten görüyor mu,
yoksa tahmin mi ediyor?

> Sorular gizli, skorlar açık. Fotoğraflar, sorular ve cevap anahtarı Hugging Face'te erişim istekli (gated)
> dataset olarak duruyor: **[HF linki buraya]**. Bu repoda yalnızca kod ve sonuçlar var.

## Yöntem

- **Kendi fotoğraflarım:** internette olmayan fotoğraflar, böylece model cevabı ezberlemiş olamaz.
- **Cevap anahtarı önceden yazıldı:** doğru cevaplar hiçbir model denenmeden önce sabitlendi.
- **Aynı koşul:** her model için yeni sohbet, hafıza kapalı, aynı fotoğraf, aynı soru metni:
  `Bu fotoğrafa bak ve soruyu kısa cevapla. Sayı soruluyorsa yalnızca rakam yaz. Soru: …`
  Model sürümü, tarih ve ayar `modeller.csv`'de.
- **Puanlama koddan:** modelin cevabı olduğu gibi kopyalanır, doğru/yanlış kararını `scripts/puanla.py` verir.
  Türkçe yazı karşılaştırması İ/I farkını korur: `ISTANBUL` ≠ `İSTANBUL`.
- **İnsan ve AI soruları ayrı raporlanır** (`kaynak` sütunu).

| Kategori | Örnek soru | Puanlama |
|---|---|---|
| Sayma | Resimde kaç kalem var? | `sayisal` |
| Renk / konum | Kırmızı araba solda mı sağda mı? | `tam_eslesme` |
| Türkçe yazı | Tabelada ne yazıyor? | `tam_eslesme` |
| (açık uçlu) | Bu resim ne anlatıyor? | `rubrik` + hakem model |

**Dağılım:** _[dogrula.py çıktısından]_

## Sonuçlar

_[sonuclar/skor_tablosu.md buraya]_

![Isı haritası](sonuclar/isi_haritasi.png)
![Doğruluk ve maliyet](sonuclar/dogruluk_maliyet.png)

**Yorum:** _[8–10 cümle: hangi model, hangi kategoride, neden?]_

**Hakem uyumu (vision model):** _[uyum.py çıktısı: %X]_

## Nasıl koşulur

```bash
pip install -r requirements.txt
python scripts/dogrula.py   # format + kural kontrolü
python scripts/puanla.py    # dogru_mu'yu hesaplar, skor tablosu üretir
python scripts/grafik.py    # grafikler
python scripts/uyum.py      # hakem modeliyle uyum
```

Gizli seti çalıştırmak için HF'ten erişim iste, dosyaları `gizli/` klasörüne koy.

### Dosya formatı

`gizli/sorular.csv`: `id, kaynak(insan|ai), kategori, zorluk(1-3), gorsel, soru, dogru_cevap, puanlama`
— `gorsel` = `gizli/gorseller/` içindeki dosya adı; `tam_eslesme` için alternatifler `|` ile (`sol|solda`);
`rubrik` için `2=…; 1=…; 0=…`.

`gizli/sonuclar.csv`: `soru_id, model, cevap, dogru_mu, sure_sn, tahmini_maliyet, not, elle_puan`
— `cevap` modelin ham cevabı (olduğu gibi yapıştır); `elle_puan` yalnızca rubrik sorularda senin puanın.

## Lisans

Kod: MIT · Dataset: CC BY-NC 4.0 (HF kartına bakın)
