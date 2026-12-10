# Play Store Mağaza Metinleri — Market Rehberim

## Uygulama adı
Market Rehberim — Fiyat Karşılaştır

## Kısa açıklama (max 80 karakter)
Ürünü kamerayla tara, marketler arası en ucuz fiyatı bul, sepetini optimize et.

## Tam açıklama
**Market Rehberim ile alışverişte cebinizde kalsın!**

Aynı ürünü yedi ulusal zincirde (A101, BİM, CarrefourSA, Hakmar, Migros,
Tarım Kredi, ŞOK) ve şehrinizdeki yerel marketlerde karşılaştırın; en ucuzunu
saniyeler içinde bulun. Her zincir her ilde bulunmaz — size şubesi olan
marketlerin fiyatları gösterilir.

🔍 **Akıllı arama**
Ürün adını yazın; tüm marketlerdeki fiyatlar tek listede, ucuzdan pahalıya sıralanır.
"EN UCUZ" rozetiyle en iyi fiyatı anında görün. Markete göre filtreleyin, fiyata
veya isme göre sıralayın.

📸 **Kamera ile tanıma**
Ürünün fotoğrafını çekin; yapay zekâ nesneyi tanısın ve otomatik arasın.

🛒 **Sepet optimizasyonu**
Alışveriş listenizi girin; hangi markette toplam kaç para tuttuğunu görün, her ürünü
en ucuz aldığınız "optimal dağıtım" ile en fazla tasarrufu yakalayın.

🏙️ **Yerel marketler (topluluk katkısıyla)**
Akakçe/Cimri'nin göremediği şehrinizdeki yerel marketleri de karşılaştırın. Web sitesi
olmayan marketlerin fiyatlarını topluluk paylaşır: raf etiketini fotoğraflayın,
fiyat otomatik okunup eklensin.

Bu fiyatlar kullanıcı katkısıyla oluşur: yerel market kapsamı şehre göre değişir ve
henüz kimsenin fiyat bildirmediği bir markette sonuç çıkmayabilir. Siz bildirdikçe
şehrinizin kapsamı büyür. Zincir market fiyatları ise resmî kaynaktan gelir ve
günlük tazelenir.

📉 **Fiyat geçmişi & favoriler**
Ürünlerin fiyat değişimini grafikle takip edin, favorilerinizi kaydedin.

Her fiyatın yanında son güncelleme zamanı yazar — "anlık fiyat" vaat etmiyoruz,
verinin ne kadar taze olduğunu dürüstçe gösteriyoruz. Markette gördüğünüz etiket
her zaman esastır.

Reklam yok, üyelik yok, gizli veri toplama yok. Sadece tasarruf.

## Kategori
Alışveriş

## Etiketler
fiyat karşılaştırma, market, alışveriş, indirim, tasarruf, bütçe

## Grafik varlıklar

Hepsi [`store/out/`](store/out/) altında, Play Console'un istediği biçimde.
Kaynakları ve yeniden üretme adımı: [`store/README.md`](store/README.md).

| Varlık | Dosya | Biçim |
|--------|-------|-------|
| Uygulama ikonu | `icon-512.png` | 512×512, 32 bit PNG (alfalı) |
| Öne çıkan grafik | `feature-graphic.png` | 1024×500, 24 bit PNG (alfasız) |
| Telefon ekran görüntüleri | `phone-1-search.png` … `phone-4-home.png` | 1080×1920 (9:16), 24 bit PNG |

Ekran görüntüsü sırası bilinçli: mağaza listesinde ilk görseller öne çıktığı
için en güçlü vaat (arama) en başta.

## Gizlilik politikası URL'si
https://dasdelenbugra.github.io/market-rehberim/gizlilik.html

Sayfa `PRIVACY.md`'den üretilir (`site/build.py`) ve `PRIVACY.md` her
değiştiğinde yeniden yayımlanır; Play Console'a verilen metin depodakiyle
ayrışmaz.

## İçerik derecelendirmesi
Herkes. Hesap yok; kullanıcı üretimi içerik yalnızca bildirilen fiyatlardan ibaret.

## Veri güvenliği formu (Play Console) için özet

Uygulamanın kodda doğrulanmış davranışı aşağıda. Formdaki tanımlar ayrıntılı
olduğu için son kontrolü Play Console'un kendi açıklamalarıyla yapın.

- **Yaklaşık konum:** İsteğe bağlı (`ACCESS_COARSE_LOCATION`). Konum cihazda il
  adına çevrilir; sunucuya koordinat değil, aramalarda yalnız il adı gider ve
  saklanmaz. İzin verilmezse il listeden seçilir. Arka planda konum yok.
- **Uygulama içi arama:** Aranan ürün adı sonuç getirmek için sunucuya gider.
  Hiç sonuç vermeyen terimler, kimlikle ilişkilendirilmeden yalnız terim ve
  sayaç olarak tutulur (katalog boşluklarını görmek için).
- **Diğer kullanıcı içeriği:** Fiyat bildirimi (il, market, ürün adı, fiyat)
  isteğe bağlıdır ve herkese açık fiyat listesine eklenir.
- **Fotoğraflar:** Toplanmaz. Kamera izni yok; fotoğraf telefonun kamera
  uygulamasıyla çekilir, ML Kit ile cihazda işlenir, yüklenmez.
- **Hesap, ad, e-posta, reklam kimliği, analitik:** Yok.
- **Aktarım sırasında şifreleme:** Evet (backend HTTPS).
- **IP adresi:** Fiyat bildiriminde kötüye kullanımı sınırlamak için yalnızca
  sunucu belleğinde tutulur, veritabanına yazılmaz.
