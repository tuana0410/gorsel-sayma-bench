---
license: cc-by-nc-4.0
language:
- tr
task_categories:
- visual-question-answering
pretty_name: Görsel Anlama — Sayma ve Sahne Sadakati (TR)
size_categories:
- n<1K
extra_gated_prompt: "Bu set benchmark kontaminasyonunu önlemek için gizlidir. Soruları eğitim verisine koymayacağınızı ve yeniden yayınlamayacağınızı onaylayın."
extra_gated_fields:
  Ad Soyad: text
  Kullanım amacı: text
  Soruları eğitimde kullanmayacağımı ve yeniden yayınlamayacağımı onaylıyorum: checkbox
---

# Görsel Anlama — Sayma ve Sahne Sadakati (TR)

Görsel anlayan yapay zeka modellerinin (VLM) Türkçe sorularla fotoğrafları ne kadar doğru okuduğunu ölçen set:
nesne sayma, renk/konum ve Türkçe tabela okuma. Fotoğrafların hepsi yazarın kendi çekimi.
NEXA Fellowship Week 4 kapsamında hazırlandı.

**Sorular gizli, skorlar açık.** Erişim isteği manuel onaylanır.

## İçerik

| Alan | Açıklama |
|---|---|
| `id` | madde kimliği |
| `kaynak` | `insan` (elle yazıldı) / `ai` (AI'a ürettirildi, ayrı raporlanır) |
| `kategori` | `sayma`, `renk_konum`, `turkce_yazi` |
| `zorluk` | 1–3 |
| `gorsel` | fotoğraf dosyası |
| `soru`, `dogru_cevap`, `puanlama` | kontrol maddesi ve cevap anahtarı |

## Dağılım

_[kategori × zorluk tablosu]_

## Skorlar

_[skor_tablosu.md]_

Değerlendirme tarihi, model sürümleri ve ayarlar: GitHub reposundaki `modeller.csv`.

## Kod

GitHub: _[repo linki]_

## Lisans

CC BY-NC 4.0
