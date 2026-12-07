import re
import time
import random
from playwright.sync_api import Page, expect
from urllib.parse import quote_plus
from pathlib import Path
from urllib.parse import quote_plus, urljoin


def add_products(page: Page):
    added_ids = set()
    categories = ["/19-stale-rdzewne-weglowe", "/10-ksztaty-nozy"]

    for category in categories:
        page.goto(category)
        cards = page.get_by_role("main").get_by_role("article")
        expect(cards.first).to_be_visible()

        candidates = []
        for card in cards.all():
            product_id = card.get_attribute("data-id-product")
            link = card.get_by_role("heading").get_by_role("link")
            href = link.get_attribute("href")
            assert product_id and href, "Brak identyfikatora lub linku produktu"
            candidates.append((product_id, urljoin(page.url, href)))

        added = 0
        for product_id, url in candidates:
            if product_id in added_ids:
                continue

            page.goto(url)
            quantity = 1 if added % 2 == 0 else 2
            stock = page.locator("#product-details [data-stock]")
            button = page.get_by_role("button", name="Dodaj do koszyka")

            if not stock.count() or int(stock.get_attribute("data-stock")) < quantity:
                continue
            if not button.is_enabled():
                continue

            page.get_by_label("Ilość").fill(str(quantity))
            button.click()

            dialog = page.get_by_role("dialog")
            dialog.get_by_role("button", name="Kontynuuj Zakupy").click()
            expect(dialog).to_be_hidden()

            added_ids.add(product_id)
            added += 1
            if added == 5:
                break

        assert added == 5, f"W kategorii {category} dodano tylko {added} z 5 produktów"

    page.get_by_role("link", name="Link do koszyka").click()
    rows = page.get_by_role("listitem").filter(has=page.get_by_role("spinbutton"))
    expect(rows).to_have_count(10)
    return added_ids

def add_random_product(page: Page):
    random_name = "Sakai Tohji"

    search_box = page.get_by_role("textbox",name="Szukaj")
    search_box.fill(random_name)
    expect(search_box).to_have_value(random_name)
    search_box.press("Enter")
    encoded = re.escape(quote_plus(random_name))
    expect(page).to_have_url(re.compile(rf".*/(search|szukaj)\?.*s={encoded}"))
    
    results = page.get_by_role("main").get_by_role("article")
    expect(results.first).to_be_visible()

    random_index = random.randrange(results.count())
    product = results.nth(random_index)
    product.get_by_role("heading").get_by_role("link").click()
    expect(page.get_by_role("heading", level=1)).to_be_visible()
    page.get_by_role("button", name = "Dodaj do koszyka").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.get_by_role("button",name = "Kontynuuj Zakupy").click()
    expect(page.get_by_role("dialog")).to_be_hidden()

    page.get_by_role("link", name="Link do koszyka").click()
    expect(page.get_by_text("15  sztuk ", exact=True)).to_be_visible()

def delete_products(page: Page):
    expect(page).to_have_url(re.compile(r"/koszyk\?action=show$"))

    rows = page.get_by_role("listitem").filter(has=page.get_by_role("spinbutton"))
    expect(rows).to_have_count(11)

    for expected_count in (10, 9, 8):
        rows.first.locator('[data-link-action="delete-from-cart"]').click()
        expect(rows).to_have_count(expected_count)

