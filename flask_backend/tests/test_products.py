"""Ürün gruplama ve alaka sıralaması.

Somut şikâyet: "muz" araması muzu, muzlu sütü ve muzlu gofreti tek listede
karıştırıyor, "EN UCUZ" rozeti 8 ₺'lik gofrete gidiyordu.
"""
import pytest

from app import products
from app.models import Item


def item(name, price, source="Migros", category=""):
    return Item(name, price, "", source, category)


# --- Alaka ------------------------------------------------------------------

@pytest.mark.parametrize(
    "name",
    ["Yerli Muz 1 Kg", "İthal Muz 1 Kg", "Muz 1 Kg", "Organik Yerli Muz"],
)
def test_head_noun_is_most_relevant(name):
    """Türkçe'de baş isim sonda: "Yerli Muz" muzdur."""
    assert products.relevance(name, "muz") == products.RELEVANCE_HEAD


@pytest.mark.parametrize(
    "name",
    [
        "Tarım Kredi Muz Aromalı Süt 200 Ml",
        "9 Kat Muz Kremalı Gofret 39 Gr",
        "Eti Hoşbeş Muz Kremalı Gofret 120 Gr",
    ],
)
def test_modifier_is_only_related(name):
    """"Muz Aromalı Süt" süttür — muz arayana ana sonuç olarak verilmemeli."""
    assert products.relevance(name, "muz") == products.RELEVANCE_RELATED


@pytest.mark.parametrize(
    "name",
    [
        "Fellas Yüksek Protein Bar Muz 45 Gr",
        "Algida Carte d'Or İsveç Karameli Muz 1.105 Lt",
    ],
)
def test_long_name_is_not_head_match(name):
    """Baş isim eşleşmesi tek başına yetmez; uzun ad aromayı işaret eder.

    Bu adların da başı "muz" ama ürün protein barı ve dondurma. Gerçek veride
    aranan ürünün adı kısa kalıyor ("Yerli Muz"), aroma olarak muz geçen
    ürünler belirgin biçimde uzuyor.
    """
    assert products.relevance(name, "muz") == products.RELEVANCE_RELATED


@pytest.mark.parametrize(
    "name",
    ["Activia Shot Çilek & Muz 80 Ml", "Carte D'or Classic Karamel/Muz 850 Ml"],
)
def test_flavour_list_is_not_head_match(name):
    """"Çilek & Muz" bir aroma sıralaması: bağlaçtan sonraki kelime ürün değil, tat."""
    assert products.relevance(name, "muz") == products.RELEVANCE_RELATED


def test_long_but_genuine_name_still_head_match():
    """Uzunluk sınırı gerçek ürünleri düşürmemeli — dört kelime hâlâ ana sonuç."""
    assert products.relevance("De Cecco Fettuccine Makarna 500 Gr", "makarna") == \
        products.RELEVANCE_HEAD


def test_elided_head_noun_still_fools_the_name_rule():
    """Ad tek başına yetmiyor: "Hero Baby Şeftali Muz" bebek maması ama sonu "Muz".

    Bu, ad sezgisinin bilinen sınırı ve öyle kalıyor — çözüm ada daha çok kural
    eklemek değil, kaynağın kategorisini kullanmak. Grup düzeyinde nasıl
    düzeldiği: `test_category_demotes_name_rule_false_positive`.
    """
    assert products.relevance("Hero Baby Şeftali Muz 120 Gr", "muz") == \
        products.RELEVANCE_HEAD


def test_suffix_tolerated():
    """Sondan eklemeli dil: "muz" sorgusu "Muzlu" kelimesini de karşılamalı."""
    assert products.relevance("Muzlu Süt 200 Ml", "muz") == products.RELEVANCE_RELATED
    assert products.relevance("Çilekli Süt 200 Ml", "süt") == products.RELEVANCE_HEAD


