---
name: wurst-lesson
description: Przygotuj lub zaktualizuj lekcję niemieckiego A1 dla Wurst w Claude Code. Stosuj do planowania slajdów, doboru i pobierania zdjęć z internetu, recenzji w osobnych kontekstach i zapisu zatwierdzonej lekcji JSON wraz z materiałami.
---

# Tworzenie lekcji Wurst

To wersja dla Claude Code. Używaj jej zamiast `.agents/skills/wurst-lesson/SKILL.md`, która jest przeznaczona dla Codexa.

Odszukaj katalog projektu zawierający `docs/syllabus.md`. Przeczytaj syllabus, `docs/lesson-format.md`, część „Tworzenie lekcji w Codexie” z `docs/wurst-spec.md` i rejestr `docs/lesson-progress.md`. Sprawdź zapisane lekcje w `lessons/`, szczególnie te, których treść ma już znać uczeń. Jeśli użytkownik nie wskazał lekcji, wybierz pierwszą brakującą z syllabusa.

Zaplanuj obszerny zestaw fiszek. Zbierz niemieckie słownictwo z całej lekcji, także z przykładów na odwrotach kart, dialogów, poleceń i odpowiedzi. Każde nowe słowo lub stały zwrot powinno mieć fiszkę. Sprawdź, które hasła mają już kartę w poprzednich lekcjach. W przykładach korzystaj ze znanego lub właśnie wprowadzanego słownictwa.

## Plan i pierwsza recenzja

1. Rozpisz po polsku cel i kolejność slajdów. Wskaż nowe słowa, zwroty, wymowę lub gramatykę, przykłady z życia i to, co sprawdzi każde ćwiczenie. Uwzględnij, że uczeń zaczyna od zera. Dla głównego zagadnienia lekcji zaplanuj osobny slajd teoretyczny przed ćwiczeniem, które wymaga zastosowania reguły. Wyjaśnij po polsku, na czym polega dane zjawisko, i pokaż na przetłumaczonym przykładzie, jak uczeń może je rozpoznać.
2. Przekaż plan do niezależnej recenzji w nowym kontekście. Uruchom narzędzie Agent z `subagent_type: "general-purpose"`, nie `fork`, żeby recenzent nie widział historii rozmowy. Daj mu plan, zakres lekcji oraz zwięzły opis wcześniejszego materiału. Poproś, by jako nauczyciel niemieckiego dla polskojęzycznych początkujących ocenił poprawność języka, poziom, kolejność materiału i zgodność z celem. Jeśli osobny kontekst jest niedostępny, zgłoś blokadę przed przedstawieniem planu jako zrecenzowanego.
3. Uwzględnij poprawki i przedstaw użytkownikowi plan tekstowy wraz z decyzjami wymagającymi jego oceny. W odpowiedzi na czacie pokaż pełną treść każdego planowanego slajdu typu `note` w kolejności lekcji. Podaj numer slajdu, tytuł i wszystkie bloki tak, jak przeczyta je uczeń, wraz z przykładami i tłumaczeniami. W podsumowaniu tej fazy zamieść listę „Nowe fiszki” i wymień każde planowane nowe hasło po niemiecku z polskim znaczeniem. Dołącz listę zdjęć opisaną w części „Zdjęcia z internetu”. Poczekaj na akceptację planu i listy zdjęć przed pobieraniem i opracowaniem JSON-a.

## Zdjęcia z internetu

Obrazy do fiszek pobieraj domyślnie z internetu. Claude Code nie ma generatora zdjęć. Prostą ilustrację rysuj kodem tylko wtedy, gdy żadne zdjęcie nie oddaje znaczenia.

1. **Dobór.** Dla każdej fiszki szukaj sceny pasującej do zdania przykładowego. Używaj WebSearch z `allowed_domains`: `pexels.com` i `unsplash.com`, a do tego API Wikimedia Commons. Wybieraj konkretne strony zdjęć, a nie strony wyników. Unsplash+ jest płatny, więc go pomijaj.
2. **Lista do akceptacji.** Przed pobraniem pokaż w planie hasło, link do strony zdjęcia i status praw. Kurs służy do prywatnej nauki, więc użytkownik dopuszcza też zdjęcia z zastrzeżonymi prawami. Wolne licencje mają pierwszeństwo, a zastrzeżone zdjęcia oznacz wyraźnie na liście i w `credit`, żeby dało się je usunąć przed publikacją repozytorium.
3. **Pobieranie.** Po akceptacji pobierz pliki do katalogu roboczego, w szerokości ok. 1000 px:
   - Pexels: `https://images.pexels.com/photos/<ID>/pexels-photo-<ID>.jpeg?auto=compress&cs=tinysrgb&w=1000`
   - Unsplash: `https://unsplash.com/photos/<ID>/download?w=1000`
   - Commons: `thumburl` z API (`prop=imageinfo`, `iiurlwidth=960`), razem z `extmetadata` z autorem i licencją
