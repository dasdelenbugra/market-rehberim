"""Arama sonuçlarını ürüne göre gruplar ve sorguya alakasına göre sıralar.

Çözdüğü sorun: kaynak "muz" sorgusuna 34 satır döndürüyor ve bunlar iki ayrı
eksende karışık geliyor — *hangi ürün* (muz / muzlu gofret / muzlu süt) ve
*hangi market* (aynı muz beş markette). Düz, yalnız fiyata göre sıralı bir liste
bu iki ekseni tek boyuta eziyordu; sonuç olarak "EN UCUZ" rozeti 8 ₺'lik bir
gofrete gidiyor ve "+X ₺" farkı gofretle muzun birbirinin alternatifi olduğunu
ima ediyordu.

İki ayrı iş yapılır:

1. **Gruplama** — aynı ürün adı tek satırda toplanır, marketler onun altında
   karşılaştırılır. Uygulamanın asıl vaadi bu ("aynı ürün, hangi market ucuz").
2. **Alaka sıralaması** — iki sinyal birlikte kullanılır, çünkü ikisi de tek
   başına yetmiyor:

   *Ad sezgisi:* Türkçe ad tamlamalarında **baş isim sonda** durur — "Yerli Muz"
   muzdur, "Muz Aromalı Süt" süttür. Ama ad her şeyi söylemiyor: "Hero Baby Elma
   Muz" da sonu "muz" olan kısa bir ad, oysa bebek maması.

   *Kaynak kategorisi:* API her ürüne `main_category` veriyor (Meyve, Bebek
   Mamaları, Yumurta). Bu da tek başına yetmiyor — "muz" sonuçlarında en
   kalabalık kategoriler Süt ve Bebek Mamaları; Meyve yalnız iki üründe. En
   çok geçen kategoriyi seçmek yanlış cevap verir.

   *Birleşimi:* ad sezgisi **tohum** olur, kategori **genelleştirir**. Baş ismi
   sorgu olan adaylardan en kısa adlısı hedef kategoriyi belirler ("Yerli Muz"
   → Meyve); ana liste o kategorideki ürünlerden oluşur. Böylece hem bebek
   maması elenir, hem de ad sezgisinin kaçırdığı ürünler ("Yumurta M Boy 30
   Adet", "Danone Doğal Süt 6x180 Ml") geri kazanılır.

   İstemci bu ayrımı kullanıp ilgili ürünleri ayrı bir bölüme koyar.
"""
from __future__ import annotations

import re
from collections import Counter

from app import synonyms
from app.models import Item
from app.text import _TR_FOLD, fold

# Alaka katmanları. Sayı küçüldükçe alaka artar; istemci 0'ı ana liste,
# 1'i "ilgili ürünler" bölümü olarak gösterir.
RELEVANCE_HEAD = 0    # sorgu, ürün adının baş ismi ("Yerli Muz")
RELEVANCE_RELATED = 1  # sorgu adın içinde ama baş isim değil ("Muz Aromalı Süt")

# Baş ismi ararken atılacak son ekler: miktar ("1 Kg", "200 Ml") ve ambalaj
# sözcükleri. Bunlar bırakılırsa "Yerli Muz 1 Kg" adının başı "kg" sanılır.
_TRAILING_NOISE = {
    "kg", "g", "gr", "gram", "ml", "cl", "l", "lt", "litre",
    "adet", "li", "lu", "lı", "lü", "x", "paket", "kutu", "pk",
}

_TOKEN = re.compile(r"[0-9a-zçğıöşü]+", re.IGNORECASE)

# Baş isim eşleşmesi tek başına yetmiyor: "Algida Carte d'Or İsveç Karameli Muz"
# adının da başı "muz" ama ürün dondurma. Gerçek veride aranan ürünün adı kısa
# ("Yerli Muz", "Sek Süt", "De Cecco Fettuccine Makarna" — en fazla dört anlamlı
# kelime); sonunda aroma olarak "muz" geçen ürünler belirgin biçimde uzun.
_MAX_HEAD_TOKENS = 4