def registration(page: Page):
    unique_email = f"ktos_{int(time.time())}@wp.pl"
    firstName = "Piotr"
    lastName = "Kowalski"
    password = "Password!!123!!"
    conditions = "Akceptuję ogólne warunki użytkowania i politykę prywatności"
    rodo = "Wiadomość o przetwarzaniu danych osobowych "

    page.get_by_role("link",name="Zaloguj się").first.click()
    expect(page).to_have_url(re.compile(r".*/logowanie.*"))
    page.get_by_role("link", name="Nie masz konta? Załóż je tutaj").click()
    expect(page).to_have_url("/rejestracja")
    page.get_by_label("Pan", exact=True).check()
    expect(page.get_by_label("Pan",exact=True)).to_be_checked()
    page.get_by_label("Imię", exact=True).fill(firstName)
    expect(page.get_by_label("Imię", exact=True)).to_have_value(firstName)
    page.get_by_label("Nazwisko", exact=True).fill(lastName)
    expect(page.get_by_label("Nazwisko", exact=True)).to_have_value(lastName)
    page.get_by_label("E-mail", exact=True).fill(unique_email)
    expect(page.get_by_label("E-mail", exact=True)).to_have_value(unique_email)
    page.get_by_label("Pole wprowadzania hasła").fill(password)
    expect(page.get_by_label("Pole wprowadzania hasła")).to_have_value(password)
    page.get_by_label(conditions).check()
    expect(page.get_by_label(conditions)).to_be_checked()
    page.get_by_label(rodo).check()
    expect(page.get_by_label(rodo)).to_be_checked()
    page.get_by_role("button",name="Zapisz").click()
    expect(page.get_by_role("link",name=firstName + " " + lastName)).to_be_visible()

    page.get_by_role("link",name=firstName + " " + lastName).click()
    expect(page).to_have_url("/moje-konto")
    page.get_by_role("link",name="Informacja").first.click()
    expect(page.get_by_label("Pan", exact=True)).to_be_checked()
    expect(page.get_by_label("Imię", exact=True)).to_have_value(firstName)
    expect(page.get_by_label("Nazwisko", exact=True)).to_have_value(lastName)
    expect(page.get_by_label("E-mail", exact=True)).to_have_value(unique_email)

def complete_order(page: Page):
    adress = "Wojska Polskiego 13"
    city = "Gdańsk"
    postal_number = "80-001"

    page.get_by_role("link", name="Link do koszyka").click()
    expect(page).to_have_url(re.compile(r"/koszyk\?action=show$"))
    page.get_by_role("link",name="PRZEJDŹ DO REALIZACJI ZAMÓWIENIA").click()
    expect(page).to_have_url(re.compile("/zamowienie"))
    page.get_by_label("Adres",exact=True).fill(adress)
    expect(page.get_by_label("Adres",exact=True)).to_have_value(adress)
    page.get_by_label("Kod pocztowy",exact=True).fill(postal_number)
    expect(page.get_by_label("Kod pocztowy",exact=True)).to_have_value(postal_number)
    page.get_by_label("Miasto",exact=True).fill(city)
    expect(page.get_by_label("Miasto",exact=True)).to_have_value(city)
    page.get_by_role("button",name="DALEJ").click()
    expect(page.get_by_text("Odbiór w sklepie", exact=True)).to_be_visible()

    page.get_by_role("radio",name="My carrier").check()
    expect(page.get_by_label("My carrier")).to_be_checked()
    page.get_by_role("button",name="DALEJ").click()

    expect(page.get_by_text("Zapłać gotówką przy odbiorze", exact=True)).to_be_visible()
    page.get_by_label("Zapłać gotówką przy odbiorze").check()

    expect(page.get_by_label("Zapłać gotówką przy odbiorze")).to_be_checked()
    page.get_by_role("checkbox",name="Zgadzam się z warunkami").check()
    expect(page.get_by_label("Zgadzam się z warunkami")).to_be_checked()
    page.get_by_role("button",name="ZŁÓŻ ZAMÓWIENIE").click()
    expect(page.get_by_role("heading", name="Twoje zamówienie zostało potwierdzone")).to_be_visible()

def order_and_invoice_status(page:Page):
    firstName = "Piotr"
    lastName = "Kowalski"
    page.get_by_role("link",name=firstName + " " + lastName).click()
    expect(page).to_have_url(re.compile("/moje-konto"))
    page.get_by_role("link",name="HISTORIA I SZCZEGÓŁY ZAMÓWIEŃ").click()
    expect(page).to_have_url(re.compile("/historia-zamowien"))
    expect(page.get_by_role("cell",name="Oczekiwanie na płatność przy odbiorze")).to_be_visible()

    invoice_link = page.locator('a[href*="pdf-invoice"]')
    expect(invoice_link).to_be_visible()

    invoice_url = urljoin(page.url, invoice_link.get_attribute("href"))
    response = page.request.get(invoice_url)
    expect(response).to_be_ok()
    pdf = response.body()
    invoice_path = Path("artifacts/faktura.pdf")
    invoice_path.parent.mkdir(parents=True, exist_ok=True)
    invoice_path.write_bytes(pdf)


def test_main(page: Page):
    add_products(page)
    add_random_product(page)
    delete_products(page)
    registration(page)
    complete_order(page)
    order_and_invoice_status(page)
