-- Strony 1–5 instalatora PrestaShop 8.2 są już powiązane ze stopką
-- i zamówieniami (3 = regulamin). Zachowujemy te identyfikatory.
CREATE TEMPORARY TABLE cms_seed (
    id_cms INT UNSIGNED PRIMARY KEY,
    title VARCHAR(128) NOT NULL,
    slug VARCHAR(128) NOT NULL,
    description VARCHAR(512) NOT NULL,
    body TEXT NOT NULL
) DEFAULT CHARACTER SET utf8mb4;

INSERT INTO cms_seed VALUES
(1, 'Dostawa', 'dostawa',
 'Porównaj dostępne przesyłki kurierskie dla zamówień w sklepie Groźne Noże.',
 '<h2>Kiedy dotrze przesyłka?</h2>
<p>Przy planowaniu dostawy uwzględnij dwa etapy: przygotowanie zamówienia do wysyłki i przewóz paczki. Podane niżej czasy dotyczą przewozu po nadaniu przesyłki. Jeśli wybierasz nóż na prezent, weź pod uwagę oba etapy, szczególnie przed weekendem lub świętem.</p>
<ul><li><strong>Kurier Standard</strong> — przewidywany czas przewozu w Polsce wynosi 2–3 dni robocze od nadania.</li><li><strong>Kurier Express</strong> — przewidywany czas przewozu w Polsce wynosi 1 dzień roboczy od nadania.</li></ul>
<h2>Ile kosztuje dostawa mojego koszyka?</h2>
<p>Dodaj wybrane produkty do koszyka i podaj adres doręczenia. W kroku dostawy zobaczysz przewoźników dostępnych dla tej przesyłki oraz koszt każdej opcji. Możesz zmienić wybór i porównać łączną cenę jeszcze przed złożeniem zamówienia. Jeśli zmienisz adres albo liczbę produktów, sprawdź kwotę ponownie.</p>
<h2>Adres, odbiór i pomoc</h2>
<p>Sprawdź kod pocztowy, numer budynku i lokalu. Przy dostawie do firmy dodaj jej nazwę. Jeśli po zakupie zauważysz błąd w adresie, skontaktuj się ze sklepem i podaj numer zamówienia. Po przekazaniu paczki kurierowi zmiana miejsca doręczenia może już wymagać uzgodnienia z przewoźnikiem.</p>
<p>Jeżeli paczka dotarła uszkodzona, zachowaj opakowanie i w miarę możliwości zrób zdjęcie. Zdjęcie lub protokół ułatwia wyjaśnienie sprawy. Możesz zgłosić uszkodzenie sklepowi również wtedy, gdy nie spisano protokołu przy odbiorze. Procedurę reklamacji znajdziesz na stronie „Regulamin”.</p>'),
(2, 'Polityka prywatności', 'polityka-prywatnosci',
 'Dowiedz się, do czego sklep Groźne Noże używa danych z zamówienia i konta klienta.',
 '<h2>Kto odpowiada za dane i jak się skontaktować?</h2>
<p>Za przetwarzanie danych w związku z zakupami odpowiada sprzedawca prowadzący sklep Groźne Noże. W sprawie danych możesz skorzystać z formularza kontaktowego sklepu. Wskaż adres e-mail powiązany z kontem lub zamówieniem i opisz, czego dotyczy prośba. Nie przesyłaj hasła, numeru karty ani skanu dokumentu tożsamości w zwykłej wiadomości.</p>
<h2>Co dzieje się z danymi podczas zakupów?</h2>
<ul><li><strong>Koszyk i zamówienie.</strong> Wybrane produkty, dane odbiorcy, adres i sposób dostawy pozwalają wycenić przesyłkę, przyjąć zamówienie i doręczyć zakup. Adres e-mail służy do korespondencji o zakupie. Podstawą jest podjęcie działań na Twoje żądanie przed zawarciem umowy oraz jej wykonanie (art. 6 ust. 1 lit. b RODO). Bez danych potrzebnych do wysyłki nie zrealizujemy zamówienia kurierskiego.</li>
<li><strong>Konto klienta.</strong> Jeśli zakładasz konto, przechowujemy dane potrzebne do logowania, zapisane adresy i powiązanie z historią zakupów, aby świadczyć usługę konta (art. 6 ust. 1 lit. b RODO). Zmiana adresu w profilu służy kolejnym zakupom. Korektę danych w już złożonym zamówieniu zgłoś oddzielnie.</li>
<li><strong>Rozliczenia.</strong> Dane nabywcy, kwoty i dokumenty sprzedaży przetwarzamy w celu wykonania obowiązków podatkowych i rachunkowych (art. 6 ust. 1 lit. c RODO). Dane firmy do faktury podawaj wtedy, gdy są potrzebne do wystawienia dokumentu.</li>
<li><strong>Kontakt, zwroty i reklamacje.</strong> Treść zgłoszenia i numer zamówienia pozwalają odnaleźć zakup i udzielić odpowiedzi. W zależności od sprawy podstawą jest wykonanie umowy, obowiązek prawny albo uzasadniony interes administratora polegający na obsłudze korespondencji, dochodzeniu roszczeń lub obronie przed nimi (art. 6 ust. 1 lit. b, c lub f RODO).</li></ul>
<h2>Kto może otrzymać dane?</h2>
<p>Zakres danych zależy od wybranej usługi. Do przewoźnika trafiają dane potrzebne do doręczenia paczki. Przy przelewie bank przetwarza dane związane z rozliczeniem wpłaty. Przy prowadzeniu sklepu z danych mogą korzystać także podmioty obsługujące hosting, pocztę i księgowość, w zakresie potrzebnym do wykonania ich zadań. Numer zamówienia ułatwia wyjaśnienie płatności bez przesyłania pełnego wyciągu bankowego.</p>
<h2>Jak długo zachowujemy informacje?</h2>
<p>Dane konta są potrzebne przez czas świadczenia usługi. Dokumenty rozliczeniowe przechowujemy do upływu terminów wymaganych przez przepisy podatkowe i rachunkowe. Korespondencję dotyczącą zakupu zachowujemy do zakończenia sprawy, a jeśli jest potrzebna do dochodzenia lub obrony roszczeń, do ich przedawnienia lub prawomocnego zakończenia postępowania. Usunięcie konta nie usuwa dokumentów, które nadal musimy przechowywać.</p>
<h2>Pliki cookies i dostęp do danych</h2>
<p>Sklep używa technicznych plików cookies między innymi do obsługi sesji, zapamiętania koszyka i utrzymania logowania podczas przechodzenia między stronami. Możesz usunąć je w przeglądarce. Po usunięciu może być konieczne ponowne zalogowanie albo ponowne dodanie produktów. Zablokowanie cookies sesyjnych może uniemożliwić dokończenie zakupów.</p>
<p>Możesz uzyskać dostęp do danych i ich kopię oraz żądać sprostowania. W przypadkach przewidzianych prawem możesz również żądać usunięcia danych, ograniczenia ich przetwarzania lub przeniesienia. Gdy podstawą przetwarzania jest uzasadniony interes, możesz wnieść sprzeciw z przyczyn związanych ze swoją sytuacją. Możesz też złożyć skargę do Prezesa Urzędu Ochrony Danych Osobowych.</p>'),
(3, 'Regulamin', 'regulamin',
 'Zasady składania zamówień i zgłaszania problemów z zakupami w sklepie Groźne Noże.',
 '<h2>1. Zakres regulaminu i kontakt</h2>
<p>Regulamin określa zasady zakupów noży kuchennych i akcesoriów w sklepie internetowym Groźne Noże, korzystania z konta klienta oraz zgłaszania zwrotów i reklamacji. W sprawie zakupu możesz napisać przez formularz kontaktowy. Podanie numeru zamówienia pomaga odnaleźć transakcję. Jeśli go nie masz, opisz zakup w sposób pozwalający go zidentyfikować.</p>
<h2>2. Informacje o towarze i cenie</h2>
<p>Przed dodaniem produktu do koszyka sprawdź kartę wybranego modelu. Zwróć uwagę na wariant, długość ostrza, gatunek stali, materiał rękojeści i wskazówki pielęgnacyjne, jeśli podano je w opisie. Przy kilku wariantach tego samego modelu sprawdź, który trafił do koszyka. Cena towaru dla konsumenta obejmuje należne podatki. Koszt wybranego sposobu dostawy i łączną kwotę do zapłaty sklep przedstawia przed złożeniem zamówienia.</p>
<h2>3. Złożenie zamówienia</h2>
<p>W koszyku możesz zmienić liczbę sztuk, usunąć produkt lub wrócić do katalogu. Aby zamówić, podaj dane potrzebne do obsługi zakupu, wybierz dostawę i płatność oraz sprawdź podsumowanie. Zamówienie z obowiązkiem zapłaty składasz przez użycie przycisku kończącego zakup. Umowa sprzedaży zostaje zawarta po przyjęciu zamówienia przez sklep. Sklep przekazuje potwierdzenie zawarcia umowy na adres e-mail podany przy zakupie. Zachowaj potwierdzenie i numer referencyjny do późniejszego kontaktu.</p>
<h2>4. Płatność, wysyłka i odbiór</h2>
<p>Metody dostępne dla danego zamówienia są widoczne w koszyku. Przy przelewie posłuż się danymi przypisanymi do zamówienia. Przy pobraniu należność jest płatna przy odbiorze. Informacje o usługach kurierskich i przewidywanym czasie przewozu znajdują się na stronie „Dostawa”. Jeśli przesyłka jest niekompletna, opakowanie naruszone lub produkt uszkodzony, skontaktuj się ze sklepem. Możesz zgłosić reklamację bezpośrednio sprzedawcy.</p>
<h2>5. Odstąpienie od zakupu na odległość</h2>
<p>Konsument może odstąpić od umowy sprzedaży zawartej przez internet w ciągu 14 dni bez podawania przyczyny. Dla pojedynczej przesyłki termin liczy się od objęcia towaru w posiadanie przez konsumenta lub wskazaną przez niego osobę inną niż przewoźnik. Jeżeli jedno zamówienie obejmuje towary dostarczane osobno, termin biegnie od odbioru ostatniego towaru.</p>
<p>Wystarczy wysłać sprzedawcy jednoznaczne oświadczenie przed upływem terminu. Możesz napisać własnymi słowami, wysłać list albo skorzystać z formularza kontaktowego. Przykładowa treść: „Odstępuję od umowy sprzedaży noża kuchennego. Zamówienie nr …, odebrane dnia … . Imię i nazwisko …”. Wskazanie produktu pomaga przy zwrocie części zamówienia. Korzystanie z wzoru jest dobrowolne.</p>
<p>Odeślij towar w ciągu 14 dni od odstąpienia. Bezpośredni koszt odesłania ponosi kupujący. Na czas transportu zabezpiecz ostrze i unieruchom nóż w opakowaniu. Możesz obejrzeć produkt i sprawdzić jego cechy tak, jak w sklepie stacjonarnym. Jeżeli używasz go szerzej, odpowiadasz za wynikające z tego zmniejszenie jego wartości.</p>
<p>Przy odstąpieniu od całej umowy zwracamy zapłatę za towar oraz koszt dostawy do wysokości najtańszego zwykłego sposobu dostarczenia oferowanego przy zakupie. Zwrot następuje w ciągu 14 dni od otrzymania oświadczenia, tą samą metodą płatności, chyba że zgodzisz się na inną bez dodatkowych kosztów. Jeśli nie zaproponowaliśmy odbioru towaru, możemy wstrzymać zwrot do chwili otrzymania rzeczy albo dowodu jej odesłania, zależnie od tego, co nastąpi wcześniej.</p>
<h2>6. Reklamacja towaru</h2>
<p>Sprzedawca odpowiada wobec konsumenta za brak zgodności towaru z umową istniejący przy dostarczeniu i ujawniony w ciągu dwóch lat od tej chwili. Jeśli otrzymasz inny wariant niż zamówiony albo ujawni się wada, podaj nazwę modelu, opisz problem i wskaż oczekiwane rozwiązanie. Możesz dołączyć zdjęcia. Zakup można wykazać między innymi potwierdzeniem zamówienia lub płatności.</p>
<p>Możesz żądać naprawy albo wymiany. Sprzedawca ponosi koszty, w tym koszt odebrania towaru. Jeżeli wybrany sposób jest niemożliwy albo wymaga nadmiernych kosztów, zastosowanie mają zasady określone w ustawie o prawach konsumenta. Możesz żądać obniżenia ceny lub, przy istotnej niezgodności, odstąpić od umowy między innymi wtedy, gdy sprzedawca odmówił doprowadzenia towaru do zgodności, próba naprawy lub wymiany nie rozwiązała problemu albo niezgodność jest na tyle istotna, że uzasadnia takie żądanie od razu. Na reklamację konsumenta odpowiadamy w ciągu 14 dni od jej otrzymania.</p>
<h2>7. Konto klienta i pomoc w sporze</h2>
<p>Do korzystania ze sklepu potrzebujesz przeglądarki internetowej, połączenia z internetem i adresu e-mail do obsługi zamówienia. Konto umożliwia sprawdzanie historii zakupów i zarządzanie adresami. Chroń dane logowania i nie zamieszczaj w formularzach treści bezprawnych. Prośbę o zamknięcie konta lub reklamację działania usługi możesz przesłać przez formularz kontaktowy. Zamknięcie konta nie odbiera praw dotyczących wcześniejszych zakupów.</p>
<p>Jeżeli reklamacja nie rozwiąże sporu, konsument może skorzystać z pomocy miejskiego lub powiatowego rzecznika konsumentów albo zwrócić się do właściwego wojewódzkiego inspektoratu Inspekcji Handlowej w sprawie pozasądowego rozwiązania sporu. Pozostaje także droga sądowa. Z ustawowych uprawnień dotyczących odstąpienia i zgodności towaru korzysta również osoba fizyczna kupująca w związku z działalnością gospodarczą, gdy umowa nie ma dla niej charakteru zawodowego.</p>'),
(4, 'O sklepie', 'o-sklepie',
 'Poznaj ofertę japońskich noży kuchennych i akcesoriów w sklepie Groźne Noże.',
 '<h2>Jaki nóż wybierasz najczęściej z szuflady?</h2>
<p>Ten do siekania cebuli, ten do cienkich plastrów ryby, a może ząbkowany nóż, który radzi sobie ze skórką świeżego chleba? Od tego pytania zaczynamy w Groźnych Nożach. Katalog możesz przeglądać według tego, co chcesz przygotować, kształtu ostrza albo gatunku stali. Każda z tych dróg prowadzi do trochę innego wyboru.</p>
<h2>Gyuto czy Bunka?</h2>
<p>Jeśli chcesz jednym nożem przygotować większość składników obiadu, zajrzyj do kategorii Gyuto. Porównaj długość ostrza z miejscem, jakie masz na desce. Wolisz szersze ostrze do warzyw i wyraźnie zaznaczony czubek do drobnych nacięć? Przyjrzyj się modelom Bunka. Do bochenka z grubą skórką wybierz dział noży do pieczywa, a do przygotowania ryb i sushi zajrzyj do osobnej kategorii poświęconej temu zastosowaniu.</p>
<h2>Stal dopasowana do Twoich przyzwyczajeń</h2>
<p>W katalogu znajdziesz między innymi stale nierdzewne VG-10 i AUS-8 oraz stale węglowe Aogami Super i Shirogami. Jeżeli po gotowaniu wolisz ograniczyć pielęgnację do kilku prostych czynności, zacznij porównanie od modeli nierdzewnych. Jeśli rozważasz stal węglową, sprawdź opis konkretnego ostrza i pamiętaj o jego osuszeniu po pracy. Materiał rdzenia i zewnętrznych warstw może się różnić.</p>
<p>Przy dwóch podobnych modelach porównaj także rękojeść i wymiary. Na małej desce kilka centymetrów długości potrafi mieć większe znaczenie niż różnica w oznaczeniu stali. Jeśli chcesz zapytać o produkt, podaj jego nazwę lub prześlij odnośnik przez formularz kontaktowy i napisz, do czego zamierzasz go używać.</p>'),
(5, 'Formy płatności', 'formy-platnosci',
 'Sprawdź, jak zapłacić za zamówienie w sklepie Groźne Noże.',
 '<h2>Jak wybrać sposób zapłaty?</h2>
<p>Po wskazaniu adresu i dostawy przejdź do kroku płatności. Zobaczysz tam metody dostępne dla danego zamówienia. Sprawdź końcową kwotę obejmującą produkty i wybraną dostawę. Jeżeli wrócisz do koszyka i zmienisz wariant noża, liczbę sztuk lub przewoźnika, przed zatwierdzeniem przeczytaj aktualne podsumowanie.</p>
<h2>Przelew bankowy przed wysyłką</h2>
<ol><li>Wybierz przelew i dokończ składanie zamówienia.</li><li>Odczytaj dane odbiorcy, numer rachunku, walutę i dokładną kwotę z instrukcji dla tego zakupu.</li><li>W tytule przelewu wpisz numer referencyjny zamówienia. Pozwala on przypisać wpłatę również wtedy, gdy płatnik i odbiorca paczki to różne osoby.</li></ol>
<p>Jeżeli potwierdzenie przelewu jest już w banku, a zamówienie nadal oczekuje na płatność, sprawdź numer referencyjny i kwotę. Przed ponowną wpłatą skontaktuj się ze sklepem. Do wyjaśnienia sprawy wystarczą na początek numer zamówienia, kwota i data przelewu.</p>
<h2>Płatność przy odbiorze</h2>
<p>Jeśli koszyk udostępnia pobranie dla wybranej przesyłki, możesz zapłacić przy jej doręczeniu. W tej opcji nie wykonujesz wcześniejszego przelewu. Przygotuj kwotę z podsumowania. Możliwość użycia karty lub gotówki przy doręczeniu zależy od przewoźnika i wyposażenia kuriera.</p>
<h2>Rozliczenie zwrotu</h2>
<p>Jeżeli odstępujesz od umowy, zasady zwrotu wpłaty i kosztu pierwotnej dostawy znajdziesz w regulaminie. Przy zamówieniu pobraniowym możemy uzgodnić z Tobą wygodny sposób przekazania środków. Do wyjaśnienia zwrotu nie potrzebujemy Twojego hasła do banku, kodu autoryzacyjnego ani kodu zabezpieczającego karty.</p>');

START TRANSACTION;
SET @shop = (SELECT MIN(id_shop) FROM ps_shop WHERE active = 1 AND deleted = 0);
SET @pl = (SELECT l.id_lang FROM ps_lang l JOIN ps_lang_shop s USING (id_lang)
           WHERE s.id_shop = @shop AND l.iso_code = 'pl' AND l.active = 1);

INSERT INTO ps_cms (id_cms, id_cms_category, position, active, indexation)
SELECT id_cms, 1, id_cms - 1, 1, 1 FROM cms_seed
ON DUPLICATE KEY UPDATE active = 1, indexation = 1;

INSERT INTO ps_cms_shop (id_cms, id_shop)
SELECT id_cms, @shop FROM cms_seed
ON DUPLICATE KEY UPDATE id_shop = @shop;

INSERT INTO ps_cms_lang (id_cms, id_shop, id_lang, meta_title, head_seo_title,
                         meta_description, meta_keywords, content, link_rewrite)
SELECT id_cms, @shop, @pl, title, title, description, '', body, slug FROM cms_seed
ON DUPLICATE KEY UPDATE meta_title = title, head_seo_title = title,
    meta_description = description, meta_keywords = '', content = body, link_rewrite = slug;
COMMIT;
