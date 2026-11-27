# Görsel Anlama Benchmark'ı: Sayma ve Sahne Sadakati (TR)

NEXA Fellowship · Week 4 · Tuana Metdar

Görsel anlayan yapay zekâ modellerine (VLM) fotoğraf verip Türkçe kısa sorular soruyorum: "Bu resimde kaç kişi var?",
"Tabelada ne yazıyor?", "Kırmızı çanta solda mı sağda mı?". Modeller resmi gerçekten görüyor mu, yoksa tahmin mi ediyor?

> **Sorular gizli, skorlar açık.** Gizli set Hugging Face'te erişim istekli (gated) dataset:
> [huggingface.co/datasets/tuana0410/gorsel-sayma-bench](https://huggingface.co/datasets/tuana0410/gorsel-sayma-bench).
> 50 soruluk açık demo set: [nexa-lab-ai/nexa-bench → `sorular/tuana0410.csv`](https://github.com/nexa-lab-ai/nexa-bench).
> Bu repoda kod, sonuçlar ve açık setin fotoğrafları (`acik/gorseller/`) var.

## Set

- **193 soru, 27 fotoğraf.** 13 fotoğraf benim çekimim, 14 fotoğraf başka kaynaklardan (internet vb.; `foto_kaynagi` sütunu).
- **Kategoriler:** sayma, renk/konum (sol-sağ, var-yok dahil), Türkçe yazı okuma (tabela, tahta, ekran). Zorluk 1–3.
- **`kaynak` sütunu:** her soru `insan` ya da `ai` olarak etiketli; iki grup tabloda ayrı raporlanır.
- **Cevap anahtarı önceden yazıldı:** doğru cevaplar hiçbir model denenmeden önce sabitlendi.

## Yöntem

- **Aynı koşul:** her model aynı fotoğrafı ve aynı mesajı alır; bir fotoğrafın soruları tek mesajda numaralı sorulur.
  Bulut modelleri API üzerinden (`scripts/calistir.py`, temperature 0), yerel modeller Ollama ile (`scripts/yerel_model.py`).
  Her cevabın yanına sağlayıcı, ayar ve süre kaydedilir.
- **Puanlama koddan (`scripts/puanla.py`):** modelin ham cevabı saklanır, doğru/yanlış kararını kod verir.
  - Sayı soruları: cevaptaki sayı (rakam ya da "iki", "beş" gibi Türkçe sayı sözcüğü) doğru sayıyla tam tutmalı.
  - Metin soruları: Türkçe küçük harfe çevrilir (İ→i, I→ı); doğru cevap bir kelimenin başında geçerse kabul edilir,
    böylece Türkçe ekler sorun olmaz ("mavi" → "mavidir", "sol" → "solunda"), ama kelime ortası sayılmaz ("sol" ≠ "konsol").
  - Bu ek kuralını, modellerin ham çıktılarına bakınca ekledim; değişiklik bütün modellere aynı uygulandı ve
    ham cevaplar yeniden puanlandı (modeller yeniden çalıştırılmadı).
- **Ücretsiz kotalar:** bulut modelleri Gemini API'nin ücretsiz katmanıyla çalıştı; maliyet 0, ama günlük kota ve
  sunucu yoğunluğu yüzünden bazı modeller tüm soruları bitiremedi. Tabloda "Kapsam" satırı her modelin kaç soru
  cevapladığını gösterir; eksik kalan modelin skoru, cevapladığı sorular üzerinden hesaplanır.
- **Yerel modeller:** büyük fotoğraflar küçük modellerin bağlamını aşıp döngüye soktuğu için fotoğraflar yerel
  modellere 1024 piksele küçültülerek gönderildi.

## Sonuçlar

![Model karşılaştırması](sonuclar/karsilastirma.png)

Sayısal tablo: [`sonuclar/skor_tablosu.md`](sonuclar/skor_tablosu.md)

### Bulgular

| # | Model | Genel | Sayma | Renk/Konum | Türkçe yazı | `insan` | `ai` | Soru |
|---|---|---|---|---|---|---|---|---|
| 1 | gemini-3.8-flash | **95%** | 96% | 95% | 89% | 91% | 100% | 93 |
| 2 | gemini-3.1-flash-lite | **82%** | 67% | 88% | 84% | 73% | 95% | 193 |
| 3 | gemini-3.6-flash | **81%** | 69% | 86% | 84% | 72% | 95% | 193 |
| 4 | gemini-3.5-flash-lite | **78%** | 63% | 85% | 76% | 71% | 88% | 193 |
| 5 | qwen2.5vl:3b (yerel) | **40%** | 39% | 45% | 16% | 40% | 40% | 193 |
| 6 | gemma-4-31b-it | **40%** | 47% | 40% | 25% | 42% | 37% | 172 |
| 7 | gemma-4-26b-a4b-it | **32%** | 39% | 32% | 16% | 39% | 22% | 193 |
| 8 | llava:7b (yerel) | **15%** | 0% | 22% | 8% | 11% | 20% | 193 |
| 9 | granite3.2-vision (yerel) | **6%** | 0% | 9% | 0% | 2% | 11% | 193 |
| 10 | moondream (yerel) | **0%** | 0% | 0% | 0% | 0% | 0% | 193 |

- **Büyük bulut modelleri ile küçük modeller arasında uçurum var.** Gemini ailesi %78–95 arasında, en iyi yerel model
  qwen2.5vl:3b %40'ta kaldı.
- **gemini-3.8-flash en yüksek skoru aldı ama yalnızca 93 soruyu cevapladı** (ücretsiz kota ve sunucu yoğunluğu);
  bu yüzden tam setteki modellerle birebir karşılaştırılmamalı.
- **Sayma, Gemini'nin küçük modellerinde en zayıf alan** (%63–69). Renk/konum sorularında aynı modeller %85–88.
- **Türkçe yazı okuma küçük modellerin en zayıf alanı:** qwen2.5vl ve gemma-4-26b %16, granite %0.
- **Küçük yerel modeller Türkçe soruda zorlandı:** moondream İngilizce "Yes" diye cevap verip ikinci soruyu atladı,
  llava cevap verdi ama sayı yerine "bir kaç kişi" gibi belirsiz ifadeler kullandı.
- **gemma modelleri sık sık cevap vermeden önce uzun düşünüp token sınırını doldurdu;** cevapsız kalan sorular
  yanlış sayıldığı için skorları düştü.
- **`kaynak=insan` etiketli sorular daha zor çıktı:** tüm modellerin ortalaması `insan` sorularda %41.7, `ai` sorularda %48.3.
- **Tabela okuma hatalarının çok azı Türkçe karakterden** (ş, ğ, ı, İ): en fazla 3/25.
- Maliyet: bütün çalıştırmalar ücretsiz kotalarla yapıldı (0 $); grafikte maliyet yerine soru başına süre var.

![Isı haritası](sonuclar/isi_haritasi.png)
![Doğruluk ve süre](sonuclar/dogruluk_maliyet.png)

## Nasıl koşulur

```bash
pip install -r requirements.txt
python scripts/dogrula.py      # biçim kontrolü
python scripts/calistir.py --saglayici gemini --model <ad>   # bulut modeli (GEMINI_API_KEY gerekir)
python scripts/yerel_model.py --model qwen2.5vl:3b --tumu    # yerel model (Ollama)
python scripts/durum.py        # hangi model kaç soru bitirdi
python scripts/puanla.py       # puanlar, skor tablosu
python scripts/tablo.py        # karşılaştırma tablosu
python scripts/grafik.py       # ısı haritası, doğruluk-süre grafiği
python scripts/hf_hazirla.py   # Hugging Face paketi
```

Gizli seti çalıştırmak için Hugging Face'ten erişim iste, dosyaları `gizli/` klasörüne koy.

## Lisans

Kod: MIT · Dataset: CC BY-NC 4.0 (HF kartına bakın)
