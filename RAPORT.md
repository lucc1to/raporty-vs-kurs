# Czy da się zarobić na raportach kwartalnych?

**Nie tak, jak zakładał pomysł.** Kurs naprawdę skacze, często dużo mocniej niż o 3%. Ale zanim wejdziesz, najłatwiejsza część ruchu jest już w cenie, a w którą stronę pójdzie reszta, nie wiadomo.

*Analogia: raport to wystrzał startera, a Ty biegniesz z trybun. Wyścig trwa jeszcze godzinę, tylko nikt Ci nie powie, kto go wygra.*

Klikalna wersja: `aplikacja/index.html` (otwórz dwuklikiem). Zakres: 2622 raporty, 93 spółki, I 2019 – III 2026, świece 1-minutowe z handlem przed sesją i po niej.

## Odpowiedzi

| Pytanie | Odpowiedź |
|---|---|
| Czy wyniki ruszają kursem o 3%? | Mocniej. Typowo 3,9% do zamknięcia sesji: bigtechy 4,6%, banki 2,4%, mniejsze i nerwowe 8,7% |
| Czy to trwa godzinę? | Ruch tak. Przy raportach po sesji po 1 minucie w cenie jest 37% ruchu do otwarcia, po 2 min 46%, po godzinie 77% |
| Czy da się wskoczyć? | Wejście po 2 min, wyjście po godzinie: +0,04% przed kosztami, **−0,41% po** (2287 transakcji) |
| Dobre wyniki = wzrost? | Nie. Prognozę zysku pobiło 81% raportów, a 49% z nich i tak spadło. Pudło kosztuje średnio −3,2% |
| Przychody i koszty? | Prawie nic nie tłumaczą. Wzrost przychodów rok do roku 0,0% różnic w reakcji, koszty 0,1%, zysk wobec prognozy 2,6% |
| Które firmy? | Żadne pewne. Dziesiątka najlepszych do VIII 2022 miała +3,3% na raport, później −0,7% |
| W górę czy w dół? | W górę po 47% raportów, średnio −0,5% |
| Czy ktoś wchodzi przed raportem? | Obrót w ostatnich 5 min jest 1,7 raza większy niż zwykle. Rekord to 3,3 mld $ (Amazon, z aukcją zamknięcia). Ponad 10 mld $ nie przeszło ani razu, nawet w całą godzinę |
| Czy to zdradza kierunek? | Nie: trafność 50,4%. Przy dużym ruchu tuż przed raportem 25 z 49 |
| Czy widać, kto kupuje? | Nie. Na żywo: cena, liczba akcji, giełda. Nazwiska z dokumentów: dyrektorzy po 2 dniach roboczych, Kongres do 45 dni, fundusze 45 dni po kwartale |
| Czy opłaca się ich kopiować? | ETF GURU 12,2% rocznie, GVIP 16,0%, S&P 500 16,1% (od 2019). NANC, czyli Demokraci z Kongresu: 18,6% wobec 17,6% indeksu, ale tylko od 2023 |

## Najważniejsza lekcja: dwa ślepe testy

Na raportach do XI 2024 najlepsza z 479 reguł wyglądała świetnie: *10 minut po raporcie, przy ruchu co najmniej 3%, jedź za ruchem do zamknięcia sesji*. Zapisałem ją w `REGULA.md`, zanim policzyłem resztę.

| Okres | Transakcji | Przed kosztami | Po kosztach | t |
|---|---|---|---|---|
| 2019 – XI 2024, na nich wybrana | 809 | +1,04% | +0,79% | 3,3 |
| XII 2024 – III 2026, nowe | 217 | −0,04% | **−0,29%** | −0,6 |
| X – XII 2026, nowe (świece 5 min) | 39 | +0,33% | +0,14% | 0,1 |

`t` mówi, ile razy wynik jest większy od szumu. Poniżej 2 to nic pewnego.

## Czy są ludzie, którzy wiedzą wcześniej?

Tak, i to jest przestępstwo.

- **Kluszyn (M-13):** handel na raportach wykradzionych z firm, które wysyłają je do SEC. 93 mln $ zysku, [9 lat więzienia](https://www.justice.gov/usao-ma/pr/russian-businessman-sentenced-nine-years-prison-93-million-hack-trade-conspiracy).
- **Westbrook:** według oskarżenia czytał maile szefów spółek. Znał wyniki, a i tak [stracił na 4 z 14 transakcji](https://fortune.com/2024/09/28/uk-man-genealogy-hack-exec-email-stock-market/).
- **Intel, 21 I 2021:** [wyciekła infografika z wynikami](https://www.theregister.com/2021/01/22/intel_q4_2020_earnings/). W danych widać skok obrotu o 15:46 i +3% w trzy minuty. Następnego dnia kurs zamknął się 8% niżej niż przed przeciekiem.

W całej próbie takich śladów jest za mało, żeby dało się z nich korzystać.

## Kiedy raporty

Cztery razy w roku: I–II, IV–V, VII–VIII, X–XI. Najbliższe według Yahoo, czas polski: JPMorgan 14 I 12:46, Netflix 21 I 22:00, Tesla, Meta i Microsoft 27 I po 22:00, Apple 28 I 22:30, Alphabet 3 II, Amazon 4 II, Nvidia 24 II 22:20. Całość w aplikacji.

## Czego to nie rozstrzyga

- 217 raportów to mało. Wynik reguły przed kosztami leży gdzieś między −1,0% a +0,9%, więc małej przewagi nie wykluczam.
- W grupie „tech” (AMD, Intel, Broadcom, Oracle…) reguła trzymała się w pierwszym teście: +3,1% przed kosztami, 47 raportów. W drugim było ich tylko 10 i połowa straciła. Najwyżej do obserwacji na sucho.
- Nie miałem prognoz przychodów ani zapowiedzi zarządu na kolejny kwartał.
- Świece pochodzą z amatorskiego zbioru. Wolumen Apple zgadza się z Yahoo co do 2%, reszty tak nie sprawdzałem.
- Koszty to mediana spreadu z [pracy naukowej](https://arxiv.org/abs/2601.08962) na najpłynniejszych spółkach. Na mniejszych jest drożej. Podatku i przewalutowania nie liczyłem.

To nie jest porada inwestycyjna.

## Jak to odpalić od nowa

```
uv run python pobierz_sec.py && uv run python pobierz_minuty.py     # ok. godziny pobierania
uv run python pobierz_yahoo.py && uv run python pobierz_yahoo_braki.py && uv run python pobierz_wyniki.py
uv run python zdarzenia.py && uv run python zdarzenia.py nazywo
uv run python analiza.py && uv run python swiezy_test.py && uv run python eksport.py
```

Folder `data/` można skasować, aplikacja działa bez niego.
