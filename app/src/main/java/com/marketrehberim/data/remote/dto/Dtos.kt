package com.marketrehberim.data.remote.dto

import com.marketrehberim.data.model.Item

/** GET /cities */
data class CityDto(
    val key: String,
    val label: String,
)

/** GET /markets/<city> */
data class MarketsDto(
    val national: List<String> = emptyList(),
    val local: List<String> = emptyList(),
)

/** POST /prices — crowdsourced fiyat gönderimi (OCR sonucu) */
data class PriceSubmission(
    val city: String,
    val market: String,
    val name: String,
    val price: String,
    val image: String? = null,
)

/** POST /basket/optimize isteği */
data class BasketRequest(
    val city: String,
    val items: List<String>,
)

/** POST /basket/optimize yanıtı */
data class BasketResponse(
    val byMarket: List<MarketBasket> = emptyList(),
    val optimalSplit: OptimalSplit = OptimalSplit(),
)

data class MarketBasket(
    val market: String,
    val total: Double,
    val foundCount: Int,
    val totalCount: Int,
    val complete: Boolean,
    val items: List<BasketLine> = emptyList(),
)

data class BasketLine(
    val name: String,
    val price: String?,
    /** O markette fiyatlanan ürünün adı; bulunamadıysa ya da eski sunucuda null. */
    val product: String? = null,
)

data class OptimalSplit(
    val items: List<OptimalLine> = emptyList(),
    val total: Double = 0.0,
)

data class OptimalLine(
    val name: String,
    val market: String?,
    val price: String?,
    /**
     * Fiyatlanan ürünün gerçek adı. `name` kullanıcının sepete yazdığı kalem
     * ("süt"); hangi ürünün seçildiği yalnız burada görünür.
     */
    val product: String? = null,
)

/**
 * GET /barcode/<city>/<code>
 *
 * Düz liste değil nesne dönüyor: `/search` bir sorgu metniyle çağrılır, istemci
 * ne aradığını bilir. Barkodda bilmiyor — ekranda "şu ürünü okudum" diyebilmesi
 * için çözümlenen ad da gerekiyor.
 */
data class BarcodeResponse(
    val barcode: String,
    val product: String,
    val items: List<Item> = emptyList(),
)

/** GET /history/<market>/<itemName> */
data class HistoryPoint(
    val price: String,
    val date: String,
)

/**
 * GET /products/<city>/<name> — aynı ürünü tek satırda toplayan grup.
 *
 * Arama sonucu iki eksende karışık geliyordu: hangi ürün (muz / muzlu gofret) ve
 * hangi market (aynı muz beş markette). Bu tip birinci ekseni satır, ikincisini
 * satırın içeriği yapar.
 *
 * @param relevance 0 = sorgunun asıl hedefi ("Yerli Muz"), 1 = yalnızca ilgili
 *   ("Muz Aromalı Süt"). Liste bu ayrımla iki bölüme ayrılır.
 * @param offers marketlerin teklifleri, ucuzdan pahalıya.
 */
data class ProductGroup(
    val name: String,
    val image: String = "",
    val unitPrice: String? = null,
    val unit: String? = null,
    val bestPrice: String,
    val bestMarket: String,
    val maxPrice: String,
    val marketCount: Int,
    val relevance: Int,
    val offers: List<Item> = emptyList(),
) {
    val bestPriceValue: Double get() = bestPrice.toDoubleOrNull() ?: Double.MAX_VALUE

    /**
     * Sıralama ve "EN UCUZ" rozeti için karşılaştırma anahtarı: birim fiyat
     * (₺/kg, ₺/L) varsa o, yoksa paket fiyatı.
     *
     * Paket fiyatıyla karşılaştırınca 350 gr havuç (32,90 ₺ → 94 ₺/kg) rozeti
     * 1 kg havuçtan (35 ₺ → 35 ₺/kg) çalıyordu; kullanıcı "en ucuz" diye
     * kilosu üç kat pahalı ürünü görüyordu.
     */
    val comparablePriceValue: Double
        get() = unitPrice?.toDoubleOrNull() ?: bestPriceValue

    /** Detaya geçerken taşınan kayıt: grubun en ucuz teklifi. */
    val cheapestOffer: Item?
        get() = offers.minByOrNull { it.priceValue }
}

/** Item -> crowdsourced gönderim gövdesi dönüşümü için yardımcı. */
fun Item.toSubmission(city: String): PriceSubmission =
    PriceSubmission(city = city, market = from, name = name, price = price, image = image)
