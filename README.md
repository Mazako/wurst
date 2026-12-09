# Wurst

Terminalowy kurs niemieckiego A1 z polskimi objaśnieniami. Pierwsza lekcja rozgrywa się w bistro. Obejmuje fiszkę, krótki dialog, samodzielne zamówienie i nagranie własnej wypowiedzi. Kolejne moduły opisuje [plan kursu](docs/syllabus.md).

![Menu niemieckiego kursu Wurst](docs/assets/menu.svg)

## Pierwsza lekcja · W bistro

W menu wybierz **A1 → Pierwsze rozmowy → W bistro · pierwsze zamówienie**. Klawisze `↑` i `↓` zmieniają wybór, `→` lub `Enter` otwiera pozycję, a `←` lub `Esc` wraca o jeden poziom. Skrót `f` otwiera fiszki z podświetlonej lekcji. [Plik pierwszej lekcji](lessons/A1/01-pierwsze-rozmowy/01-w-bistro/lesson.json)

1. Przeczytaj, jak się przywitać i poprosić o zupę.

   ![Pierwsze zamówienie w bistro](docs/assets/rozmowa.svg)

2. Przeczytaj regułę i zapamiętaj rzeczownik razem z rodzajnikiem *die*.

   ![Notatka o rodzajniku i wymowie](docs/assets/notatka.svg)

3. Przypomnij sobie niemieckie słowo oznaczające zupę. Odwróć fiszkę, aby sprawdzić odpowiedź i odsłuchać wymowę.

   ![Przód fiszki ze słowem „zupa”](docs/assets/fiszka.svg)

4. Posłuchaj dialogu i wpisz po polsku, co zamawia gość.

   ![Ćwiczenie ze słuchania](docs/assets/sluchanie.svg)

5. Wpisz po niemiecku, jak poprosisz o zupę.

   ![Ćwiczenie z tłumaczenia zamówienia](docs/assets/tlumaczenie.svg)

6. Włącz nagrywanie i powiedz „Eine Suppe, bitte”.

   ![Ćwiczenie z nagrywaniem wypowiedzi](docs/assets/wymowa.svg)

## Tryby freestyle i fiszki

W menu głównym wybierz jeden z trybów dostępnych poza lekcjami. Tryb fiszek i Gra w fiszki korzystają z kart ze wszystkich wczytanych lekcji.

- **TTS freestyle** — wpisz dowolny tekst po niemiecku i naciśnij `Enter` lub wybierz **Odczytaj**. Wurst losuje głos przy każdym wejściu do trybu i używa go do wszystkich odczytów aż do powrotu do menu. Dźwięk jest generowany na bieżąco i odtwarzany z pamięci.
- **STT freestyle** — wybierz **Nagraj**, powiedz coś po niemiecku i wybierz **Zakończ nagranie**. Na ekranie pojawi się transkrypcja Twojej wypowiedzi.
- **Phonem freestyle** — nagraj wypowiedź po niemiecku, aby zobaczyć rozpoznane fonemy w zapisie IPA wraz z ocenami względnymi.
- **Tryb fiszek** — przypomnij sobie niemieckie hasło, odwróć kartę i odsłuchaj wymowę.
- **Gra w fiszki** — wpisuj po niemiecku hasła z potasowanej talii i zatwierdzaj je klawiszem `Enter`. Po błędzie zobaczysz poprawną odpowiedź, a karta wróci na koniec kolejki. Runda kończy się, gdy poprawnie odpowiesz na wszystkie karty.

## Wymagania

Do pełnego kursu potrzebujesz **macOS na Macu z Apple Silicon**, terminala **Kitty**, narzędzia **uv** i mikrofonu. Kitty wyświetla zdjęcia na fiszkach, a lokalne modele mowy korzystają z Apple Silicon.

## Uruchomienie w Kitty

Przy pierwszym uruchomieniu przygotuj środowisko i modele głosowe.

```sh
./run.sh setup-audio
./run.sh
```

Przy kolejnych uruchomieniach wystarczy `./run.sh`. Menu wczytuje lekcje z `lessons/<poziom>/<moduł>/<lekcja>/lesson.json`. Stan materiałów znajdziesz w [rejestrze lekcji](docs/lesson-progress.md). Postęp ucznia zapisuje się lokalnie w `.wurst/data.json`.

Konfiguracja pobiera kilka GB wag i generuje próbki głosów w `.wurst/`. Po przygotowaniu modeli synteza i rozpoznawanie działają lokalnie. Przy pierwszym nagraniu macOS może poprosić o dostęp do mikrofonu dla terminala.

Postęp konfiguracji audio, komunikaty diagnostyczne i wyjście standardowe aplikacji trafiają do `.wurst/textual.log`.

## Modele mowy

| Model | Zastosowanie |
| --- | --- |
| [Qwen3-TTS 1.7B VoiceDesign · 8-bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit) | Podczas konfiguracji tworzy z opisów cztery niemieckojęzyczne próbki głosu. |
| [Qwen3-TTS 1.7B Base · 8-bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit) | Na podstawie tekstu i próbki głosu generuje nagrania do lekcji i odczytuje tekst wpisany w trybie TTS freestyle. Każdy rozmówca zachowuje swój głos w obrębie dialogu. |
| [Qwen3-ASR 1.7B · 8-bit](https://huggingface.co/mlx-community/Qwen3-ASR-1.7B-8bit) | Rozpoznaje niemieckie wypowiedzi w zadaniach z transkrypcją oraz w trybie STT freestyle. |
| [wav2vec2 XLSR-53 eSpeak](https://huggingface.co/facebook/wav2vec2-xlsr-53-espeak-cv-ft) | Rozpoznaje głoski z nagrania w trybie Phonem freestyle i w wybranych ćwiczeniach wymowy. |

## Tworzenie lekcji

Lekcje generujemy w Codexie za pomocą skilla `wurst-lesson` z katalogu `.agents/skills/`. [Instrukcja skilla](.agents/skills/wurst-lesson/SKILL.md)

Otwórz repozytorium w Codexie i wpisz:

> $wurst-lesson Przygotuj kolejną lekcję z sylabusa.

Codex przedstawi Ci plan po niezależnej recenzji. Po Twoich uwagach przygotuje lekcję i materiały, przekaże je do drugiej recenzji i pokaże Ci gotową wersję. Po Twojej akceptacji zapisze ją w `lessons/` i zaktualizuje rejestr lekcji.

## Testy

```sh
uv run --locked --extra audio python -m unittest discover -s tests -v
```

Testy przebiegu lekcji podstawiają wyniki audio, dzięki czemu działają bez pobierania modeli. [Format lekcji](docs/lesson-format.md) · [Specyfikacja techniczna](docs/wurst-spec.md)

[Sprawdziany po kursie](docs/evaluation.md) · [Źródła i materiały archiwalne](docs/sources/README.md)
