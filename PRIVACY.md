# Gizlilik Politikası — Market Rehberim

**Son güncelleme:** 10 Aralık 2026

Market Rehberim ("uygulama"), market fiyatlarını karşılaştırmanıza ve topluluk
katkısıyla yerel fiyat bilgisi paylaşmanıza yardımcı olur. Bu sayfa, uygulamanın
hangi veriyi neden kullandığını ve nereye gönderdiğini açıklar.

## Kısaca

- Hesap, ad, telefon numarası veya e-posta istenmez.
- Reklam, analitik veya izleme kütüphanesi yoktur.
- Konum izni isteğe bağlıdır ve yalnızca şehrinizi seçmek için kullanılır.
- Çektiğiniz fotoğraflar telefonunuzda işlenir, hiçbir sunucuya gönderilmez.

## Sunucuya gönderilenler

Fiyatları bulmak için aşağıdaki bilgiler Market Rehberim sunucusuna gönderilir.
Bu istekler bir hesapla veya kimlik bilgisiyle ilişkilendirilmez.

- **Arama ve sepet:** Aradığınız ürün adı, seçtiğiniz şehir ve sepet
  optimizasyonu için girdiğiniz ürün listesi. Hiç sonuç vermeyen aramaların
  yalnızca terimi ve kaç kez arandığı, katalogdaki eksikleri görmek için
  sayılır; kimin, nereden ya da hangi şehirde aradığı kaydedilmez.
- **Barkod:** Taradığınız barkod numarası. Ürünü tanımak için sunucu bu numarayı
  [Open Food Facts](https://world.openfoodfacts.org) veritabanına sorar.
- **Fiyat bildirimi:** Raf etiketinden bir fiyat bildirdiğinizde şehir, market adı,
  ürün adı ve fiyat. Bu bilgiler herkesin görebileceği fiyat listesine eklenir.
  Aynı yerden kısa sürede çok sayıda bildirim yapılmasını önlemek için IP adresiniz
  yalnızca sunucunun belleğinde tutulur; veritabanına yazılmaz ve sunucu yeniden
  başladığında silinir.
- **Fiyat düşüşü takibi:** Favorilerinize eklediğiniz ürünlerin fiyatı, düşüşleri
  size bildirebilmek için günde bir kez sunucudan sorgulanır. Bu sorgu da yalnızca
  ürün adını ve şehri içerir.

## Telefonunuzda kalanlar

- **Fotoğraflar:** Uygulamanın kamera izni yoktur. "Kamera ile tara" veya "Raf
  etiketini çek" dediğinizde telefonunuzun kamera uygulaması açılır; çektiğiniz
  fotoğraf uygulamanın geçici klasöründe tutulur ve Google ML Kit ile **cihazda**
  işlenir (nesne ve metin tanıma). Fotoğraf hiçbir sunucuya yüklenmez.
- **Favoriler, arama geçmişi ve sepet:** Yalnızca cihazınızdaki yerel veritabanında
  saklanır ve uygulamayı kaldırdığınızda silinir.

## Konum (isteğe bağlı)

Şehrinizi otomatik seçebilmek için uygulama **yaklaşık konum** izni ister. İzin
vermezseniz şehrinizi listeden seçersiniz; uygulamanın bütün özellikleri yine çalışır.

İzin verdiğinizde konumunuz yalnızca şehir seçilirken bir kez alınır ve Android'in
konum ve adres çözümleme hizmetleriyle (Google Play hizmetleri) il adına çevrilir.
Koordinatlarınız Market Rehberim sunucusuna gönderilmez ve saklanmaz; sunucuya
yalnızca aramalarda kullanılan il adı gider. Arka planda konum erişimi yoktur.

## Bildirimler

Bildirim izni yalnızca favori bir ürünün fiyatı düştüğünde size haber vermek için
kullanılır. İzni vermezseniz bildirim gönderilmez; diğer özellikler çalışmaya devam eder.

## Üçüncü taraflar

- **Google ML Kit:** Görüntü ve metin tanıma cihaz üzerinde çalışır.
- **Google Play hizmetleri:** Yalnızca konum izni verdiyseniz, konumu il adına
  çevirmek için kullanılır.
- **Fiyat ve görsel kaynağı:** Zincir market fiyatları TÜBİTAK BİLGEM'in kamuya
  açtığı [marketfiyati.org.tr](https://marketfiyati.org.tr) verisinden gelir. Ürün
  görselleri bu kaynağın adreslerinden doğrudan yüklendiği için, görselin bulunduğu
  sunucu isteği yapan cihazın IP adresini görebilir.
- **Barındırma:** Sunucu [Render](https://render.com) üzerinde çalışır. Render,
  standart erişim kayıtlarında IP adreslerini kendi politikasına göre tutabilir.

## Çocukların gizliliği

Uygulama çocuklara yönelik değildir ve bilerek çocuklardan veri toplamaz.

## Değişiklikler

Bu politika güncellenebilir; değişiklikler bu sayfada, tarihiyle birlikte yayımlanır.

## İletişim

Sorularınız için: dasdelenbugra938@gmail.com