# Aroma listesi: "Çilek & Muz", "Karamel/Muz". Bağlaçtan hemen sonra gelen
# kelime ürünün kendisi değil, tadıdır.
_FLAVOUR_LIST = re.compile(r"[&/+]\s*[0-9a-zçğıöşü]+\s*$|(?:\bve|\bile)\s+[0-9a-zçğıöşü]+\s*$", re.IGNORECASE)


def _is_flavour_list(name: str) -> bool:
    """Ad, sondaki kelimeyi bir aroma sıralamasının parçası olarak sunuyor mu?

    Miktar eki ("80 Ml") kesilerek bakılır; aksi halde bağlaç hep sondan uzakta
    kalır ve desen hiç tutmaz.
    """
    trimmed = name.translate(_TR_FOLD).lower()
    # Sondaki miktarı at: "... cilek & muz 80 ml" -> "... cilek & muz"
    trimmed = re.sub(r"[\d.,]+\s*[a-z]{0,5}\s*$", "", trimmed).strip()
    return _FLAVOUR_LIST.search(trimmed) is not None


def _tokens(raw: str) -> list[str]:
    """Türkçe harfleri ASCII'ye indirerek kelimelere ayırır.

    `text.fold` tüm dizgiyi tek anahtara ezdiği için burada kullanılamaz;
    kelime sınırlarına ihtiyacımız var.
    """
    return [t.lower() for t in _TOKEN.findall(raw.translate(_TR_FOLD))]


def _content_tokens(raw: str) -> list[str]:
    """Miktar ve ambalaj gürültüsü atılmış kelimeler.

    Sondan başlayarak temizlenir: addaki "2 Li Paket Çay" ifadesinin başındaki
    "li" atılmamalı, yalnız sondaki "1 Kg" gibi ekler atılmalı.
    """
    tokens = _tokens(raw)
    while tokens and (tokens[-1] in _TRAILING_NOISE or tokens[-1].isdigit()):
        tokens.pop()
    return tokens


def _matches(token: str, query_token: str) -> bool:
    """Kelime sorguyu karşılıyor mu?

    Türkçe sondan eklemeli: "muz" sorgusu "Muzlu" kelimesini de karşılamalı.
    Ama izin verilen ek, sorgu kısaldıkça daralmalı — sabit 3 harf sınırıyla
    "su" sorgusu "sucuk"a uyuyor ve sucuk, su araması için ana sonuç oluyordu.

    İki harfli sorguda hiç ek kabul edilmez; daha uzunlarda ek, sorgunun
    kendisinden uzun olamaz ve hiçbir durumda 3 harfi geçemez.
    """
    if token == query_token:
        return True
    if len(query_token) < 3:
        return False
    extra = len(token) - len(query_token)
    return token.startswith(query_token) and 0 < extra <= min(3, len(query_token) - 1)


def _head_matches(name: str, query: str) -> bool:
    """Adın baş ismi sorguyu karşılıyor mu — uzunluk sınırına bakmadan.

    `relevance` buna bir de `_MAX_HEAD_TOKENS` sınırı ekliyor; tohum seçimi ise
    eklemiyor. Sebep: tohum zaten adayların **en kısasını** seçiyor, uzunluk
    ikinci kez elemeye gerek yok. Sınır orada da uygulansaydı "Çöp Torbası" gibi
    çok kelimeli katalog terimlerinde hiçbir aday kalmazdı — her ad marka ve
    niteleyicilerle birlikte dört kelimeyi aşıyor — ve kategori mekanizması hiç
    çalışmadan tüm sonuçlar "ilgili"ye düşerdi.
    """
    query_tokens = _tokens(query)
    content = _content_tokens(name)
    if not query_tokens or not content:
        return False
    return _matches(content[-1], query_tokens[-1]) and not _is_flavour_list(name)