def test_long_suffix_not_matched():
    """Kısa sorgu her kelimeye uymamalı: "su" != "sucuk"."""
    assert products.relevance("Sucuk 250 Gr", "su") == products.RELEVANCE_RELATED


def test_quantity_ignored_when_finding_head():
    """"1 Kg" atılmazsa adın başı "kg" sanılırdı."""
    assert products._content_tokens("Yerli Muz 1 Kg") == ["yerli", "muz"]


# --- Kategori tohumlama -----------------------------------------------------

def _tier_of(groups, name):
    return next(g["relevance"] for g in groups if g["name"] == name)


def test_category_demotes_name_rule_false_positive():
    """Bebek maması ana listeden düşmeli: adı muzla bitiyor ama kategorisi Meyve değil.

    Ad kuralı ikisini de baş isim sayıyor (bkz.
    `test_elided_head_noun_still_fools_the_name_rule`); ayıran şey kategori.
    """
    groups = products.group(
        [
            item("Yerli Muz 1 Kg", "79.00", category="Meyve"),
            item("Hero Baby Şeftali Muz 120 Gr", "65.90", category="Bebek Mamaları"),
        ],
        "muz",
    )

    assert _tier_of(groups, "Yerli Muz 1 Kg") == products.RELEVANCE_HEAD
    assert _tier_of(groups, "Hero Baby Şeftali Muz 120 Gr") == products.RELEVANCE_RELATED
    # Ucuz olması onu üste taşımamalı: alaka fiyattan önce gelir.
    assert groups[0]["name"] == "Yerli Muz 1 Kg"


def test_category_promotes_what_the_name_rule_missed():
    """Baş ismi sonda olmayan gerçek ürünler kategori sayesinde geri gelir.

    "Yumurta M Boy 30 Adet" adının sonu "Boy"; ad kuralı bunu ilgili sayıyor.
    Kategorisi diğer yumurtalarla aynı olduğu için ana listeye çıkmalı.
    """
    groups = products.group(
        [
            item("Organik Yumurta 6 Adet", "65.00", category="Yumurta"),
            item("Yumurta M Boy 53-62 Gr 30 Adet", "145.00", category="Yumurta"),
        ],
        "yumurta",
    )

    assert products.relevance("Yumurta M Boy 53-62 Gr 30 Adet", "yumurta") == \
        products.RELEVANCE_RELATED  # ad kuralı tek başına kaçırıyor
    assert _tier_of(groups, "Yumurta M Boy 53-62 Gr 30 Adet") == products.RELEVANCE_HEAD


def test_shortest_name_seeds_the_target_category():
    """Hedef kategoriyi en kısa adlı aday belirler, en kalabalık olan değil.

    "muz" sonuçlarında Bebek Mamaları sayıca üstün; çoğunluğa baksaydık hedef
    yanlış çıkardı.
    """
    items = [
        item("Hero Baby Elma Muz 125 Gr", "51.95", category="Bebek Mamaları"),
        item("Hero Baby Şeftali Muz 120 Gr", "65.90", category="Bebek Mamaları"),
        item("Hero Baby Kayısı Muz 120 Gr", "66.90", category="Bebek Mamaları"),
        item("Yerli Muz 1 Kg", "79.00", category="Meyve"),
    ]

    assert products.target_category(items, "muz") == "Meyve"


def test_qualifier_query_forms_a_main_list():
    """Sorgu ürünü adlandırmıyor, niteliyorsa da ana liste kurulmalı.

    "Tıraş Sonrası Kolonya" adının baş ismi *kolonya*; sorgu "tıraş sonrası".
    Baş isme bakan kural aday bulamıyor, tohum oluşmuyor ve beş gerçek ürün
    "ilgili"ye düşüyordu. Sorgunun tamamının adda bitişik geçmesi yeterli
    sinyaldir.
    """
    items = [
        item("Arko Men Black Tıraş Sonrası Kolonya 255 Ml", "129.00",
             category="Tıraş Ürünleri"),
        item("Nivea Men Hassas Tıraş Sonrası Balsam 100 Ml", "189.00",
             category="Tıraş Ürünleri"),
    ]

    assert products.target_category(items, "tıraş sonrası") == "Tıraş Ürünleri"
    groups = products.group(items, "tıraş sonrası")
    assert all(g["relevance"] == products.RELEVANCE_HEAD for g in groups)


