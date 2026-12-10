"""Sepet optimizasyonu: her kalem, her markette doğru ürünle fiyatlanmalı.

Somut hata: "Limon 1 Kg" sepete eklendiğinde Migros'ta 10 TL'lik "Algida
Buzparmak Limon 60 Ml" seçiliyordu. Sepet her markette adı benzeyen en ucuz
satırı alıyor, arama ekranının alaka sıralamasını kullanmıyordu. Yanıtta da
seçilen ürünün değil istenen kalemin adı döndüğü için hata ekranda görünmüyordu.

Arama burada sahte bir katalogla değiştiriliyor: sınanan şey kaynağın ne
döndürdüğü değil, sepetin dönen satırlardan hangisini seçtiği.
"""
import pytest

from app import services
from app.models import Item


def item(name, price, market, category=""):
    return Item(name, price, "", market, category)


@pytest.fixture()
def catalogue(monkeypatch):
    """Kalem adı -> aramanın döndüreceği satırlar."""
    results: dict[str, list[Item]] = {}
    monkeypatch.setattr(services, "search", lambda city, name: results.get(name, []))
    return results


def optimal(basket, name):
    return next(line for line in basket["optimalSplit"]["items"] if line["name"] == name)


def market(basket, name):
    return next(row for row in basket["byMarket"] if row["market"] == name)


LIMON = [
    item("Algida Buzparmak Limon 60 Ml", "10.00", "Migros", "Dondurma"),
    item("Limon 1 Kg", "29.50", "A101", "Meyve"),
    item("Limon 1 Kg", "34.90", "Migros", "Meyve"),
    item("Limon Taze 1 Kg", "39.95", "ŞOK", "Meyve"),
]


def test_exact_product_is_priced_as_itself_not_as_a_cheaper_namesake(catalogue):
    catalogue["Limon 1 Kg"] = LIMON

    basket = services.optimize_basket("tokat", ["Limon 1 Kg"])

    assert market(basket, "Migros")["items"] == [
        {"name": "Limon 1 Kg", "product": "Limon 1 Kg", "price": "34.90"}
    ]
    assert optimal(basket, "Limon 1 Kg") == {
        "name": "Limon 1 Kg",
        "product": "Limon 1 Kg",
        "price": "29.50",
        "market": "A101",
    }


def test_exact_product_ignores_other_products_of_the_same_kind(catalogue):
    """Ürün detayından eklenen ürün o üründür; ŞOK'taki "Limon Taze 1 Kg" başka bir ürün."""
    catalogue["Limon 1 Kg"] = LIMON

    basket = services.optimize_basket("tokat", ["Limon 1 Kg"])

    assert {row["market"] for row in basket["byMarket"]} == {"A101", "Migros"}


def test_exact_match_ignores_case_and_turkish_letters(catalogue):
    catalogue["yerli muz 1 kg"] = [item("Yerli Muz 1 Kg", "79.00", "BİM", "Meyve")]

    line = optimal(services.optimize_basket("tokat", ["yerli muz 1 kg"]), "yerli muz 1 kg")

    assert (line["product"], line["price"]) == ("Yerli Muz 1 Kg", "79.00")


def test_free_term_is_priced_from_the_main_list_not_related_products(catalogue):
    catalogue["muz"] = [
        item("Göynük Muz Aromalı Süt 200 Ml", "16.50", "Hakmar", "Süt"),
        item("Yerli Muz 1 Kg", "79.00", "BİM", "Meyve"),
        item("Yerli Muz 1 Kg", "89.50", "A101", "Meyve"),
    ]

    basket = services.optimize_basket("tokat", ["muz"])

    line = optimal(basket, "muz")
    assert (line["product"], line["market"], line["price"]) == ("Yerli Muz 1 Kg", "BİM", "79.00")
    # Hakmar'da muz yok, yalnız muzlu süt var: sepette yer almamalı.
    assert "Hakmar" not in {row["market"] for row in basket["byMarket"]}


def test_item_with_only_related_results_is_not_found_rather_than_mispriced(catalogue):
    """Taze domates bulunamadıysa salçayı "domates" diye fiyatlamak yanlış olur."""
    catalogue["domates"] = [item("Domates Salçası 830 G", "45.00", "BİM", "Salça")]

    basket = services.optimize_basket("tokat", ["domates"])

    assert optimal(basket, "domates") == {
        "name": "domates",
        "product": None,
        "price": None,
        "market": None,
    }
    assert basket["optimalSplit"]["total"] == 0
    assert basket["byMarket"] == []


def test_market_missing_one_item_is_incomplete(catalogue):
    catalogue["Limon 1 Kg"] = LIMON
    catalogue["Yerli Muz 1 Kg"] = [item("Yerli Muz 1 Kg", "89.50", "A101", "Meyve")]

    basket = services.optimize_basket("tokat", ["Limon 1 Kg", "Yerli Muz 1 Kg"])

    a101, migros = market(basket, "A101"), market(basket, "Migros")
    assert a101["complete"] and a101["total"] == 119.0
    assert not migros["complete"] and migros["foundCount"] == 1
    assert migros["items"][1] == {"name": "Yerli Muz 1 Kg", "product": None, "price": None}


def test_unreadable_price_is_never_the_cheapest(catalogue):
    """`price_value` okunamayan fiyatı 0.0 sayar; sepet onu en ucuz sanmamalı."""
    catalogue["Limon 1 Kg"] = [
        item("Limon 1 Kg", "", "Migros", "Meyve"),
        item("Limon 1 Kg", "34.90", "Migros", "Meyve"),
    ]

    line = optimal(services.optimize_basket("tokat", ["Limon 1 Kg"]), "Limon 1 Kg")

    assert line["price"] == "34.90"
