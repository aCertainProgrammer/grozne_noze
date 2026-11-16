import time
from playwright.sync_api import Page, expect

def test_registration(page: Page):
    unique_email = f"ktos_{int(time.time())}@wp.pl"
    firstName = "Piotr"
    lastName = "Kowalski"
    page.goto("/");
    page.locator("#_desktop_user_info").get_by_role("link", name="Zaloguj się").click()
    expect(page).to_have_url("/logowanie?back=https%3A%2F%2Flocalhost%2F")
    page.get_by_role("link", name="Nie masz konta? Załóż je tutaj").click()
    expect(page).to_have_url("/rejestracja")
    page.get_by_label("Pan", exact=True).check()
    page.get_by_label("Imię", exact=True).fill(firstName)
    page.get_by_label("Nazwisko", exact=True).fill(lastName)
    page.get_by_label("E-mail", exact=True).fill(unique_email)
    page.get_by_label("Pole wprowadzania hasła").fill("Password!!123!!")
    page.get_by_label("Akceptuję ogólne warunki użytkowania i politykę prywatności").check()
    page.get_by_label("Wiadomość o przetwarzaniu danych osobowych ").check()
    page.get_by_role("button",name="Zapisz").click()
    expect(page.get_by_role("link",name=firstName + " " + lastName)).to_be_visible()