def test_phrase_rule_stays_off_for_single_word_queries():
    """Tek kelimelik sorguda bitişiklik kuralı çalışmamalı.

    "muz" her adda bitişik geçer; kural oraya da uygulansaydı "Muz Aromalı Süt"
    ana listeye dönerdi — ayırmak için uğraştığımız şeyin tam tersi.
    """
    assert not products._phrase_appears("Muz Aromalı Süt 200 Ml", "muz")
    assert products._phrase_appears("Arko Men Tıraş Sonrası Kolonya", "tıraş sonrası")


def test_seed_forms_when_every_name_exceeds_the_length_cap():
    """Çok kelimeli katalog terimlerinde tohum yine de oluşmalı.

    "Çöp Torbası" gibi iki kelimelik bir ürün adında her kayıt marka ve
    niteleyicilerle birlikte dört kelimeyi aşıyor. Tohum seçimi `relevance`'a
    (dolayısıyla uzunluk sınırına) bağlı kaldığı sürece hiç aday bulunamıyor,
    kategori mekanizması çalışmıyor ve tüm sonuçlar "ilgili"ye düşüyordu.
    """
    items = [
        item("Koroplast Küçük Boy Çöp Torbası 30 Adet", "45.00",
             category="Mutfak Sarf Malzemeleri"),
        item("Gomi Pristino Küçük Boy Çöp Torbası 40x50 Cm 40 Adet", "89.00",
             category="Mutfak Sarf Malzemeleri"),
    ]

    # Ad kuralı tek başına ikisini de uzunluktan eliyor.
    assert all(products.relevance(i.name, "çöp torbası") == products.RELEVANCE_RELATED
               for i in items)

    assert products.target_category(items, "çöp torbası") == "Mutfak Sarf Malzemeleri"
    groups = products.group(items, "çöp torbası")
    assert all(g["relevance"] == products.RELEVANCE_HEAD for g in groups)


def test_category_without_query_mention_is_not_promoted():
    """Hedef kategoride olmak yetmez; ad sorguyu da geçirmeli.

    Kaynak "muz" sorgusuna Meyve kategorisinden alakasız bir ürün döndürürse
    ana listeye sızmamalı.
    """
    groups = products.group(
        [
            item("Yerli Muz 1 Kg", "79.00", category="Meyve"),
            item("Elma 1 Kg", "45.00", category="Meyve"),
        ],
        "muz",
    )

    assert _tier_of(groups, "Elma 1 Kg") == products.RELEVANCE_RELATED


def test_missing_category_falls_back_to_name_rule():
    """Kategorisiz kayıt cezalandırılmamalı — crowdsourced yerel market verisi böyle.

    Yerel marketin fiyatı kategori bildirmiyor; hedefe uymadı diye elenseydi
    uygulamanın ayırt edici özelliği ana listeden tamamen kaybolurdu.
    """
    groups = products.group(
        [
            item("Yerli Muz 1 Kg", "79.00", category="Meyve"),
            item("Muz 1 Kg", "72.00", source="Erenler"),  # kategorisiz
        ],
        "muz",
    )

    assert _tier_of(groups, "Muz 1 Kg") == products.RELEVANCE_HEAD


def test_no_category_anywhere_keeps_old_behaviour():
    """Kaynak kategori vermezse sistem eski (yalnız ada bakan) davranışına döner."""
    items = [item("Yerli Muz 1 Kg", "79.00"), item("Muz Aromalı Süt 200 Ml", "13.90")]

    assert products.target_category(items, "muz") == ""
    groups = products.group(items, "muz")
    assert _tier_of(groups, "Yerli Muz 1 Kg") == products.RELEVANCE_HEAD
    assert _tier_of(groups, "Muz Aromalı Süt 200 Ml") == products.RELEVANCE_RELATED


