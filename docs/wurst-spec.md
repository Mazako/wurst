# Wurst — specyfikacja techniczna

Format lekcji v1

Wurst to aplikacja terminalowa w Pythonie do nauki niemieckiego od zera do A1. Uczeń otwiera lekcję z menu, przechodzi przez jej slajdy i zalicza wszystkie ćwiczenia. Codex przygotowuje treść lekcji za pomocą skilla, a Wurst odczytuje zatwierdzone pliki.

- [Syllabus](syllabus.md) określa kolejność, cele i zakres lekcji.
- [Słownictwo A1](vocabulary.md) określa zakres opcjonalnych zestawów fiszek i ich powiązania z kursem głównym.
- [Format lekcji JSON](lesson-format.md) definiuje pola wszystkich typów slajdów.
- [Sprawdziany po kursie](evaluation.md) zawierają zewnętrzne materiały do oceny postępów.

## Tworzenie lekcji w Codexie

1. **Plan tekstowy.** Codex wybiera wskazaną lekcję z syllabusa i rozpisuje jej cel, kolejność slajdów, słownictwo, zagadnienia wymowy lub gramatyki i zadania. Plan jest po polsku i zawiera przykładowe zwroty po niemiecku.
2. **Niezależne review planu.** Recenzent w osobnym kontekście przyjmuje rolę nauczyciela niemieckiego prowadzącego osobę początkującą. Dostaje zakres lekcji, potrzebny kontekst z wcześniejszych lekcji i sam plan. Sprawdza poziom trudności, kolejność materiału oraz to, czy ćwiczenia sprawdzają deklarowany cel. Główny Codex nanosi poprawki i przedstawia użytkownikowi zrecenzowany plan. Uwagi użytkownika są uwzględniane przed opracowaniem treści.
3. **Roboczy JSON i materiały.** Codex rozwija plan w lekcję zgodną z formatem, w tym w notatki gramatyczne tam, gdzie przewiduje je syllabus. Wyszukuje źródła i pasujące obrazy z licencją pozwalającą na użycie w kursie. Obraz można też wygenerować. Przy obrazie z sieci `credit` zawiera informacje wymagane przez licencję. JSON i obrazy pozostają robocze do decyzji użytkownika.
4. **Niezależne review gotowej lekcji.** Drugi recenzent w osobnym kontekście dostaje plan, JSON, format i źródła. Sprawdza niemiecki, naturalność przykładów, poprawne warianty odpowiedzi, zgodność z poziomem oraz to, czy słuchanie nie zdradza wcześniej treści zadania. Codex sprawdza też strukturę danych i dostępność zasobów, poprawia wykryte problemy i pokazuje użytkownikowi gotową lekcję do akceptacji.
5. **Zapis po akceptacji.** Codex zapisuje zaakceptowany JSON wraz z obrazami w katalogu danej lekcji. Po zmianach merytorycznych skontrolowanych w review użytkownik akceptuje aktualną wersję przed zapisem.

Układ katalogów to `lessons/<poziom>/<moduł>/<lekcja>/lesson.json`, np. `lessons/A1/01-pierwsze-rozmowy/01-w-bistro/lesson.json`. Obrazy w `media/` są obok pliku lekcji. Numery katalogów ustalają kolejność modułów i lekcji, a stałe `id` z JSON-a identyfikują lekcję w postępach. Lekcje ze starszego układu bez katalogu poziomu są wczytywane jako A1.

## Opcjonalny moduł Słownictwo · plan

Zestawy trafią do osobnego modułu na końcu listy A1, np. S10 do `lessons/A1/09-slownictwo/10-owoce/lesson.json` z ID `slownictwo-owoce`. Numer katalogu ustala miejsce na liście. Uczeń może wybrać dowolny zestaw od początku A1. Na odwrocie fiszki uczeń ma móc odsłuchać hasło i zdanie przykładowe. Klawisz `g` ma uruchamiać grę dla wskazanego zestawu lub całego modułu.

Przy przygotowaniu zestawu stosujemy te same etapy recenzji i akceptacji. W planie podajemy cel, lekcję odniesienia, nowe hasła z tłumaczeniami oraz osobno hasła znane. Wybieramy zwykle 15–25 kart. Krótszy zestaw wystarczy, gdy kolejne słowa byłyby rzadkie lub wykraczały poza temat. Przykłady wykorzystują konstrukcje znane po wskazanej lekcji i słowa z kursu głównego lub bieżącego zestawu. Uczeń może pominąć dowolną paczkę, więc kolejne lekcje główne wprowadzają potrzebne im słowa samodzielnie.

W obrębie zestawu każde znaczenie występuje raz. Dla pełnego obrazu tematu można powtórzyć kartę z kursu głównego, np. *der Apfel* z 3.3 w S10. Zachowujemy zgodność tłumaczenia i form. Zaliczenie zestawu zapisujemy pod jego własnym ID. [Rejestr](lesson-progress.md) liczy opublikowane zestawy osobno od lekcji głównych. Wspólne śledzenie znajomości hasła w różnych lekcjach pozostaje pomysłem na dalszy rozwój.

