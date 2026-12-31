# Altın standart denetimi — v3 → v4 (30.12.2026)

## Bulgu

İlk LLM koşusunda (gold v3, 122 RCT / 4.450 hücre) uyuşmazlıkların en büyük sınıfı
`arm_swap` çıktı: Sonnet 5.6 abstain kolunda tüm alanların **%9,1'i**, yanlış değerlerin
**%57'si**. Yayımlanmasaydı makalenin manşeti bu olacaktı.

**Denetim testi (döngüsel olmayan):** iki bağımsız model aynı hücrede aynı "hatayı"
yapıyor mu?

| | |
|---|---|
| Sonnet 5.6 `arm_swap` | 711 alan |
| Haiku 5.5 `arm_swap` | 686 alan |
| **aynı hücrede ikisi birden** | **655 (Sonnet'inkilerin %92'si)** |
| yoğunlaştığı deneme | 31 / 122 (bazılarında hücrelerin %73'ü) |

İki ayrı modelin aynı hücrelerde aynı sapmayı üretmesi model davranışı değil, **altın
standardın kendisinde sistematik bir kusur** demektir.

## Kök neden

`parse_tables.py` v3, `<thead>` ve `<tbody>` bloklarını **ayrı ayrı** ızgaraya açıyordu.
JATS'ta satır-etiketi sütununun başlık (stub) hücresi sıklıkla hiç yazılmıyor; bu durumda
başlık ızgarası gövdeden bir sütun dar kalıyor ve `labs[j]` gövdenin `j+1`. sütununa
düşüyordu — temiz bir **bir sola kayma**.

Örnek (PMC13613989, T1). Gerçek sütunlar: `satır | Baseline | 4-weeks | 8-weeks | 12-weeks`.

| | v3 altın (yanlış) | v4 altın (doğru) | iki modelin dediği |
|---|---|---|---|
| Task / 4-weeks | 22,31 (6,05) | **23,46 (4,93)** | 23,46 (4,93) |
| Task / 8-weeks | 23,46 (4,93) | **23,08 (4,91)** | 23,08 (4,91) |

Ayrıca aynı kayma yüzünden son veri sütunu `p-value` başlığını alıyor, modeller oraya
haklı olarak `null` veriyor ve bu **sahte çekimserlik** olarak sayılıyordu.

## Düzeltme (v4)

1. **Tek ızgara açılımı** — `<thead>` + `<tbody>` birlikte açılıyor; `rowspan` durumu
   bloklar arasında korunuyor, sütun hizası yapısal olarak garanti.
2. **Stub dolgusu + doğrulama** — başlık gövdeden tam 1 sütun darsa sola boş stub
   eklenir, ama yalnızca dolgudan sonra **sayısal veri taşıyan her sütun boş olmayan bir
   etiket alıyorsa** (`_labels_cover`). Aksi hâlde tablo düşürülür; tahmin yok.
3. **İstatistik sütunu elemesi güçlendirildi** (`STATPRE`): `p-value (…)`, `t-test`,
   `95% CI`, `mean difference`, `effect size` gibi ön ekler tam eşleme beklemeden eleniyor.
4. **Unicode tire normalizasyonu** (U+2010…U+2014, U+2212 → `-`), aksi hâlde `p ‐value`
   filtreye takılmıyordu.

## Sonuç

| | v3 | v4 |
|---|---|---|
| korpusa giren RCT | 122 | **140** |
| ayrıştırılan tablo | 223 | **254** |
| altın hücre | 4.450 | **5.149** |
| sonuç hücresi | 736 (31 deneme) | **862 (38 deneme)** |
| ortak anahtarda değişen değer | — | **448** |
| başlık/gövde hizası | denetlenmiyordu | **yapısal garanti + 45 tablo bilerek düşürüldü** |

v3 çıktıları silinmedi: `results/_v3_superseded/` altında duruyor (ham yanıtlar, hata
profili, v3 altın standardı) — denetimin kendisi tekrarlanabilir olsun diye.

## Makale için çıkarım

Bu, yan bir ayrıntı değil: **"birden çok modelin uyuştuğu uyuşmazlık, modelin değil
referansın hatasıdır"** kuralı, LLM-destekli çıkarım çalışmaları için uygulanabilir bir
doğrulama adımı. Ölçüm bölümünde yöntem olarak raporlanacak.
