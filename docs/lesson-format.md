# Format lekcji JSON

Specyfikacja v1. Jeden plik opisuje jedną lekcję. Każdy wpis w tablicy `slides` odpowiada jednemu slajdowi TUI, a kolejność wpisów wyznacza kolejność nauki.

## Struktura lekcji

| Pole | Typ | Znaczenie |
| --- | --- | --- |
| `version` | liczba całkowita | Wersja formatu. W tym dokumencie `1`. |
| `id` | tekst | Stały identyfikator lekcji, unikalny w kursie. |
| `title` | tekst | Polski tytuł lekcji. |
| `objectivePl` | tekst | Cel lekcji po polsku, opisany jako konkretna umiejętność ucznia. |
| `slides` | tablica obiektów | Co najmniej jeden slajd. |

Każdy slajd ma obowiązkowe pola `id` i `type`. Identyfikator slajdu jest unikalny w obrębie lekcji. Wartość `type` określa zestaw pól slajdu. Pola opisane jako opcjonalne można pominąć. Pola tekstowe są niepuste. Plik zapisujemy w UTF-8, z niemieckimi znakami w tekście.

Typy mogą się powtarzać w dowolnej kolejności. Lekcja może zawierać kilka notatek i fiszek przeplatanych ćwiczeniami. Każdy slajd ma własne `id`, także gdy jego `type` się powtarza.

W module [Słownictwo](vocabulary.md) wszystkie elementy `slides` mają typ `flashcard`. Obowiązują te same pola, w tym obraz, przykład i tłumaczenie. Dla rzeczowników dodajemy używaną w danym znaczeniu liczbę mnogą, np. `die Erdbeere` → `die Erdbeeren`. Przy nazwach substancji takich jak `die Butter` pomijamy liczbę mnogą. Zalecany moment nauki zapisujemy w sylabusie.

## Typy slajdów

### `note` — notatka teoretyczna

Zawiera `title` oraz niepustą tablicę `blocks`. Bloki pojawiają się w podanej kolejności.

| Typ bloku (`type`) | Pola |
| --- | --- |
| `text` | `text` z treścią akapitu. |
| `list` | `items`, niepusta tablica tekstów. |
| `table` | `headers`, niepusta tablica nagłówków. `rows`, niepusta tablica wierszy. Każdy wiersz to tablica tekstów o tej samej długości co `headers`. |

### `flashcard` — fiszka

- `front.pl` to polskie znaczenie, a `front.image` to obraz. Przód pokazuje obie informacje.
- `back.de` to niemieckie słowo lub zwrot. W hasłach rzeczownikowych stosujemy rodzajnik określony (`der`, `die` lub `das`), np. `die Suppe`. W zdaniu przykładowym dobieramy rodzajnik do znaczenia, np. `Eine Suppe, bitte.`
- `back.partOfSpeech` określa rodzaj hasła. Wartości to `noun`, `adjective`, `verb`, `adverb`, `expression` lub `other`.
- `back.example.de` i `back.example.pl` zawierają obowiązkowy przykład użycia w codziennej sytuacji i jego polskie tłumaczenie.
- `back.forms` jest opcjonalne. Odwrotna strona pokazuje wszystkie podane formy.

| Rodzaj hasła | Dopuszczalne pola w `back.forms` |
| --- | --- |
| `noun` | `plural`, np. `die Suppen`. |
| `adjective` | Forma podstawowa w `back.de`, np. `gut`. Opcjonalne `degrees` zawiera `comparative` i `superlative`, np. `besser` i `am besten`. Schemat dopuszcza też `feminine`. Końcówki przymiotnika pokazujemy w przykładach z rzeczownikiem. |
| `verb` | `exampleForm` z odmienioną formą używaną w zdaniu. Bezokolicznik podajemy w `back.de`. |

**Stopniowanie jest dostępne od pierwszej fiszki z przymiotnikiem.** Dodajemy je, gdy dany przymiotnik naturalnie się stopniuje. Formy nieregularne można wpisać wprost, np. `hoch` → `höher` → `am höchsten`. W ćwiczeniach sprawdzamy formy wskazane przez konkretne zadanie.

### `pronunciation` — wymowa

- `targetDe` to tekst, który uczeń widzi i ma powiedzieć.
- `acceptedTranscripts` to opcjonalna niepusta tablica dodatkowych zapisów równoważnych z `targetDe`, np. zapis słowny i cyfrowy tej samej liczby.
- `acceptedIpa` to opcjonalna niepusta tablica dopuszczalnych wymów całej sylaby lub pojedynczego słowa z `targetDe`. Każdy wariant to tekst w IPA, np. `"duː"` dla słowa *du*. Używamy go w zadaniach skupionych na brzmieniu.

Gdy podano `acceptedIpa`, warunkiem zaliczenia jest zgodność rozpoznanych fonemów z jednym z zapisanych wariantów. W tym zadaniu pomijamy `acceptedTranscripts`. W pozostałych zadaniach porównujemy rozpoznany tekst z `targetDe` i `acceptedTranscripts`.

### `translation` — tłumaczenie