## Aplikacja i nawigacja

- **Menu główne.** Wurst pokazuje dostępne poziomy, tryby fiszek i narzędzia freestyle. Po wyborze poziomu wyświetla jego moduły, a po wyborze modułu jego lekcje. Klawisze ↑ i ↓ zmieniają wybór, → lub Enter otwiera pozycję, a ← lub Esc wraca do poprzedniego widoku. Ukończone lekcje mają oznaczenie ✓. Klawisz R odświeża lekcje z dysku.
- **Lekcja.** Aplikacja waliduje JSON i wczytuje slajdy w kolejności z tablicy `slides`. Pokazuje numer slajdu, tytuł lekcji i dostępne akcje. Można wrócić do wcześniejszego slajdu albo wyjść do menu. Naprzód można przejść po przeczytaniu notatki, obejrzeniu obu stron fiszki lub zaliczeniu ćwiczenia.
- **Błędy danych.** Komunikat wskazuje nazwę pliku i problem. Wadliwa lekcja nie blokuje otwierania pozostałych.

Do budowy TUI używamy **Textual**. Menu lekcji opieramy na `ListView`, odpowiedzi tekstowe na `Input`, a tabele na `DataTable`. Ekrany i wygląd definiujemy przez komponenty Textual i arkusz TCSS. Synteza i rozpoznawanie działają jako zadania w tle, żeby interfejs zachował responsywność. [Textual – biblioteka komponentów](https://textual.textualize.io/widget_gallery/) · [Textual – zadania w tle](https://textual.textualize.io/guide/workers/)

Obrazy fiszek wyświetlamy w Kitty przez `TGPImage` z biblioteki `textual-image`. Próba w Kitty obejmie osadzenie obrazu obok tekstu, zmianę rozmiaru okna oraz usunięcie obrazu przy odwróceniu fiszki i opuszczeniu slajdu. [textual-image – obsługa Kitty](https://github.com/lnqs/textual-image) · [Kitty – protokół grafiki](https://sw.kovidgoyal.net/kitty/graphics-protocol/)

## Renderery slajdów

| Typ | Co widzi i robi uczeń | Warunek przejścia dalej |
| --- | --- | --- |
| `note` | Czyta polski tekst, listy i tabele. Może przewinąć dłuższą notatkę. | Wybiera „Dalej”. |
| `flashcard` | Widzi polskie znaczenie i obraz z protokołu Kitty. Odwraca fiszkę, żeby zobaczyć niemieckie hasło, dodatkowe formy i zdanie z tłumaczeniem. | Otwiera odwrotną stronę i wybiera „Dalej”. |
| `pronunciation` | Czyta tekst, może odsłuchać wzór i nagrywa własną wypowiedź. Może odsłuchać swoją próbę i zobaczyć wynik rozpoznania. | Rozpoznany tekst pasuje do `targetDe` lub `acceptedTranscripts`. W zadaniach z `acceptedIpa` zaliczamy zgodność głosek. |
| `translation` | Czyta polskie polecenie i wpisuje odpowiedź po niemiecku. | Odpowiedź pasuje do jednego z wariantów `answersDe`. |
| `listening` | Odtwarza pojedynczą wypowiedź lub dialog. W trybach `recognize` i `respond` wybiera odpowiedź, a w `extract` wpisuje usłyszaną informację. Odsłuch można powtórzyć. | Wybrana opcja ma identyfikator `correctChoiceId` albo wpisana odpowiedź pasuje do `answers`. |

Tłumaczenia i odpowiedzi wpisywane w słuchaniu muszą zgadzać się z wariantem zapisanym w lekcji. Aplikacja toleruje wielkość liter, nadmiarowe spacje, typ apostrofu oraz kropkę, wykrzyknik lub pytajnik na końcu. Umlauty pozostają znaczące. Normalizacja przez `casefold()` zrównuje ß z ss. Przy błędzie uczeń dostaje wskazówkę, w tym `explanationPl`, jeśli je podano, i może ponowić próbę. Błąd odtwarzania lub nagrania pozwala spróbować ponownie albo wrócić do menu.

## Głos i dźwięk

Synteza, rozpoznawanie i ocena wymowy działają wyłącznie lokalnie na Macu. Wagi modeli i próbki głosów przygotowujemy przed pierwszym użyciem. Po tej konfiguracji cały kurs działa bez internetu, także przy syntezie nowego tekstu. Nagrania ucznia pozostają na urządzeniu.

**TTS lokalnie.** Aplikacja używa modelu **Qwen3-TTS 1.7B na `mlx-audio`**. `VoiceDesign` tworzy próbki fikcyjnych głosów męskich i żeńskich, które wersja `Base` może później wykorzystywać jako stałe wzorce. Zatwierdzimy głosy po odsłuchu niemieckich par takich jak *bieten–bitten*, samogłosek z umlautem, liczb, godzin i krótkich dialogów. Sprawdzimy wymowę, rozróżnialność głosów i czas generowania na Macu. [Qwen3-TTS – wersje modeli i ponowne użycie głosu](https://github.com/QwenLM/Qwen3-TTS) · [mlx-audio – Qwen3-TTS na Apple Silicon](https://github.com/Neywa-Labs/mlx-audio/tree/main/mlx_audio/tts/models/qwen3_tts)

Tekst do syntezy pochodzi z `textDe`, kolejnych wypowiedzi dialogu albo `targetDe`. Głosy zmieniają się między zadaniami. W dialogu każda rola zachowuje swój głos, a różne role mają różne głosy. Model i głosy definiuje konfiguracja aplikacji. Wygenerowany dźwięk zapisujemy w lokalnej pamięci podręcznej zależnie od modelu, tekstu, głosu oraz treści i nagrania próbki referencyjnej.

**STT.** Docelowy sprzęt to MacBook Air z Apple M4 i 24 GB pamięci. Lekcje i STT freestyle używają lokalnego Qwen3-ASR-1.7B w wersji 8-bit przez `mlx-audio`. Model dostaje nagranie i informację o języku niemieckim. W lekcji aplikacja porównuje wynik z dopuszczonymi odpowiedziami. [Model MLX](https://huggingface.co/mlx-community/Qwen3-ASR-1.7B-8bit)

Uczeń sam rozpoczyna i kończy nagranie. Podczas syntezy, odtwarzania i rozpoznawania TUI pokazuje aktualny stan i pozwala przerwać operację lub wrócić do menu.

## Ćwiczenia mówienia i wymowy

Na slajdzie mówienia tekst z `targetDe` służy jako wzór do odsłuchu. Uczeń mówi ten zwrot do mikrofonu. Domyślnie aplikacja pokazuje transkrypcję i porównuje ją z `targetDe` i `acceptedTranscripts`, ujednolicając zapis typograficzny. Zgodny wynik zalicza ćwiczenie. Przy innym lub pustym wyniku uczeń może ponowić nagranie.

Slajdy z `acceptedIpa` i tryb Phonem freestyle używają lokalnego modelu wav2vec2. Aplikacja porównuje kandydatów dekodera CTC ze wzorcami pojedynczej sylaby lub słowa zapisanymi w lekcji. Wynik zależy również od jakości rozpoznania. [Model rozpoznawania fonemów](https://huggingface.co/facebook/wav2vec2-xlsr-53-espeak-cv-ft)

```mermaid
flowchart TD
    A["targetDe"] --> B["Lokalny TTS odczytuje wzór"]
    A --> C["Uczeń nagrywa wypowiedź"]
    C --> D{"Czy slajd ma acceptedIpa?"}
    D -->|"Tak"| E["Lokalny model wav2vec2 rozpoznaje głoski"]
    D -->|"Nie"| F["Qwen3-ASR rozpoznaje tekst"]
    E --> G{"Czy wynik pasuje do wzorca?"}
    F --> G
    G -->|"Tak"| H["Zaliczone"]
    G -->|"Nie lub pusty wynik"| I["Pokaż wynik i poproś o powtórkę"]
```

Różnice między głoskami, np. *bieten–bitten*, ćwiczymy też w zadaniach ze słuchu. Można odsłuchać wzór kilka razy przed wybraniem odpowiedzi.

## Zapis ukończonych lekcji

`data.json` zawiera wersję formatu postępu i listę ukończonych identyfikatorów lekcji. Aplikacja zapisuje ukończenie po ostatnim slajdzie, gdy wszystkie ćwiczenia w danej sesji są zaliczone. Powtórne ukończenie tej samej lekcji nie dopisuje duplikatu. Częściowo ukończoną lekcję można zacząć ponownie od początku.

Plik postępu znajduje się w `.wurst/data.json`. Przy uruchomieniu aplikacja przenosi `data.json` z katalogu projektu, jeśli zapis w nowym miejscu jeszcze nie istnieje. Zapis zastępuje poprzednią wersję dopiero po utworzeniu kompletnego pliku tymczasowego w tym samym katalogu. Nieczytelny plik powoduje komunikat i zostaje zachowany do odzyskania danych.

## Próba przed rozbudową kursu

Pierwszy test ma przejść cały obieg na jednej lekcji „W bistro” z pięcioma typami slajdów. Odbiór obejmuje otwarcie lekcji z menu w Kitty, obrót fiszki z obrazem, odsłuch dialogu z różnymi głosami, ponawianie błędnej odpowiedzi bez przejścia dalej, sprawdzenie prób głosowych oraz widoczne oznaczenie ukończenia po ponownym uruchomieniu aplikacji.

Po przygotowaniu modeli wykonujemy próbę bez połączenia z internetem. Wurst ma wygenerować odsłuch spoza pamięci podręcznej i rozpoznać nowy zwrot z mikrofonu.
