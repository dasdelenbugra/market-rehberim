package com.marketrehberim.ui.adapter

import org.junit.Assert.assertEquals
import org.junit.Test

class BasketLineLabelTest {

    @Test
    fun `serbest terim fiyatlanan urunle birlikte gosterilir`() {
        assertEquals("BİM · Pınar Süt 1 L", BasketLineLabel.subtitle("BİM", "süt", "Pınar Süt 1 L"))
    }

    @Test
    fun `detaydan eklenen urunun adi tekrar yazilmaz`() {
        assertEquals("A101", BasketLineLabel.subtitle("A101", "Limon 1 Kg", "Limon 1 Kg"))
    }

    /** Türkçe büyük İ ile küçük i aynı harf sayılmalı; yoksa ad boşuna tekrarlanır. */
    @Test
    fun `buyuk kucuk harf farki ayni urun sayilir`() {
        assertEquals("BİM", BasketLineLabel.subtitle("BİM", "YERLİ MUZ 1 KG", "Yerli Muz 1 Kg"))
    }

    /** Ürün adını göndermeyen eski sunucu sürümünde satır eskisi gibi kalır. */
    @Test
    fun `urun adi yoksa yalniz market yazar`() {
        assertEquals("ŞOK", BasketLineLabel.subtitle("ŞOK", "süt", null))
        assertEquals("ŞOK", BasketLineLabel.subtitle("ŞOK", "süt", "  "))
    }
}
