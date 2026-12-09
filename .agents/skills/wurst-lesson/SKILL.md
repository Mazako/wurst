---
name: wurst-lesson
description: Przygotuj lub zaktualizuj lekcję niemieckiego A1 dla Wurst. Stosuj do planowania slajdów, recenzji w osobnych kontekstach i zapisu zatwierdzonej lekcji JSON wraz z materiałami.
---

# Tworzenie lekcji Wurst

Odszukaj katalog projektu zawierający `docs/syllabus.md`. Przeczytaj syllabus, `docs/lesson-format.md`, część „Tworzenie lekcji w Codexie” z `docs/wurst-spec.md` i rejestr `docs/lesson-progress.md`. Sprawdź zapisane lekcje w `lessons/`, szczególnie te, których treść ma już znać uczeń. Jeśli użytkownik nie wskazał lekcji, wybierz pierwszą brakującą z syllabusa.

Zaplanuj obszerny zestaw fiszek. Zbierz niemieckie słownictwo z całej lekcji, także z przykładów na odwrotach kart, dialogów, poleceń i odpowiedzi. Każde nowe słowo lub stały zwrot powinno mieć fiszkę. Sprawdź, które hasła mają już kartę w poprzednich lekcjach. W przykładach korzystaj ze znanego lub właśnie wprowadzanego słownictwa.

## Plan i pierwsza recenzja

1. Rozpisz po polsku cel i kolejność slajdów. Wskaż nowe słowa, zwroty, wymowę lub gramatykę, przykłady z życia i to, co sprawdzi każde ćwiczenie. Uwzględnij, że uczeń zaczyna od zera. Dla głównego zagadnienia lekcji zaplanuj osobny slajd teoretyczny przed ćwiczeniem, które wymaga zastosowania reguły. Wyjaśnij po polsku, na czym polega dane zjawisko, i pokaż na przetłumaczonym przykładzie, jak uczeń może je rozpoznać.
2. Przekaż plan do niezależnej recenzji w nowym kontekście. Użyj subagenta bez historii bieżącej rozmowy i daj mu plan, zakres lekcji oraz zwięzły opis wcześniejszego materiału. Poproś, by jako nauczyciel niemieckiego dla polskojęzycznych początkujących ocenił poprawność języka, poziom, kolejność materiału i zgodność z celem. Jeśli osobny kontekst jest niedostępny, zgłoś blokadę przed przedstawieniem planu jako zrecenzowanego.
3. Uwzględnij poprawki i przedstaw użytkownikowi plan tekstowy wraz z decyzjami wymagającymi jego oceny. W odpowiedzi na czacie pokaż pełną treść każdego planowanego slajdu typu `note` w kolejności lekcji. Podaj numer slajdu, tytuł i wszystkie bloki tak, jak przeczyta je uczeń, wraz z przykładami i tłumaczeniami. W podsumowaniu tej fazy zamieść listę „Nowe fiszki” i wymień każde planowane nowe hasło po niemiecku z polskim znaczeniem. Poczekaj na akceptację planu przed opracowaniem JSON-a.

## Lekcja i druga recenzja

1. Opracuj JSON zgodny z aktualnym formatem i przygotuj materiały w katalogu tymczasowym. Zweryfikuj online przydatne źródła. Ilustracje możesz wygenerować lub dobrać z sieci na licencji pozwalającej na użycie w kursie. Przy cudzym materiale zapisz wymagane informacje o autorze, źródle i licencji w `credit`. Podaj źródła przy podsumowaniu roboczej lekcji.
2. Na fiszce rzeczownika podaj rodzajnik określony i rzeczownik pisany wielką literą. Dodaj użyteczną liczbę mnogą, np. die Suppe → die Suppen. Przymiotnik podaj w formie podstawowej, a końcówkę pokaż w kontekście zdania, gdy wynika to z celu lekcji. Stosuj `textDe` lub `utterances` w słuchaniu. Pole `acceptedIpa` rezerwuj dla pojedynczych słów lub sylab. Przy ćwiczeniach audio sprawdź wymowę wzoru TTS w kontekście.
3. Przekaż drugiemu recenzentowi, również w nowym kontekście, uzgodniony plan, JSON, materiały i źródła. Poproś o sprawdzenie poprawności niemieckiego, tłumaczeń, naturalności przykładów, wariantów odpowiedzi, poprawności wzorców IPA, jeśli występują, oraz tego, czy zadania ze słuchu wymagają odsłuchu. Porównaj słownictwo gotowej lekcji z listą fiszek i uzupełnij karty dla nowych słów dodanych podczas pisania przykładów. Popraw merytoryczne problemy ustalone w recenzji. Sprawdź parsowanie JSON-a, zgodność pól z formatem, unikalność identyfikatorów, klucz odpowiedzi i istnienie plików zasobów.
4. Przedstaw wersję gotową do zapisu i poczekaj na akceptację użytkownika dla tej wersji. Po zmianie wpływającej na treść lub odpowiedzi ponów właściwą recenzję i przedstaw zaktualizowaną wersję do akceptacji.

## Zapis

Po akceptacji zapisz `lesson.json` i jego obrazy w `lessons/<poziom>/<moduł>/<lekcja>/`, zgodnie z numeracją i układem z dokumentacji. Zachowaj stabilny identyfikator istniejącej lekcji przy aktualizacji. Upewnij się, że po przeniesieniu JSON się parsuje, a ścieżki względne prowadzą do obrazów. Dodaj albo zaktualizuj wpis w `docs/lesson-progress.md` dopiero po skutecznym zapisie. Raportuj użytkownikowi ścieżkę do gotowej lekcji.

Zweryfikuj roboczy katalog lekcji oraz miejsce docelowe przez `wurst.lessons.discover_lessons`. Sprawdź, czy wynik zawiera oczekiwaną lekcję i pustą listę błędów.
