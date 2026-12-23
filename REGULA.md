# Reguła zamrożona przed sprawdzeniem na nowych danych

Zapisana 23 XII 2026, zanim policzono cokolwiek na raportach od 1 XII 2024.
Wybrana na raportach 2019-01 do 2024-11, jako najlepsza z 479 wariantów (czyli na pewno trochę przeceniona).

**Reguła główna:** 10 minut po publikacji sprawdź kurs. Jeśli od ceny sprzed raportu ruszył się o co najmniej 3%,
wejdź w tę samą stronę (w górę: kup, w dół: shortuj) w pierwszej minucie z obrotem >= 100 tys. $. Wyjdź na zamknięciu najbliższej zwykłej sesji (22:00 w Polsce).

**Reguła druga:** to samo, ale wyjście po 5 sesjach, wynik minus S&P 500.

**Koszty:** połowa spreadu przy wejściu wg arXiv:2601.08962 (0,30% do 5 min po publikacji, 0,15% od 15 min), 0,042% w zwykłej sesji.

**Kiedy uznaję, że działa:** średnia po kosztach > 0 i t > 2 na danych XII 2024 – III 2026 (t liczone z grupowaniem po dniu).
**Kiedy uznaję, że nie wiadomo:** średnia > 0, ale t < 2. **Kiedy padło:** średnia <= 0.

---

# Dopisek przed drugim ślepym testem (23 12 2026, 20:30)

Wynik pierwszego testu (XII 2024 – III 2026, 217 raportów): **−0,04% przed kosztami, −0,29% po. Reguła padła.**

Po fakcie zauważyłem, że w grupie "tech" (AMD INTC AVGO ORCL CRM ADBE QCOM CSCO IBM TXN MU NOW PYPL) działała w obu okresach (+0,83% i +3,06%).
To wybór po obejrzeniu wyników, więc niczego nie dowodzi. Sprawdzam na sezonie X–XII 2026 (świece 5-minutowe z Yahoo, których jeszcze nie pobrałem):

- **A.** ta sama reguła na wszystkich 93 spółkach,
- **B.** ta sama reguła tylko na grupie "tech".

Przy świecach 5-minutowych: publikacja = pierwsza świeca z ruchem >= 1%, sygnał po dwóch świecach (10 min), wejście świecę później.
Kryterium bez zmian: średnia po kosztach > 0 i t > 2. Przy garstce raportów z grupy "tech" test B będzie słaby, niezależnie od wyniku.
