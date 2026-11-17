import re
import time
from playwright.sync_api import Page, expect

def adding_products(page: Page):
    category_one = "Clothes"
    category_two = "Produkty powiązane"

    page.goto("/")
    page.get_by_role("link", name=category_one).click()
    expect(page).to_have_url("3-clothes")
    #Add products, for example 4
    page.get_by_role("link", name=category_two, exact=True).first.click()
    expect(page).to_have_url("6-accessories")
    #Add products, for example 6

def registration(page: Page):
    unique_email = f"ktos_{int(time.time())}@wp.pl"
    firstName = "Piotr"
    lastName = "Kowalski"
    password = "Password!!123!!"
    conditions = "Akceptuję ogólne warunki użytkowania i politykę prywatności"
    rodo = "Wiadomość o przetwarzaniu danych osobowych "

    page.goto("/");
    page.locator("#_desktop_user_info").get_by_role("link", name="Zaloguj się").click()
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


def test_main(page: Page):
    adding_products(page)
    #registration(page)