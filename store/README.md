# Mağaza görselleri

Play Store için ikon, öne çıkan grafik ve ekran görüntüleri. Görseller elle
çizilmez; `src/` altındaki HTML/SVG kaynaklarından `render.py` ile üretilir.
Bir metin ya da fiyat değişince kaynak düzenlenir, betik yeniden çalıştırılır.

```powershell
pip install -r store/requirements.txt
python store/render.py        # Edge, Chrome ya da Chromium'u kendisi bulur
```

| Klasör | İçerik |
|--------|--------|
| `src/` | Kaynaklar: `icon.svg`, `feature-graphic.html`, `phone.html` (ekran görüntüsü şablonu), `store.css` |
| `screens/` | Emülatörden alınmış ham ekran görüntüleri (Pixel 6 Pro, 1440×3120) |
| `out/` | Play Console'a yüklenecek dosyalar |

Betik ayrıca sitenin kullandığı görselleri de günceller: ekranların küçük WebP
kopyaları, sosyal medya önizlemesi (`og.png`) ve `apple-touch-icon.png`.

## Tasarım

Görsel dil uygulamanın kendisinden geliyor: renkler uygulamanın
`colors.xml`'inden, "en ucuz" yeşili ve fiyat kiremidi aynı anlamda. Metafor
market rafı: telefonlar rafta durur, açıklamalar rafın fiyat kanalına takılmış
etiketlerdir. Etiket bileşeni siteyle ortaktır (`site/assets/css/labels.css`).

Etiketlerdeki rakamlar uydurma değil, aynı ekran görüntüsünde görünen
değerlerdir (Tokat; arama ve ürün detayı 9 Aralık, sepet 10 Aralık 2026 verisi).

## Ekran görüntüleri nasıl alındı

- Emülatörde sistem arayüzünün demo modu açıldı (sabit saat, tam pil, bildirim yok).
- Uygulama verisi temizlenip yalnız gösterilecek akış yapıldı.
- Sepet, ürün detayından eklenen ve birden çok markette satılan ürünlerle
  kuruldu; her satırın doğru ürünle eşleştiği backend'den ayrıca kontrol edildi.
  Görüntüler alınırken sepet eşleştirmesinde bir hata vardı (her markette adı
  benzeyen en ucuz satır seçiliyordu); görsel o hatayı doğru sonuç gibi
  göstermesin diye. Hata sonradan düzeltildi.
- Çerçeve kendi durum çubuğunu çizer: demo modunda saat açık zeminde beyaz
  kaldığı için ekran görüntüsündeki çubuk örtülür.
