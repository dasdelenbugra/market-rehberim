<p align="center">
  <img src="store/out/feature-graphic.png" width="820"
       alt="Market Rehberim: Yerli Muz 1 Kg için BİM, A101 ve Migros raf etiketleri yan yana; BİM'de EN UCUZ">
</p>

# Market Rehberim

[![testler](https://github.com/dasdelenbugra/market-rehberim/actions/workflows/tests.yml/badge.svg)](https://github.com/dasdelenbugra/market-rehberim/actions/workflows/tests.yml)
[![android](https://github.com/dasdelenbugra/market-rehberim/actions/workflows/android.yml/badge.svg)](https://github.com/dasdelenbugra/market-rehberim/actions/workflows/android.yml)
[![alaka ölçümü](https://github.com/dasdelenbugra/market-rehberim/actions/workflows/relevance.yml/badge.svg)](https://github.com/dasdelenbugra/market-rehberim/actions/workflows/relevance.yml)

Aynı ürünü yedi zincir markette (A101, BİM, CarrefourSA, Hakmar, Migros, Tarım
Kredi, ŞOK) **ve** şehrindeki yerel marketlerde karşılaştıran Android uygulaması.
En ucuzu bulur, alışveriş listesini marketler arasında en ucuza böler. Zincir
fiyatları 81 ilde sorgulanır; yerel market kapsamı şehre göre değişir.

**[Tanıtım sayfası](https://dasdelenbugra.github.io/market-rehberim/)** ·
**[Gizlilik politikası](https://dasdelenbugra.github.io/market-rehberim/gizlilik.html)** ·
[Mağaza görselleri](store/)

> **In English:** an Android app (Kotlin, MVVM, Hilt, Room, ML Kit) with a Flask
> backend that compares grocery prices across seven Turkish chains and local
> markets. Chain prices come from the public dataset published by TÜBİTAK BİLGEM;
> local prices are crowd-sourced from shelf-label photos read on the device.
> Search ranking is built and guarded by a live evaluation set (33 queries,
> 64 expectations).

<p align="center">
  <img src="store/out/phone-1-search.png" width="200" alt="Arama: muz yazınca muz gelir, muzlu süt ayrı bölüme düşer">
  <img src="store/out/phone-2-detail.png" width="200" alt="Ürün detayı: aynı ürünün yedi marketteki fiyatı">
  <img src="store/out/phone-3-basket.png" width="200" alt="Sepet: her ürün en ucuz markette">
  <img src="store/out/phone-4-home.png" width="200" alt="Anasayfa: şehirdeki zincir ve yerel marketler">
</p>

Akakçe ya da Cimri'den farkı: **şehir odaklı** (yerel marketler dahil), **sepet
optimizasyonu**, **topluluk katkılı yerel fiyat** ve **kamerayla ürün/barkod
tanıma**.

---

## Özellikler

| Özellik | Açıklama |
|---------|----------|
| **Birleşik arama** | Tek aramada zincir ve yerel marketler; "EN UCUZ" rozeti |
| **Alaka sıralaması** | "muz" muzu getirir; muzlu gofret ve muzlu süt ayrı bölüme düşer |
| **Eş anlamlı sözlüğü** | "çöp poşeti" → "çöp torbası"; ölçümle kurulur, kullanımla beslenir |
| **Yazım önerisi** | Boş sonuçta "Bunu mu demek istediniz: çikolata" |
| **Birim fiyat** | ₺/kg, ₺/L: 350 gramlık paket ucuz görünüp 1 kiloyu yenmesin |
| **Barkod tarama** | Kamera → barkod → Open Food Facts → şehirdeki fiyatlar |
| **Kamerayla tanıma** | Ürün fotoğrafı → ML Kit nesne tanıma → Türkçe otomatik arama |
| **Sepet optimizasyonu** | Liste → her marketin toplamı **ve** ürün bazında en ucuz dağıtım |
| **Topluluk fiyatı (OCR)** | Raf etiketi fotoğrafı → ML Kit metin tanıma → fiyat bildirimi |
| **Son güncelleme** | Fiyatın ne kadar taze olduğu açıkça yazılır; "anlık" vaadi verilmez |
| **Şehir seçimi** | 81 ilin koordinatı; yerel market listesi 16 şehirde dolu |
| **Favoriler ve geçmiş** | Room ile cihazda kalıcı; anasayfada gösterim |
| **Fiyat geçmişi** | Kütüphanesiz, kendi çizgi grafiği (`LineChartView`) |
| **Fiyat düşüşü bildirimi** | WorkManager ile günlük takip; favori ucuzlayınca bildirim |

---

## Mimari

```
┌──────────────────────────────┐        HTTP/JSON         ┌────────────────────────────┐
│      Android (MVVM)          │  ────────────────────▶   │      Flask Backend         │
│                              │  /products/<şehir>/<ür>  │                            │
│  Fragment → ViewModel        │  /search/<şehir>/<ürün>  │  Route → Service           │
│    → Repository → Retrofit   │  /barcode/<şehir>/<kod>  │    ├─ marketfiyati.org.tr  │
│    → Room (favori/geçmiş)    │  /basket/optimize        │    │   (ulusal, resmî veri) │
│  Hilt · Coroutines/Flow      │  POST /prices (OCR)      │    ├─ Open Food Facts      │
│                              │  /history/<market>/<ür>  │    │   (barkod → ürün)     │
│                              │  ◀────────────────────   │    └─ SQLite (topluluk)    │
└──────────────────────────────┘                          └────────────────────────────┘
```

`/products` gruplanmış sonucu döndürür (arama ekranı), `/search` düz listeyi
(ürün detayı ve sepet optimizasyonu). İkisi ayrı durur, çünkü gruplama `/search`
sözleşmesini bozmadan eklenmeliydi.

Gövde şeması sabit tutulur, yan bilgiler **yanıt başlığıyla** taşınır:
`X-Data-Updated` (fiyatların tazeliği) ve `X-Search-Suggestion` (yazım önerisi).
Böylece tüketicisi olmayan bir alan istemci sözleşmesini genişletmez.

> **Zincir fiyatları nereden geliyor?** Zincir marketlerin Perakende Yönetmeliği
> gereği bildirdiği ve TÜBİTAK BİLGEM'in kamuya açtığı veriden. Market sitelerini
> doğrudan kazımak kapatıldı; gerekçe ve alternatif kaynaklar:
> [`flask_backend/docs/VERI_KAYNAGI.md`](flask_backend/docs/VERI_KAYNAGI.md)

### Android katmanları

| Katman | Sorumluluk | Örnek |
|--------|------------|-------|
| **UI** | Görünüm, durum gözlemleme | `SearchFragment`, `ProductDetailFragment`, `BasketFragment`, `CrowdsourceFragment` |
| **ViewModel** | UI durumu, iş akışı | `SearchViewModel`, `BasketViewModel`, `HomeViewModel` |
| **Repository** | Uzak ve yerel veri | `ItemRepository`, `FavoritesRepository`, `SearchHistoryRepository` |
| **Remote / Local** | Retrofit API / Room | `ItemRemoteSource` / `AppDatabase`, DAO'lar |
| **Sunum mantığı** | Filtre, sıralama, bölümleme | `ResultShaper` (Android bağımlılığı yok, doğrudan test edilir) |
| **DI** | Hilt modülleri | `AppModule`, `DatabaseModule` |

---

## Arama kalitesi

Projenin en çok uğraşılan kısmı. Başlangıçtaki somut şikâyet: **"muz" araması
muzu, muzlu sütü ve muzlu gofreti tek listede karıştırıyor, "EN UCUZ" rozeti
8 ₺'lik gofrete gidiyordu.** Kullanıcının aradığı ürünle rozeti alan ürün
farklıysa uygulamanın tek vaadi çürür.

Zincir dört halkadan oluşuyor; her biri farklı bir başarısızlığı karşılıyor:

| Sorun | Çözüm | Nerede |
|-------|-------|--------|
| Kelime katalogda yok | Eş anlamlı çevirisi | [`synonyms.py`](flask_backend/app/synonyms.py) |
| Kelime yanlış yazılmış | Öneri (yalnız boş sonuçta) | [`suggest.py`](flask_backend/app/suggest.py) |
| Sonuçlar alakasız | Kategori tohumlamalı sıralama | [`products.py`](flask_backend/app/products.py) |
| Hiçbiri tutmadı | Sonuçsuz arama kaydı → yeni aday | [`tools/search_gaps.py`](flask_backend/tools/search_gaps.py) |

**Alaka sıralaması** iki sinyali birleştirir, çünkü ikisi de tek başına
yetmiyor. *Ad sezgisi*: Türkçe tamlamalarda baş isim sonda durur. "Yerli Muz"
muzdur, "Muz Aromalı Süt" süttür. Ama "Hero Baby Elma Muz" da sonu "muz" olan
kısa bir ad, oysa bebek maması. *Kaynak kategorisi*: tek başına bu da yetmiyor,
çünkü "muz" sonuçlarında en kalabalık kategoriler Süt ve Bebek Mamaları; Meyve
yalnız iki üründe. Çoğunluğa bakmak yanlış cevap verir.

Birleşimi çalışıyor: ad sezgisi **tohum** olur (baş ismi sorgu olan adaylardan
en kısa adlısı: "Yerli Muz" → *Meyve*), kategori **genelleştirir** (ana liste
o kategoriden oluşur). Böylece bebek maması elenir, ad sezgisinin kaçırdığı
ürünler ("Yumurta M Boy 30 Adet") geri kazanılır.

**Her adım ölçülerek eklendi**, tahminle değil. Ölçüm aracı depoda:

```powershell
cd flask_backend; python tools/check_relevance.py     # 33 sorgu, 64 beklenti
```

Ölçüm bazı planları da iptal etti: kaynağın diakritiksiz yazımı zaten kusursuz
karşıladığı (`sut` = `süt`, birebir 494 sonuç) ve yazım hatalarının çoğunu
yakaladığı (12 hatanın 11'i) ölçülünce, yazılacak düzeltme kodunun büyük kısmı
gereksiz çıktı.

**Susmak konuşmaktan iyidir.** Markette gerçekten bulunmayan ürünlere (pırasa,
süpürge, naftalin) bilerek öneri üretilmez. Yanlış öneri, öneri vermemekten
kötüdür: "pırasa" arayanı "pirinç"e yollamak kullanıcıyı istemediği ürüne
götürür.

---

## Öne çıkan teknik detaylar

- **Sunucu tarafında birleşik arama:** `/search/<şehir>/<ürün>` resmî kaynaktaki
  zincir fiyatlarını ve yerel topluluk fiyatlarını tek yanıtta toplar; istemci sadeleşir.
- **Sepet optimizasyonu:** hem tek markette sepet toplamı hem ürün bazında en ucuz dağıtım.
  Her kalem doğru ürünle karşılaştırılır: ürün detayından eklenen kalem her markette
  yalnız kendisiyle, serbest yazılan terim ("süt") arama ekranının ana listesiyle
  eşleşir; ilgili ürüne (muzlu süt) hiç düşülmez. Uygun ürün yoksa kalem "bulunamadı"
  olur. Yanıt fiyatlanan ürünün adını da taşır, uygulama onu satırda gösterir.
- **Cihaz üstünde yapay zekâ:** ML Kit görüntü etiketleme (nesne) ve metin tanıma (OCR);
  fotoğraflar cihazdan çıkmaz. Kamera izni de yoktur: telefonun kamera uygulaması açılır.
- **Kütüphanesiz grafik:** temaya uyumlu, kendi `LineChartView` bileşeni (Canvas); ek bağımlılık yok.
- **Arka planda fiyat takibi:** `PriceWatchWorker` (Hilt destekli `CoroutineWorker`) günde
  bir kez favorileri yeniden arar; kayıtlı fiyatın altına inen ürün için bildirim
  gönderip referans fiyatı tazeler (aynı düşüş her gün tekrar bildirilmez).
  Bildirim izni açılışta değil, ilk favori eklenirken istenir.
- **Sunucu tarafında önbellek:** zincir sonuçları süreç içi TTL önbelleğinde tutulur
  (varsayılan 6 saat; kaynak zaten günlük tazeleniyor, daha sık sormak yeni veri
  getirmez). Anahtar şehri içerir, çünkü kaynak şube bazlı fiyat döndürür.
  Topluluk fiyatları önbelleğe alınmaz: kullanıcı gönderdiği fiyatı anında görmeli.
- **Yaşam döngüsüne duyarlı akış:** `repeatOnLifecycle(STARTED)`; `ListAdapter` ve `DiffUtil`.
- **Yayına hazır:** R8 kod ve kaynak küçültme, ağ güvenliği yapılandırması,
  yapılandırılabilir backend adresi (`BuildConfig.BASE_URL`), imzalama yapılandırması.
- **Uydurma fiyat yok:** backend gerçek kaynakla (`USE_MOCK=false`) ya da örnek veriyle
  çalışır, ama boş sonuçta örnek veriye düşmek **kapatıldı**. Uydurma bir fiyatın gerçekmiş
  gibi görünmesi boş ekrandan çok daha zararlı; örnek veri yalnız bilerek açılır.
- **Türkçe metin tuzakları tek yerde:** `str.lower()` Türkçede güvenilir değil:
  `"İSTANBUL".lower()` birleşik karakter üretir ve `"istanbul"` anahtarıyla eşleşmez.
  Karşılaştırma için `fold()`, gösterim için `lower_tr()` (`app/text.py`).

---

## Çalıştırma

### Android

Android Studio → **Run** (ya da `./gradlew installDebug`). Uygulama varsayılan olarak
canlı backend'e bağlanır (`https://market-rehberim-backend.onrender.com/`). Sunucu
ücretsiz planda uykuya geçtiği için ilk istek yarım dakika kadar sürebilir.

Yerel backend ile çalışmak için `local.properties` dosyasına:

```properties
backend.baseUrl=http://10.0.2.2:5454/      # emülatör → bu bilgisayar
# backend.baseUrl=http://192.168.1.x:5454/ # fiziksel cihaz (aynı Wi-Fi)
```

Şifresiz (http) adresler `network_security_config.xml`'e de eklenmelidir.

### Backend

```powershell
cd flask_backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # USE_MOCK=false: gerçek fiyatlar (ağ gerekir)
python app.py                 # http://0.0.0.0:5454
```

`USE_MOCK=true` örnek veriyle çalıştırır (ağ gerektirmez, geliştirme için).
Kaynağın beklenen alanları döndürdüğünü doğrulamak için
`python tools/check_marketfiyati.py süt --city istanbul`.
Ayrıntı: [`flask_backend/README.md`](flask_backend/README.md)

---

## Teknoloji

**Android:** Kotlin · MVVM · Hilt · Coroutines ve Flow · Room · Retrofit + Gson · Glide ·
ML Kit (görüntü etiketleme + metin tanıma) · WorkManager · Jetpack Navigation · Material 3 ·
Splash Screen API

**Backend:** Python · Flask · Flask-CORS · requests · SQLite · pytest · Docker · Render ·
marketfiyati.org.tr (zincir fiyatları) · Open Food Facts (barkod → ürün)

**Site ve görseller:** düz HTML/CSS · Python (Markdown → HTML, Pillow) · başsız Chromium

---

## Testler

```powershell
cd flask_backend; pytest -q          # backend: 167 test
./gradlew testDebugUnitTest          # Android birim: 43 test
python -m unittest discover -s site  # tanıtım sitesi derlemesi
```

### Canlı ölçüm

Birim testler ayrıştırıcıyı sabit veriyle doğrular, asıl soruyu cevaplamaz:
*gerçek katalogda doğru ürünler ana listeye çıkıyor mu?* Onun için ayrı araçlar
var. Ağa çıktıkları için birim testlerden ayrı dururlar:

```powershell
cd flask_backend
python tools/check_relevance.py    # 33 sorgu, 64 beklenti: sıralama ölçümü
python tools/search_gaps.py        # sonuçsuz aramalar: eş anlamlı adayları
python tools/check_marketfiyati.py süt --city istanbul   # kaynak şeması
```

### CI

| Workflow | Ne zaman | Neden |
|----------|----------|-------|
| [`tests.yml`](.github/workflows/tests.yml) | Her push ve PR | Backend; hızlı, ağ istemez (Python 3.12 üretim sürümü ve 3.13) |
| [`android.yml`](.github/workflows/android.yml) | Android dosyaları değişince | Gradle dakikalar sürüyor; backend değişiminde çalışmasın |
| [`relevance.yml`](.github/workflows/relevance.yml) | Haftalık ve elle | *"Kaynak değişti mi?"* sorusunu izler |
| [`pages.yml`](.github/workflows/pages.yml) | `site/` ya da `PRIVACY.md` değişince | Tanıtım sitesini ve gizlilik sayfasını yayımlar |

Alaka ölçümü bilerek her push'ta çalışmıyor: canlı kaynağa istek atıyor, kod
sağlamken kaynak takıldığında kırmızı yanardı. Sık sık haksız yere kırmızı yanan
bir CI'a insan bakmayı bırakır, o da CI'ı olmamış hâle getirir.

Android birim testleri Android bağımlılığı olmayan saf mantığı hedefler:
`ResultShaper` (filtre ve sıralama), `PriceParser` (OCR'dan fiyat ayıklama),
`LabelTranslator` (etiket çevirisi), `BasketLineLabel` (sepet satırı), `BasketStore`, `Item`. Yerele duyarlı
davranışlar Türkçe yerel ayarıyla da doğrulanır: `"I".lowercase()` Türkçede
`"ı"` ürettiği ve `"%.2f"` virgüllü ondalık verdiği için bunlar teoride değil
pratikte kırılan yerlerdi.

---

## Tanıtım sitesi ve mağaza görselleri

**Site** ([`site/`](site/)) düz HTML ve CSS; çerçeve ya da derleme aracı yok.
Tek derleme adımı gizlilik sayfasını [`PRIVACY.md`](PRIVACY.md)'den üretmek:
Play Console'a verilen gizlilik adresi bu sayfa olduğu için metnin tek kaynağı
depodaki dosya, sayfa her yayında yeniden üretilir. Yazı tipleri siteyle birlikte
barındırılır; üçüncü taraf sunucuya istek gitmez.

```powershell
pip install -r site/requirements.txt
python site/build.py                  # _site/ klasörüne derler
python -m http.server -d _site 8000   # önizleme: http://localhost:8000
```

**Mağaza görselleri** ([`store/`](store/)) elle çizilmiş değil, HTML kaynaklarından
üretilir. Raf etiketi, raf ve fiş bileşenleri siteyle ortaktır
(`site/assets/css/labels.css`), etiketlerdeki rakamlar da aynı ekran görüntüsündeki
gerçek değerlerdir. Ayrıntı: [`store/README.md`](store/README.md)

```powershell
pip install -r store/requirements.txt
python store/render.py                # Edge, Chrome ya da Chromium gerekir
```

---

## Yayın (Play Store)

- [`RELEASE.md`](RELEASE.md): imzalama, AAB üretimi, Play Console adımları
- [`STORE_LISTING.md`](STORE_LISTING.md): mağaza metinleri ve veri güvenliği formu
- [`store/out/`](store/out/): ikon, öne çıkan grafik, ekran görüntüleri
- Gizlilik politikası: [`PRIVACY.md`](PRIVACY.md), yayında
  [gizlilik.html](https://dasdelenbugra.github.io/market-rehberim/gizlilik.html)
- Backend bulut kurulumu: [`flask_backend/README.md`](flask_backend/README.md) → Render

```bash
./gradlew bundleRelease   # app/build/outputs/bundle/release/app-release.aab
```

---

## Proje yapısı

```
market-rehberim/
├── app/                          # Android uygulaması
│   └── src/main/java/com/marketrehberim/
│       ├── data/
│       │   ├── model/            # Item (Parcelable)
│       │   ├── remote/           # ItemRemoteSource ve DTO'lar
│       │   ├── local/            # Room (DB, DAO, entity), CityStore
│       │   ├── location/         # CityLocator (isteğe bağlı, yalnız il)
│       │   └── repository/       # Item, Favorites, SearchHistory, Savings
│       ├── di/                   # Hilt (AppModule, DatabaseModule)
│       ├── work/                 # PriceWatchWorker (günlük fiyat takibi)
│       ├── notification/         # PriceAlerts (bildirim kanalı ve gönderim)
│       └── ui/
│           ├── view/             # home, search, detail, basket, crowdsource, main
│           ├── viewmodel/        # Search, Home, Basket, ProductDetail, Crowdsource
│           ├── adapter/          # sonuç, favori, sepet listeleri
│           └── widget/           # LineChartView (kendi grafiği)
├── flask_backend/
│   ├── app/
│   │   ├── routes.py             # HTTP uçları
│   │   ├── services.py           # arama toplama, sepet, geçmiş
│   │   ├── products.py           # gruplama ve alaka sıralaması
│   │   ├── synonyms.py           # kullanıcı terimi → katalog terimi
│   │   ├── suggest.py            # "bunu mu demek istediniz"
│   │   ├── units.py              # birim fiyat (₺/kg, ₺/L)
│   │   ├── text.py               # Türkçe normalizasyon (fold / lower_tr)
│   │   ├── db.py                 # SQLite: topluluk fiyatları, geçmiş, arama boşlukları
│   │   └── sources/              # marketfiyati.org.tr, Open Food Facts
│   ├── tools/                    # canlı ölçüm araçları (ağa çıkar)
│   ├── tests/                    # 167 test (ağa çıkmaz)
│   └── docs/VERI_KAYNAGI.md      # veri kaynağı ve hukuki gerekçe
├── site/                         # tanıtım sitesi (GitHub Pages)
├── store/                        # Play Store görselleri ve üretim betiği
├── .github/workflows/            # CI: tests · android · relevance · pages
├── RELEASE.md · PRIVACY.md · STORE_LISTING.md
└── README.md
```

---

## Yol haritası

- [x] Fiyat düşüşü bildirimleri (WorkManager)
- [x] Backend'de yanıt önbelleği
- [x] ViewModel ve saf mantık birim testleri
- [x] Zincir fiyatlarının hukuken güvenli, resmî kaynağa taşınması
- [x] Ürün kartında "son güncelleme" bilgisi (`X-Data-Updated`)
- [x] Alaka sıralaması: "muz" araması muzu getirsin
- [x] Eş anlamlı sözlüğü ve yazım önerisi
- [x] Sürekli entegrasyon (backend · Android · haftalık canlı ölçüm)
- [x] Barkod tarama (Open Food Facts)
- [x] 81 il şehir seçimi (zincir sorgusu; yerel market listesi 16 şehir)
- [x] Tanıtım sitesi, gizlilik sayfası ve mağaza görselleri
- [x] Sepet eşleştirmesine alaka filtresi: sepet eskiden her markette adı benzeyen en
      ucuz satırı seçiyordu ("Limon 1 Kg" → 10 TL'lik limonlu dondurma)
- [ ] **Serbest terimde paket boyu:** sepete "süt" yazılınca en ucuz süt paketi
      (200 ml) seçilebiliyor. Paket fiyatıyla mı birim fiyatla mı seçileceği bir ürün
      kararı; şimdilik seçilen ürün satırda yazıyor, detaydan eklenen ürün kesin eşleşiyor.
- [ ] **Katalog kayması:** haftalık ölçümde 64 beklentinin 7'si Eylül 2026'dan beri
      tutmuyor (kaynaktan kalkan ürünler; "domates" sorgusunda taze domatesin
      yerini salçanın alması).
- [ ] Kalıcı veritabanı (PostgreSQL): Render'ın diski kalıcı olmadığı için
      topluluk fiyatları yeniden kurulumda siliniyor
- [ ] Eş anlamlı sözlüğünü gerçek kullanım verisiyle beslemek
      (`tools/search_gaps.py` topluyor, yeterli veri birikmesi bekleniyor)
- [ ] Şehir merkezi yerine en yakın şubeyle sorgu
- [ ] Enstrümantasyon (UI) testleri: emülatörlü CI gerektiriyor
- [ ] Çok kelimeli sorgularda yazım önerisi (hangi kelimenin hatalı olduğu
      belirsiz; ölçülmeden eklenmeyecek)

---

## Veri ve marka notu

Zincir market fiyatları, marketlerin mevzuat gereği bildirdiği ve TÜBİTAK BİLGEM
tarafından kamuya açılan veriden alınır; market siteleri doğrudan kazınmaz.
Kaynaklar ve sorumlu kullanım kuralları:
[`flask_backend/docs/VERI_KAYNAGI.md`](flask_backend/docs/VERI_KAYNAGI.md)

Market adları ve logoları ilgili şirketlerin tescilli markalarıdır; bu uygulama
onlarla bağlantılı değildir. Sitedeki yazı tipleri (Barlow, Courier Prime) SIL Open
Font License ile dağıtılır; lisans metinleri `site/assets/fonts/` altında.