def _phrase_appears(name: str, query: str) -> bool:
    """Çok kelimeli sorgu, adın içinde **bitişik** olarak geçiyor mu?

    Baş isim kuralı sorgunun ürünü adlandırdığını varsayar. Bazı katalog
    terimleri ürün adı değil niteleyicidir: "Tıraş Sonrası Kolonya" adının baş
    ismi *kolonya*, sorgu ise "tıraş sonrası". Baş isme bakan kural burada hiç
    aday bulamıyor, tohum oluşmuyor ve ana liste boş kalıyordu.

    Sorgunun tamamının bitişik geçmesi güçlü bir sinyal: ad, sorguyu bir bütün
    olarak barındırıyorsa ürün odur.

    Tek kelimelik sorgularda **bilerek çalışmaz**: "muz" her yerde bitişik
    geçer, "Muz Aromalı Süt" de dahil — bu kural oraya uygulansa ayırdığımız
    her şey yeniden birbirine karışırdı.
    """
    query_tokens = _tokens(query)
    if len(query_tokens) < 2:
        return False

    content = _content_tokens(name)
    span = len(query_tokens)
    for start in range(len(content) - span + 1):
        if all(_matches(content[start + i], query_tokens[i]) for i in range(span)):
            return True
    return False


def _names_the_query(name: str, query: str) -> bool:
    """Ad, sorgulanan ürünü adlandırıyor mu? İki yoldan biri yeter.

    Ya sorgu adın baş ismidir ("Yerli **Muz**"), ya da çok kelimeli sorgu adın
    içinde bir bütün olarak geçer ("Arko Men **Tıraş Sonrası** Kolonya").
    """
    return _head_matches(name, query) or _phrase_appears(name, query)


def relevance(name: str, query: str) -> int | None:
    """Ürün adının sorguya alaka katmanı.

    @return RELEVANCE_HEAD, RELEVANCE_RELATED ya da hiç geçmiyorsa None

    >>> relevance("Yerli Muz 1 Kg", "muz")
    0
    >>> relevance("Muz Aromalı Süt 200 Ml", "muz")
    1
    """
    query_tokens = _tokens(query)
    if not query_tokens:
        return None

    content = _content_tokens(name)
    if not content:
        return None

    # Baş isim adın son içerik kelimesidir. Sorgu birden çok kelimeyse
    # ("yerli muz") son kelimesi baş isimle kıyaslanır.
    if _names_the_query(name, query) and len(content) <= _MAX_HEAD_TOKENS:
        return RELEVANCE_HEAD

    if any(_matches(token, q) for token in content for q in query_tokens):
        return RELEVANCE_RELATED

    # Kaynak bu satırı sorguya karşılık döndürdü ama ad eşleşmiyor (eş anlamlı,
    # marka adı vb.). Elenmez — kaynağın bildiği bizim bilmediğimiz bir ilişki
    # olabilir; yalnızca en sona düşer.
    return RELEVANCE_RELATED


def mentions(name: str, query: str) -> bool:
    """Ad, sorguyu herhangi bir yerinde geçiriyor mu (baş isim olması şart değil).

    Kategori üzerinden terfi ettirirken güvenlik kemeri: hedef kategorideki ama
    sorguyla ilgisiz bir ürün ("muz" ararken Meyve kategorisindeki "Elma 1 Kg")
    ana listeye sızmasın.
    """
    query_tokens = _tokens(query)
    content = _content_tokens(name)
    if not query_tokens or not content:
        return False
    return any(_matches(token, q) for token in content for q in query_tokens)


def target_category(items: list[Item], query: str) -> str:
    """Sorgunun hedef kategorisi; belirlenemezse boş metin.

    Aday, baş ismi sorgu olan (RELEVANCE_HEAD) ve kategorisi bilinen üründür.
    Adaylar arasından **en kısa adlı** olan seçilir: bir ürünün en saf ifadesi
    en az niteleyici alanıdır. "Yerli Muz" (2 kelime) ile "Hero Baby Elma Muz"
    (4 kelime) yarışırsa ilki kazanır ve hedef Meyve olur.

    Aynı uzunlukta birden çok kategori kalırsa en çok tekrar eden seçilir; o da
    eşitse ada göre sabitlenir — aynı girdi hep aynı sonucu vermeli.
    """
    shortest: int | None = None
    candidates: list[str] = []

    for item in items:
        if not item.category:
            continue
        if not _names_the_query(item.name, query):
            continue
        length = len(_content_tokens(item.name))
        if shortest is None or length < shortest:
            shortest, candidates = length, [item.category]
        elif length == shortest:
            candidates.append(item.category)

    if not candidates:
        return ""
    counts = Counter(candidates)
    top = max(counts.values())
    return sorted(name for name, n in counts.items() if n == top)[0]


