# Faz A — Ölçülmüş hata profili (0011 yeniden inşa)

> **Bu sürüm hakkında (31.12.2026).** Aşağıdaki metin, planın **19.10.2026**'da sürüm
> denetimine giren hâlidir. Yalnız **dergi seçimi ve gönderim geçmişine** ilişkin
> bölümler çıkarılmıştır (açılış gerekçesi, dergi seçimine ayrılmış iki bölüm ve
> başka bir projeye ait dosya yolu ile maliyet satırı). Açılış paragrafı, gönderim
> geçmişine atıf yapmadan **yeniden yazılmıştır**; metnin geri kalanı değiştirilmemiştir.
> **Bilimsel içerik korunmuştur:** tasarım, altın standart, korpus, ayrıştırıcı geçmişi,
> 1–5. adımlar ve planlanan ölçek olduğu gibidir. Çıkarılan yerler `[…]` ile işaretlidir.
> Tam dosya yazarın özel sürüm denetimindedir.

**Neden:** Makalenin önceki hâlinde çıkarım hatası **varsayılıyordu**; kendi
Limitations'ında yazdığı gibi: *"no LLM was run in this study — extraction error is
modelled parametrically."* Fan 2026 ve Yisha 2026 hatayı ölçtü; biz varsayıp sonucunu
hesapladık. Bu faz o varsayımı **ölçümle** değiştirir.  […]

## Boşluğun hâlâ açık olduğu doğrulandı (19.10.2026)

| Çalışma | Ne yapıyor | Sonuç analizi? |
|---|---|---|
| arXiv 2507.15152 — 58 RCT, 6 meta-analiz, 3 model, 22.196 hata | alan düzeyinde precision/recall + 3 kademeli otomasyon rehberi | **YOK** |
| BMC MRM 2025 — 105 deneme, 2 European Urology derlemesi, GPT-4 vs Claude 3 Opus | doğruluk | **YOK** |
| Fan 2026 / Yisha 2026 | hata sıklığı ve alan dağılımı | **YOK** |

Hiçbiri çıkarım hatasının **havuzlanmış etki, heterojenlik, kapsama ve small-study
testine** ne yaptığına bakmıyor. Bizim 882 hücrelik makinemiz tam orada duruyor.

## 2507.15152'nin ölçtüğü hata karışımı — bizim için kritik

| Hata tipi | Pay |
|---|---|
| **Eksik (çıkarılamama)** | **%87,8** (19.470) |
| Yanlış değer | %10,3 (2.296) |
| Aşırı genelleme | %1,2 (267) |
| Yanlış birim | %0,7 (163) |

Bizim simülasyonumuzun bulgusu: **çıkarılamama tek iyi huylu mekanizma** (%30'da bile
bias, I² ve kapsama bozulmuyor). Yani gerçek dünyadaki baskın hata, en zararsız olanı.
Bu, makalenin şu anki çerçevesini **tersine çeviren** bir sonuç:

> LLM çıkarımının ürettiği hata karışımı, en az yayılan mekanizmanın hâkimiyetinde —
> *tahmin etmeye zorlanmadığı sürece.* Aracı "her alanı doldur" diye ayarlamak, iyi huylu
> başarısızlığı kötü huylu olana çevirir. Denetim yükü bu yüzden doğruluk oranına değil,
> **aracın çekimser kalıp kalmadığına** bağlı.

Bu, savunulabilir ve aykırı bir tez.  […]

## Tasarım

### Tasarım iki kez revize edildi — ikisi de ölçümle, varsayımla değil

| Sürüm | Altın standart | Ölçülen verim | Karar |
|---|---|---|---|
| v1 | meta-analizin çıkarım tablosu, ≥%50 OA şartı | 25 derleme → **0** | eşik yanlış kurgu; OA oranı yapısal olarak %17–48 |
| v2 | aynı, havuzlama | 30 derleme → 130 satır → 54 bağlandı → **8 kullanılabilir** | derleme başına 0,27 deneme; boru hattı kırılgan |
| **v3** | **RCT'nin KENDİ yapılandırılmış sonuç tablosu (JATS XML)** | 120 RCT → **96 (%80)**, 6.393 hücre | **seçildi** |

**v3 altın standart:** açık erişim RCT'nin kendi sonuç tablosu — makine-okunur, elle çıkarım
yok, fabrikasyon riski yok. Meta-analize hiç ihtiyaç yok. Üstelik meta-analiz tablosundan
**daha** güvenilir: Gøtzsche 2007 tam da o tabloların çıkarım hatası içerdiğini gösterdi.
Veri çıkarımının tanımı zaten "makalenin raporladığı sayıyı tabloya geçirmek".

