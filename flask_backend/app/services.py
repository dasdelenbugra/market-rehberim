"""İş mantığı: arama toplama, sepet optimizasyonu, fiyat geçmişi.

- Ulusal marketler marketfiyati.org.tr (kamuya açık kaynak) ile;
- Yerel marketler crowdsourced (SQLite) veriyle birleştirilir.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from app import cache, db, products, registry, synonyms, validation
from app.models import Item
from app.sources import BARCODE_SOURCE, NATIONAL_SOURCE, BarcodeProduct
from config import Config


def _fetch_national(city: str, name: str) -> tuple[list[Item], str | None]:
    """Şehir merkezine yakın zincir şubelerinin fiyatları + son güncelleme zamanı.

    Pahalı olan kısım budur; sonucu `_national_cached` önbelleğe alır.

    Taze çekilen fiyatlar aynı anda geçmişe de işlenir. Buraya konmasının sebebi
    yalnızca önbellek ıskalandığında çalışması: `search()` içine konsaydı her
    istek aynı fiyatı yeniden yazmaya çalışırdı.
    """
    latitude, longitude = registry.coords_for(city)
    items, updated_at = NATIONAL_SOURCE.fetch_with_meta(name, latitude, longitude)
    _record_history(items)
    return items, updated_at


def _record_history(items: list[Item]) -> None:
    """Fiyat geçmişini besler. Grafik verisi ancak buradan birikir.

    Hata yutulur: geçmiş kaydı yan iş, başarısız olması aramayı düşürmemeli.
    """
    rows = []
    for it in items:
        try:
            rows.append((it.source, it.name, float(it.price)))
        except (TypeError, ValueError):
            continue
    try:
        db.record_daily_prices(rows)
    except Exception:  # noqa: BLE001 - geçmiş kaydı aramayı bloklamamalı
        pass


def _national_cached(city: str, name: str) -> tuple[list[Item], str | None]:
    """Ulusal (fiyatlar, güncelleme) çiftini önbellekten döndürür.

    Önbellek anahtarı **şehri de içerir**: kaynak şube bazlı fiyat döndürdüğü için
    aynı zincirin fiyatı şehirden şehre değişebiliyor; eski şehirden bağımsız
    anahtar yanlış sonuç verirdi. Fiyatlar ve güncelleme zamanı aynı girdide
    tutulur — `search()` ile `national_updated_at()` tek çekimi paylaşır.

    Sorgu kataloğun terimine çevrilerek kullanılır (bkz. `app.synonyms`): hem
    kaynağa doğru kelime gitsin, hem "çöp poşeti" ile "çöp torbası" aynı
    önbellek girdisini paylaşsın — ikisi de aynı isteği üretiyor.
    """
    term = synonyms.canonical(name)
    key = f"national:{registry.city_key(city)}:{term.strip().lower()}"
    return cache.get_or_set(
        key,
        ttl=Config.SEARCH_CACHE_TTL,
        producer=lambda: _fetch_national(city, term),
    )


def national_updated_at(city: str, name: str) -> str | None:
    """Ulusal fiyatların son indekslenme zamanı (ISO metin) — 'son güncelleme' rozeti.

    `search()` ile aynı önbellek girdisini okur; ek bir kaynak isteği yapmaz.
    """
    return _national_cached(city, name)[1]


def search(city: str, name: str) -> list[Item]:
    """Bir şehir+ürün için ulusal ve yerel (crowdsourced) sonuçları birleştirir.

    Ulusal kısım önbelleğe alınır (bkz. `_national_cached`). Yerel kısım her
    çağrıda tazeden okunur — kullanıcı raf etiketini gönderdikten hemen sonra
    kendi katkısını görmeli.
    """
    national, _ = _national_cached(city, name)

    # Önbellekten gelen liste paylaşılan bir nesne: kopyalanmadan üstüne
    # eklenirse sonraki isteklerde yerel sonuçlar birikir.
    results: list[Item] = list(national)

    # Ulusal fiyatlar, crowdsourced kayıtlar için ölçek referansı. Süzme yazma
    # anında değil burada yapılıyor: kural sonradan değişirse eski kayıtlar da
    # yeniden değerlendirilsin, veritabanını geri dönülmez biçimde budamayalım.
    reference = []
    for it in national:
        try:
            reference.append(float(it.price))
        except (TypeError, ValueError):
            continue

    # Yerel marketler (crowdsourced)
    for row in db.latest_crowd_prices(city, name):
        price = Item.normalize_price(str(row["price"]))
        if not validation.is_plausible(float(price), reference):
            continue
        results.append(
            Item(
                name=row["name"],
                price=price,
                image=row.get("image") or "",
                source=row["market"],
            )
        )

    results.sort(key=lambda it: float(it.price))
    _note_if_unanswered(name, len(results))
    return results


def _note_if_unanswered(name: str, found: int) -> None:
    """Sonuçsuz aramayı sayar; eş anlamlı sözlüğünün besleyicisi budur.

    Kullanıcının **yazdığı** terim kaydedilir, çevrilmiş hali değil: aranan
    şey zaten kataloğun tanımadığı kelimeler. Çeviri tuttuysa sonuç dolu gelir
    ve buraya hiç düşmez, dolayısıyla kayıtta kalanlar gerçek boşluklardır.

    Hata yutulur: kayıt yan iş, başarısız olması aramayı düşürmemeli — aynı
    gerekçe `_record_history` için de geçerli.
    """
    if not Config.LOG_SEARCH_GAPS or found >= Config.SEARCH_GAP_THRESHOLD:
        return
    try:
        db.record_search_gap(name, found)
    except Exception:  # noqa: BLE001 - ölçüm aramayı bloklamamalı
        pass


def resolve_barcode(barcode: str) -> BarcodeProduct | None:
    """Barkodu ürün adına çevirir (önbellekli).

    Bir barkodun ürün adı değişmediği için TTL uzun tutulur; aynı rafı tarayan
    kullanıcılar kaynağa tekrar tekrar gitmesin.
    """
    key = f"barcode:{barcode.strip()}"
    return cache.get_or_set(
        key,
        ttl=Config.BARCODE_CACHE_TTL,
        producer=lambda: BARCODE_SOURCE.resolve(barcode),
    )


def search_by_barcode(city: str, barcode: str) -> tuple[BarcodeProduct | None, list[Item]]:
    """Barkodu okunan ürünün şehirdeki fiyatları.

    İki adım: barkod → ürün adı (Open Food Facts), ürün adı → fiyatlar (ulusal
    kaynak). Ürün çözümlenemezse `(None, [])` döner; çağıran bunu "barkodu
    tanımadım" diye ayırt eder — "ürün var ama fiyat yok" ile aynı şey değil.

    Marka yedeği: tam ad sıfır sonuç verdiğinde yalnız markayla tekrar denenir.
    Open Food Facts'teki adlar kullanıcı katkısı olduğu için market
    katalogundakiyle birebir tutmayabiliyor ("Heinz Domates Ketçabı" → 0, ama
    "Heinz" → ketçap dahil tüm Heinz ürünleri). Yaklaşık sonuç, boş ekrandan iyi.
    """
    product = resolve_barcode(barcode)
    if product is None:
        return None, []

    items = search(city, product.query)
    if not items and product.brand and product.brand.lower() != product.query.lower():
        items = search(city, product.brand)
    return product, items


def _search_many(city: str, names: list[str]) -> list[tuple[str, list[Item]]]:
    """Birden çok ürünü paralel arar; sıra korunur.

    Sepet optimizasyonu ürün başına bir `search()` yapıyordu ve her biri önbellek
    ıskaladığında ulusal kaynağa gidiyordu: on ürünlük bir sepet **ardışık** on
    ağ çağrısı demekti ve kullanıcı yarım dakika bekliyordu. İş tamamen G/Ç
    beklemesi olduğu için iş parçacıkları burada uygundur (GIL darboğaz değil).

    Sınır 5: kaynağa aynı anda onlarca istek atıp hız sınırına takılmak,
    beklemekten daha kötü. Tek ürünlük sepette havuz hiç kurulmaz.
    """
    if len(names) <= 1:
        return [(name, search(city, name)) for name in names]

    with ThreadPoolExecutor(max_workers=min(5, len(names))) as pool:
        # `map` girdi sırasını korur; sonuçların sepet listesiyle hizalı kalması
        # `optimalSplit` çıktısının sırası için önemli.
        results = list(pool.map(lambda n: search(city, n), names))
    return list(zip(names, results))


def _basket_candidates(name: str, items: list[Item]) -> list[Item]:
    """Sepetteki bir kalemin marketler arasında karşılaştırılabilecek satırları.

    Sepet eskiden her markette arama sonuçlarının en ucuzunu alıyordu. Arama
    adı benzeyen her şeyi döndürdüğü için "Limon 1 Kg" Migros'ta 10 TL'lik
    "Algida Buzparmak Limon 60 Ml" (dondurma) olarak fiyatlanıyordu.

    - Kalem katalogdaki bir ürünün **tam adıysa** (ürün detayından eklendi),
      yalnız o ürün karşılaştırılır. Ürün detayının "Marketlerde" listesi de
      aynı ürünü gösteriyor; sepet ondan farklı bir şey fiyatlamamalı.
    - Değilse kullanıcı serbest bir terim yazdı ("süt"): arama ekranının ana
      listesindeki ürünler karşılaştırılır, ilgili ürünler (muzlu süt) değil.

    İkisi de boşsa boş döner ve kalem "bulunamadı" olur: yanlış ürünü
    fiyatlamak, bulamadım demekten kötüdür.
    """
    key = products.product_key(name)
    exact = [item for item in items if products.product_key(item.name) == key]
    return exact or products.main_list(items, name)


def _cheapest_per_market(items: list[Item]) -> dict[str, Item]:
    """Her marketin en ucuz satırı. Fiyatı okunamayan satır sepete giremez:
    `price_value` onu 0.0 sayar ve "en ucuz" diye seçilirdi."""
    cheapest: dict[str, Item] = {}
    for item in items:
        if item.price_value <= 0:
            continue
        current = cheapest.get(item.source)
        if current is None or item.price_value < current.price_value:
            cheapest[item.source] = item
    return cheapest


def _line(name: str, item: Item | None) -> dict:
    """Yanıttaki bir sepet satırı.

    `product`, fiyatlanan ürünün gerçek adı. İstemci yalnız `name`i (kendi
    yazdığı kalemi) görseydi hangi ürünün seçildiğini bilemezdi; yanlış
    eşleşme ekranda böyle görünmez kalmıştı.
    """
    return {
        "name": name,
        "product": item.name if item else None,
        "price": f"{item.price_value:.2f}" if item else None,
    }


def optimize_basket(city: str, item_names: list[str]) -> dict:
    """Alışveriş listesini marketler arasında en ucuza dağıtır.

    İki çıktı üretir:
    - byMarket: her marketin sepet toplamı (tek markette alma senaryosu)
    - optimalSplit: her ürünü en ucuz marketten alma senaryosu

    Her kalemin hangi ürünle eşleştiği için bkz. `_basket_candidates`.
    """
    names = [n.strip() for n in item_names if n and n.strip()]

    # market -> { sepet kalemi -> o markette seçilen ürün }
    table: dict[str, dict[str, Item]] = {}
    for name, items in _search_many(city, names):
        for market, item in _cheapest_per_market(_basket_candidates(name, items)).items():
            table.setdefault(market, {})[name] = item

    # Tek market senaryosu
    by_market = []
    for market, chosen in table.items():
        by_market.append(
            {
                "market": market,
                "total": round(sum(item.price_value for item in chosen.values()), 2),
                "foundCount": len(chosen),
                "totalCount": len(names),
                "complete": len(chosen) == len(names),
                "items": [_line(n, chosen.get(n)) for n in names],
            }
        )
    by_market.sort(key=lambda r: (not r["complete"], r["total"]))

    # Optimal dağıtım (her ürün en ucuz marketten)
    optimal_items = []
    grand_total = 0.0
    for name in names:
        offers = [(market, chosen[name]) for market, chosen in table.items() if name in chosen]
        best_market, best_item = min(offers, key=lambda o: o[1].price_value, default=(None, None))
        if best_item is not None:
            grand_total += best_item.price_value
        optimal_items.append({**_line(name, best_item), "market": best_market})

    return {
        "byMarket": by_market,
        "optimalSplit": {"items": optimal_items, "total": round(grand_total, 2)},
    }


def history(market: str, name: str) -> list[dict]:
    """Fiyat geçmişi noktaları. Kayıt yoksa boş liste döner.

    Eskiden burada, kayıt bulunamayınca `_synthetic_history()` ile uydurma bir
    14 günlük seri üretiliyordu. Kaldırıldı: ulusal fiyatlar geçmişe hiç
    yazılmadığı için o yedek pratikte **her zaman** devreye giriyordu ve
    kullanıcı gerçek sanılan bir grafiğe bakıyordu. Veri yoksa istemci grafiği
    gizler — uydurma fiyat göstermektense hiç göstermemek doğru.
    """
    stored = db.price_history(market, name)
    return [{"price": f"{r['price']:.2f}", "date": r["created"][:10]} for r in stored]