#: Belirtisiz isim tamlamasının ünlüyle biten gövdelerde aldığı ek: "ezme+si",
#: "beyazlatıcı+sı", "salça+sı" (fold sonrası "sı" → "si", "sü" → "su"). Ünsüzle
#: biten gövdedeki -i/-ı/-u/-ü biçimi bilerek dışarıda: o ek sıradan kelimelerin
#: sonunda da çok geçiyor ve gerçek ürünleri yanlışlıkla eleme riski taşıyor.
_COMPOUND_SUFFIXES = ("si", "su")

#: Kısa kelimelerde son iki harfin tesadüfen tutması olası; ek arayışını
#: gövdesi olan kelimelerle sınırlıyoruz.
_MIN_COMPOUND_LEN = 5


def _is_derived_product(name: str, query: str) -> bool:
    """Ürün, sorgudaki şeyin kendisi değil ondan türetilmiş bir şey mi?

    Kaynağın kategorisi bazen üründen kaba: "Zeytin Ezmesi" de "Zeytin", "Kahve
    Beyazlatıcısı" da "Kahve" kategorisinde. İkisi de aranan şey değil.

    Türkçe bunu ekle işaretliyor: zeytin → zeytin **ezmesi**, kahve → kahve
    **beyazlatıcısı**. Aranan üç koşul var, üçü birden gerekli:

    1. Baş isim sorgunun kendisi olmamalı — yoksa "Türk Kahvesi" (kahve+si) de
       türev sayılırdı, oysa o gerçekten kahve.
    2. Baş isim tamlama eki taşımalı.
    3. **Ekin hemen solundaki kelime sorgu olmalı.** Belirtisiz isim tamlaması
       iki kelimelik bir birimdir: [taban][türev-si]. Bu koşul olmadan sonu
       tesadüfen "-sı" okunan sıradan kelimeler de türev sanılıyordu — "Colgate
       Diş Macunu Çürüklere Karşı" adının başı "karşı" ve fold sonrası "karsi"
       oluyor, ek değil.
    """
    content = _content_tokens(name)
    query_tokens = _tokens(query)
    # Tamlama en az iki kelime ister: tek kelimelik adda taban yok.
    if len(content) < 2 or not query_tokens:
        return False

    head = content[-1]
    if _matches(head, query_tokens[-1]):
        return False
    if len(head) < _MIN_COMPOUND_LEN or not head.endswith(_COMPOUND_SUFFIXES):
        return False

    base = content[-2]
    return any(_matches(base, token) for token in query_tokens)


def _tier(name: str, category: str, query: str, target: str) -> int:
    """Bir ürünün nihai alaka katmanı: ad sezgisi + kategori birlikte."""
    by_name = relevance(name, query)
    by_name = RELEVANCE_RELATED if by_name is None else by_name

    # Kategori yoksa ada güvenilir. Crowdsourced kayıtların kategorisi hiç
    # olmuyor; "hedefe uymadı" diye eleseydik yerel marketleri ana listeden
    # tamamen silerdik — uygulamanın ayırt edici özelliğini.
    if not target or not category:
        return by_name

    if (
        fold(category) == fold(target)
        and mentions(name, query)
        and not _is_derived_product(name, query)
    ):
        return RELEVANCE_HEAD
    return RELEVANCE_RELATED


def product_key(name: str) -> str:
    """Aynı ürünün farklı marketlerdeki satırlarını birleştiren anahtar.

    Kaynak aynı ürünü farklı marketlerde birebir aynı adla döndürüyor ("Yerli
    Muz 1 Kg" beş markette); anahtar yalnız büyük/küçük harfi ve Türkçe
    karakterleri eşitler. Bulanık eşleştirme bilerek yok: yanlış birleştirilen
    iki ürün, ayrı kalan iki üründen çok daha yanıltıcı olur.
    """
    return " ".join(_tokens(name))