@pytest.mark.parametrize(
    "name,query",
    [
        ("Marmarabirlik Sade Zeytin Ezmesi 340 Gr", "zeytin"),
        ("Carrefour Kahve Beyazlatıcısı 200 Gr", "kahve"),
    ],
)
def test_derived_product_not_promoted_by_category(name, query):
    """Kaynak kategorisi üründen kaba olabiliyor: ezme de "Zeytin" kategorisinde.

    Tamlama eki ("zeytin ezme·si") bunun aranan şeyin kendisi değil ondan
    türetilmiş bir ürün olduğunu söylüyor; kategori eşleşse de ana listeye
    çıkmamalı.
    """
    groups = products.group(
        [
            item(f"Siyah {query.title()} 1 Kg", "149.00", category=query.title()),
            item(name, "99.00", category=query.title()),
        ],
        query,
    )

    assert _tier_of(groups, name) == products.RELEVANCE_RELATED


def test_compound_suffix_on_the_query_itself_is_not_derived():
    """"Türk Kahvesi" de kahve+si ama türev değil — aranan şeyin kendisi.

    Baş ismin sorguyu karşıladığı durum ek kontrolünden önce elenmezse gerçek
    ürünler türev sanılıp düşerdi.
    """
    groups = products.group(
        [
            item("Bonheur Çekirdek Kahve 1 Kg", "949.90", category="Kahve"),
            item("Kahve Dünyası Türk Kahvesi 250 Gr", "316.00", category="Kahve"),
        ],
        "kahve",
    )

    assert _tier_of(groups, "Kahve Dünyası Türk Kahvesi 250 Gr") == products.RELEVANCE_HEAD


def test_descriptor_head_is_not_treated_as_derived():
    """Sondaki niteleyici ("M Boy") tamlama eki taşımaz; terfi engellenmemeli."""
    assert not products._is_derived_product("Yumurta M Boy 53-62 Gr 30 Adet", "yumurta")
    assert not products._is_derived_product("Aybar Gezen Yumurta 10 Adet", "yumurta")


def test_accidental_suffix_lookalike_is_not_derived():
    """Sonu tesadüfen "-sı" okunan sıradan kelime türev sanılmamalı.

    "Çürüklere Karşı" ifadesindeki "karşı" fold sonrası "karsi" oluyor ve ek
    taşıyor gibi görünüyordu; gerçek diş macunu ilgili bölüme düşüyordu. Ayıran
    kural: tamlamanın tabanı ("zeytin ezmesi"ndeki *zeytin*) sorgunun kendisi
    olmalı, burada solundaki kelime "çürüklere".
    """
    assert not products._is_derived_product(
        "Colgate Diş Macunu Çürüklere Karşı 150 Ml", "diş macunu"
    )
    # Gerçek tamlamada taban sorgunun kendisidir; kural orada hâlâ çalışmalı.
    assert products._is_derived_product("Marmarabirlik Zeytin Ezmesi 340 Gr", "zeytin")


# --- Gruplama ---------------------------------------------------------------

def test_same_product_grouped_across_markets():
    items = [
        item("Yerli Muz 1 Kg", "89.50", "A101"),
        item("Yerli Muz 1 Kg", "79.00", "BİM"),
        item("Yerli Muz 1 Kg", "94.90", "ŞOK"),
    ]
    groups = products.group(items, "muz")

    assert len(groups) == 1
    group = groups[0]
    assert group["marketCount"] == 3
    assert (group["bestPrice"], group["bestMarket"]) == ("79.00", "BİM")
    assert group["maxPrice"] == "94.90"
    # Teklifler ucuzdan pahalıya
    assert [o["price"] for o in group["offers"]] == ["79.00", "89.50", "94.90"]