4. **Ograniczenia serwisów.** Pixabay odrzuca automatyczne pobieranie (403), a strony zdjęć Pexels pokazują kontrolę przeglądarki. Openverse bez konta pozwala na 10 wyszukiwań dziennie. Rób przerwy między zapytaniami do Commons i przerwij po odpowiedzi 429. Nie obchodź blokad ani limitów, tylko wybierz inne źródło.
5. **Oględziny.** Sprawdź typ pliku, złóż arkusz podglądu w Pillow i obejrzyj każde zdjęcie narzędziem Read. Tytuł strony nie wystarcza. Wymień zdjęcia nieczytelne, mylące lub z tekstem sprzecznym z hasłem. Przy datach zaznacz na kalendarzu właściwy dzień. O zamianach powiedz użytkownikowi.
6. **Opis.** Zapisz `altPl` według tego, co widać. W `credit` podaj autora, serwis, licencję, link do strony i ewentualne przeróbki. Jeśli autora nie da się ustalić, podaj serwis i numer zdjęcia, bez zgadywania.

## Lekcja i druga recenzja

1. Opracuj JSON zgodny z aktualnym formatem i przygotuj materiały w katalogu roboczym sesji (scratchpad). Zweryfikuj online przydatne źródła. Zdjęcia pobierz zgodnie z częścią „Zdjęcia z internetu”. Podaj źródła przy podsumowaniu roboczej lekcji.
2. Na fiszce rzeczownika podaj rodzajnik określony i rzeczownik pisany wielką literą. Dodaj użyteczną liczbę mnogą, np. die Suppe → die Suppen. Przymiotnik podaj w formie podstawowej, a końcówkę pokaż w kontekście zdania, gdy wynika to z celu lekcji. Stosuj `textDe` lub `utterances` w słuchaniu. Pole `acceptedIpa` rezerwuj dla pojedynczych słów lub sylab. Przy ćwiczeniach audio sprawdź wymowę wzoru TTS w kontekście.
3. Przekaż drugiemu recenzentowi, czyli nowemu subagentowi `general-purpose`, uzgodniony plan, JSON, materiały i źródła. Poproś o sprawdzenie poprawności niemieckiego, tłumaczeń, naturalności przykładów, wariantów odpowiedzi, poprawności wzorców IPA, jeśli występują, oraz tego, czy zadania ze słuchu wymagają odsłuchu. Porównaj słownictwo gotowej lekcji z listą fiszek i uzupełnij karty dla nowych słów dodanych podczas pisania przykładów. Popraw merytoryczne problemy ustalone w recenzji. Sprawdź parsowanie JSON-a, zgodność pól z formatem, unikalność identyfikatorów, klucz odpowiedzi i istnienie plików zasobów.
4. Przedstaw wersję gotową do zapisu i poczekaj na akceptację użytkownika dla tej wersji. Po zmianie wpływającej na treść lub odpowiedzi ponów właściwą recenzję i przedstaw zaktualizowaną wersję do akceptacji.

## Zapis

Po akceptacji zapisz `lesson.json` i jego obrazy w `lessons/<poziom>/<moduł>/<lekcja>/`, zgodnie z numeracją i układem z dokumentacji. Zachowaj stabilny identyfikator istniejącej lekcji przy aktualizacji. Upewnij się, że po przeniesieniu JSON się parsuje, a ścieżki względne prowadzą do obrazów. Dodaj albo zaktualizuj wpis w `docs/lesson-progress.md` dopiero po skutecznym zapisie. Raportuj użytkownikowi ścieżkę do gotowej lekcji. Nie commituj bez prośby.

Zweryfikuj roboczy katalog lekcji oraz miejsce docelowe przez `wurst.lessons.discover_lessons`. Sprawdź, czy wynik zawiera oczekiwaną lekcję i pustą listę błędów.
