package com.marketrehberim.ui.adapter

/**
 * Sepet satırının alt yazısı: hangi market, gerektiğinde hangi ürün.
 *
 * Kullanıcı sepete serbest bir terim yazdıysa ("süt") sunucu onu bir ürüne
 * çözüyor ("Pınar Süt 1 L"). Satırda yalnız terim yazsaydı hangi ürünün
 * fiyatlandığı görünmez, yanlış bir eşleşme fark edilmeden toplama girerdi.
 * Ürün detayından eklenen kalemde ürünün adı zaten başlıkta yazıyor; alt
 * yazıda tekrarlanmaz.
 *
 * Android bağımlılığı yok; adaptörden ayrı tutulması doğrudan test edilebilsin diye.
 */
object BasketLineLabel {

    private const val SEPARATOR = " · "

    fun subtitle(market: String, requested: String, product: String?): String {
        val resolved = product?.trim().orEmpty()
        val sameAsRequested = resolved.equals(requested.trim(), ignoreCase = true)
        return if (resolved.isEmpty() || sameAsRequested) market else market + SEPARATOR + resolved
    }
}