def test_relevant_product_outranks_cheaper_unrelated_one():
    """Asıl hata buydu: 8 ₺'lik gofret 79 ₺'lik muzun üstünde çıkıyordu."""
    items = [
        item("9 Kat Muz Kremalı Gofret 39 Gr", "8.00", "A101"),
        item("Yerli Muz 1 Kg", "79.00", "BİM"),
    ]
    names = [g["name"] for g in products.group(items, "muz")]
    assert names == ["Yerli Muz 1 Kg", "9 Kat Muz Kremalı Gofret 39 Gr"]


def test_cheapest_first_within_same_relevance():
    items = [
        item("İthal Muz 1 Kg", "99.00", "BİM"),
        item("Yerli Muz 1 Kg", "79.00", "BİM"),
    ]
    assert [g["name"] for g in products.group(items, "muz")] == [
        "Yerli Muz 1 Kg",
        "İthal Muz 1 Kg",
    ]


def test_group_carries_unit_price():
    groups = products.group([item("Yerli Muz 1 Kg", "79.00")], "muz")
    assert (groups[0]["unitPrice"], groups[0]["unit"]) == ("79.00", "kg")


def test_image_falls_back_to_populated_one():
    """En ucuz satırın görseli boşsa grup görselsiz kalmamalı."""
    cheap = Item("Yerli Muz 1 Kg", "79.00", "", "BİM")
    pricey = Item("Yerli Muz 1 Kg", "89.50", "http://x/muz.png", "A101")
    assert products.group([cheap, pricey], "muz")[0]["image"] == "http://x/muz.png"


# --- Ana liste (sepetin kullandığı) ------------------------------------------

def test_product_key_ignores_case_and_turkish_letters():
    keys = {products.product_key(n) for n in ("Yerli Muz 1 Kg", "yerli muz 1 kg", "YERLİ MUZ 1 KG")}
    assert len(keys) == 1
    assert products.product_key("İthal Muz 1 Kg") not in keys


MUZ_RESULTS = [
    item("Göynük Muz Aromalı Süt 200 Ml", "16.50", "Hakmar", "Süt"),
    item("Yerli Muz 1 Kg", "79.00", "BİM", "Meyve"),
    item("Yerli Muz 1 Kg", "89.50", "A101", "Meyve"),
    item("9 Kat Muz Kremalı Gofret 39 Gr", "8.00", "A101", "Bisküvi"),
]


def test_main_list_keeps_every_market_of_a_main_product():
    rows = products.main_list(MUZ_RESULTS, "muz")
    assert sorted((r.name, r.source) for r in rows) == [
        ("Yerli Muz 1 Kg", "A101"),
        ("Yerli Muz 1 Kg", "BİM"),
    ]


def test_main_list_matches_the_search_screen():
    """Sepet ile arama ekranı "ana liste"yi aynı kuralla belirlemeli; ayrışırsa
    ekranda görülen ürünle sepette fiyatlanan ürün farklılaşır."""
    on_screen = {
        g["name"] for g in products.group(MUZ_RESULTS, "muz") if g["relevance"] == products.RELEVANCE_HEAD
    }
    assert {r.name for r in products.main_list(MUZ_RESULTS, "muz")} == on_screen


def test_main_list_is_empty_when_nothing_names_the_query():
    """Yalnız salça dönen "domates" araması ana listede hiçbir şey bırakmaz."""
    assert products.main_list([item("Domates Salçası 830 G", "45.00", "BİM", "Salça")], "domates") == []


def test_endpoint_returns_groups(client):
    data = client.get("/products/tokat/süt").get_json()
    assert data and isinstance(data, list)
    assert {"name", "bestPrice", "bestMarket", "marketCount", "offers", "relevance"} \
        <= data[0].keys()
    # Alaka sırası bozulmamalı
    assert [g["relevance"] for g in data] == sorted(g["relevance"] for g in data)