**Girdi:** aynı makalenin düz metni (tablolar metin olarak dahil).

⚠️ **Dürüst sınır:** JATS'tan türetilmiş temiz metin, PDF'ten çıkarıma göre **kolay** bir
ortam. Ölçeceğimiz hata oranı bu yüzden bir **alt sınır**. Bu zayıflık değil, savunulabilir
bir çerçeve: *en kolay ortamda bile hata karışımı şöyle görünüyor.* Bütçe elverirse ikinci
girdi kolu (PDF) eklenir.

**Akış:**
1. ~~`probe_corpus.py` / `probe_binding.py`~~ — v1/v2 elendi (yukarıdaki tablo). `probe_rct_direct.py`
   v3'ü doğruladı: %80 verim, RCT başına 66,6 hücre. ✅
2. `build_corpus.py` + `fetch_more.py` + `parse_tables.py` + `rebuild_gold.py` — **TAMAM** ✅

### Korpus (19.10.2026)

| | |
|---|---|
| indirilen açık erişim RCT (XML anlık görüntü) | **220** |
| ayrıştırılabilir kol-tablosu olan deneme | **122** |
| altın standart hücre | **4.450** (baseline 2.502 · diğer 1.212 · sonuç 736) |
| tablo | **223**, hepsi ≥2 kollu |
| otomatik denetim | **%100 temiz, 0 yinelenen anahtar** |

Karşılaştırma: yayımlanmış benchmark'lar 58 RCT (arXiv 2507.15152) ve 105 deneme (BMC MRM).

### Ayrıştırıcı iki kez reddedildi, ölçülerek düzeltildi

| Sürüm | Denetim sonucu | Kök neden |
|---|---|---|
| v1 | **RED** — %23 hücre yinelenen (satır,kol); "p value" ve "Total" kol sanılmış | başlık satırı tahminle seçiliyordu |
| v2 | kısmen — 1.636 hücre ama 415 tablonun sadece 85'i tutuldu | **colspan yok sayılıyordu**; tanılama: 415 tablonun HEPSİNDE başlıkta colspan var, 412'sinde `<thead>` var, başlık 1-3 satır |
| **v3** | **GEÇTİ** — %100 temiz, 0 yinelenen, 223 tablo | `<thead>` + colspan/rowspan ızgaraya açılıyor, çok satırlı başlıklar birleştiriliyor, **yerleşim B** (kollar satırda) tespit edilip dışlanıyor |

Uçtan uca gözle doğrulama 2 tabloda yapıldı: çok satırlı colspan başlık doğru çözülüyor,
toplam ve istatistik sütunları doğru dışlanıyor, değerler birebir eşleşiyor.

⚠️ `outcome` etiketi muhafazakâr (başlık anahtar kelimesine dayalı): 736 hücre / 31 deneme.
`other` kovasındaki 1.212 hücrenin bir kısmı da gerçekte sonuç tablosu. Çözümlemede hem
tümü hem sonuç alt kümesi ayrı raporlanacak.
3. `run_extraction.py` — sabit promptla gerçek LLM çağrısı; her hücre için değer + model
   "bilmiyorum" diyebilsin (**çekimserlik kolu**: aynı korpus hem "guess" hem "abstain"
   promptuyla koşulur — makalenin tezi tam burada ölçülür).
4. `classify_errors.py` — her uyuşmazlığı mevcut 7 mekanizmaya ata
   (transcription / sd_as_se / arm_swap / directional / confirmatory / missing_mcar /
   missing_mnar) + "other". Çıktı: **ölçülmüş mekanizma karışımı ve oranı**.
5. `propagate.py` — ölçülen karışımı mevcut `sim_core.py` / `audit_design.py` makinesine
   ver → gerçek profil altında bias, I², kapsama, Egger ve **denetim boyutu**.

## Faz A'nın bilinen engeli

Adım 3 **API anahtarı** istiyor. Planlanan ölçek: **~50-100 tam metin × 2 prompt
kolu**. Adım 1-2 ve 4-5'in altyapısı anahtarsız hazırlanır.  […]

## Hedef dergi — ölçüm bittikten SONRA karar

Şu hâliyle hiçbir dergiye gönderilmeyecek.  […]

*(Bu bölümün kalanı ve onu izleyen bölüm, dergi seçimine ilişkin olduğu için bu açık
sürümden çıkarılmıştır.)*