`promptPl` to polskie polecenie lub tekst do przetłumaczenia. `answersDe` to niepusta tablica dopuszczalnych odpowiedzi po niemiecku. Jako pierwszy wpisz wariant wzorcowy. W razie wieloznaczności hasła `promptPl` określa kontekst.

### `listening` — słuchanie

`promptPl` zawiera pytanie albo polecenie po polsku. Treść do odsłuchu podajemy w dokładnie jednym z dwóch pól.

| Pole | Znaczenie |
| --- | --- |
| `textDe` | Pojedyncza wypowiedź po niemiecku, przeznaczona do odczytania przez TTS. |
| `utterances` | Uporządkowana tablica co najmniej dwóch wypowiedzi. Każda ma `role`, np. `gość` lub `obsługa`, oraz `textDe` po niemiecku. Ta sama wartość `role` oznacza tę samą osobę w obrębie dialogu. Dialog obejmuje co najmniej dwie role. |

Oba zapisy treści są dostępne w każdym trybie słuchania.

Po poprawnej odpowiedzi aplikacja pokazuje transkrypcję niemiecką i dostępne tłumaczenia. Przy tworzeniu lekcji dodaj `textPl` obok każdego `textDe` na slajdzie słuchania lub w wypowiedzi dialogu. W trybie `respond` zapisz odpowiedzi do wyboru po niemiecku i dodaj ich tłumaczenia w `choices[].textPl`. W trybach `recognize` i `respond` każde zatwierdzenie opcji uruchamia jej odsłuch. Jeśli etykieta jest po polsku, dodaj niemiecką wypowiedź w `choices[].textDe`. Domyślnie TTS czyta `choices[].text`. W trybie `extract` po zaliczeniu ponownie odtwarza się cała wypowiedź lub dialog. Pole `textPl` jest opcjonalne dla zgodności ze starszymi lekcjami.

| Wartość `mode` | Pola do oceny | Przykład |
| --- | --- | --- |
| `recognize` | `choices` i `correctChoiceId` | Rozpoznaj znaczenie usłyszanego powitania. |
| `extract` | `answers`, niepusta tablica dopuszczalnych odpowiedzi tekstowych. Pierwsza to wzór. | Wpisz godzinę odjazdu, np. `08:00` lub `8:00`. |
| `respond` | `choices` i `correctChoiceId` | Wybierz odpowiedź pasującą do pytania kelnera. |

`choices` zawiera od dwóch opcji wzwyż. Każda opcja ma unikalne w obrębie slajdu `id` oraz `text` w języku właściwym dla zadania. `correctChoiceId` wskazuje dokładnie jedną z opcji.

Jeśli zadanie sprawdza rozumienie ze słuchu, odsłuch umieszczamy przed slajdem pokazującym pełną treść wypowiedzi lub dialogu. Można użyć nowych zdań z poznanym wcześniej słownictwem.

## Zapis odpowiedzi

Tablice odpowiedzi zawierają dopuszczalne warianty, w tym równoważne zapisy liczb i godzin. W tłumaczeniu poprawna pisownia jest częścią odpowiedzi, np. `fünf`.

Slajdy `translation` i `listening` mogą zawierać `explanationPl`. To krótkie wyjaśnienie po polsku, dostępne po zatwierdzeniu odpowiedzi. Może wskazywać fragment wypowiedzi, który uzasadnia odpowiedź, albo objaśniać użytą konstrukcję.

## Obrazy

Obraz to obiekt z polem `path`, zawierającym ścieżkę względną wobec pliku lekcji. Ścieżka musi wskazywać plik wewnątrz katalogu lekcji. Obraz ma dodatkowo obowiązkowe `altPl` z krótkim polskim opisem, który można wyświetlić w terminalu. Obrazy zewnętrzne mogą też mieć `credit` z informacją o autorze, źródle i licencji zgodną z warunkami użycia.

## Przykłady

[Kompletna lekcja „W bistro” z ilustracją](../lessons/A1/01-pierwsze-rozmowy/01-w-bistro/lesson.json) pokazuje wszystkie pięć typów slajdów. Poniższe dwa slajdy uzupełniają przykład o pozostałe tryby słuchania.

```json
[
  {
    "id": "powitanie", "type": "listening", "mode": "recognize",
    "textDe": "Guten Tag!", "textPl": "Dzień dobry!",
    "promptPl": "Co mówi rozmówca?",
    "choices": [
      {"id": "wita", "text": "Dzień dobry!", "textDe": "Guten Tag!"},
      {"id": "dziekuje", "text": "Dziękuję!", "textDe": "Danke!"}
    ],
    "correctChoiceId": "wita"
  },
  {
    "id": "rachunek", "type": "listening", "mode": "respond",
    "textDe": "Was möchten Sie?", "textPl": "Co podać?",
    "promptPl": "Wybierz odpowiedź na pytanie.",
    "choices": [
      {"id": "zupa", "text": "Eine Suppe, bitte.", "textPl": "Poproszę zupę."},
      {"id": "zegar", "text": "Es ist drei Uhr.", "textPl": "Jest trzecia."}
    ],
    "correctChoiceId": "zupa"
  }
]
```