def _buckets(items: list[Item]) -> dict[str, list[Item]]:
    """Satırları ürüne göre toplar; her kova ucuzdan pahalıya sıralı."""
    buckets: dict[str, list[Item]] = {}
    for item in items:
        key = product_key(item.name)
        if key:
            buckets.setdefault(key, []).append(item)
    for members in buckets.values():
        members.sort(key=lambda it: it.price_value)
    return buckets


def _bucket_category(members: list[Item]) -> str:
    """Grubun kategorisi: üyelerden ilk dolu olan.

    Aynı ürün farklı marketlerde aynı kategoriyle geliyor; bazı satırlarda alan
    boş kalıyor.
    """
    return next((m.category for m in members if m.category), "")


def _tiered_buckets(items: list[Item], query: str) -> list[tuple[int, list[Item]]]:
    """Her ürün grubunu alaka katmanıyla birlikte döndürür.

    Arama ekranı (`group`) ve sepet (`main_list`) aynı kararı buradan alır;
    iki ayrı yerde hesaplansaydı ekranda "ana liste"de görünen ürünle sepetin
    fiyatladığı ürün zamanla ayrışabilirdi.
    """
    # Sonuçlar kataloğun terimiyle geliyor ("Çöp Torbası"), kullanıcının
    # yazdığıyla değil ("çöp poşeti"). Alaka eşleşmesi ürün adlarına baktığı
    # için sorgu burada da çevrilmeli, yoksa hiçbir ad baş ismi karşılamaz ve
    # her şey "ilgili" olurdu. Çeviri idempotent — iki kez uygulanması zararsız.
    query = synonyms.canonical(query)

    # Hedef kategori tüm sonuç kümesine bakılarak bir kez belirlenir; grup grup
    # hesaplanamaz, çünkü tohum başka bir grubun içindedir.
    target = target_category(items, query)

    # `or` KULLANMA: RELEVANCE_HEAD == 0 ve falsy'dir; `x or RELATED` en
    # alakalı ürünleri sessizce "ilgili"ye düşürüyordu.
    return [
        (_tier(members[0].name, _bucket_category(members), query, target), members)
        for members in _buckets(items).values()
    ]


def main_list(items: list[Item], query: str) -> list[Item]:
    """Arama ekranının ana listesine giren satırlar (alaka katmanı HEAD).

    "muz" sorgusunda Yerli Muz'un bütün marketlerdeki satırları döner; muz
    aromalı süt ve muzlu gofret dönmez. Hiçbir ürün ana listeye girmiyorsa
    boş liste döner: ilgili ürünlere düşmek, aranan şey yerine başka bir şeyi
    fiyatlamak olurdu.
    """
    return [
        item
        for tier, members in _tiered_buckets(items, query)
        if tier == RELEVANCE_HEAD
        for item in members
    ]


def group(items: list[Item], query: str) -> list[dict]:
    """Aynı ürünü tek gruba toplar, alaka ve fiyata göre sıralar.

    Gruplama anahtarı için bkz. `product_key`.
    """
    groups = []
    for tier, members in _tiered_buckets(items, query):
        best = members[0]

        # Görsel: fiyatı en düşük olanınki. Kaynakta bazı satırların görseli boş
        # geliyor, o yüzden ilk dolu olan yedek alınır.
        image = next((m.image for m in members if m.image), "")

        payload = best.to_dict()
        groups.append(
            {
                "name": best.name,
                "image": image,
                "unitPrice": payload["unitPrice"],
                "unit": payload["unit"],
                "bestPrice": best.price,
                "bestMarket": best.source,
                "maxPrice": members[-1].price,
                "marketCount": len(members),
                "relevance": tier,
                "offers": [m.to_dict() for m in members],
            }
        )

    # Önce alaka, sonra fiyat. Alaka eşitken en ucuz ürün üstte kalsın.
    groups.sort(key=lambda g: (g["relevance"], float(g["bestPrice"])))
    return groups
