# Wurst

Terminalowy kurs niemieckiego A1 z polskimi objaśnieniami. Pierwsza lekcja rozgrywa się w bistro. Obejmuje fiszkę, krótki dialog, samodzielne zamówienie i nagranie własnej wypowiedzi. Kolejne moduły opisuje [plan kursu](docs/syllabus.md).

Na macOS z Apple Silicon i zainstalowanym uv uruchom z katalogu projektu:

```sh
./run.sh setup-audio
./run.sh
```

Pierwsze polecenie pobiera modele i generuje niemieckie próbki głosu. W menu są też powtórki fiszek i swobodne ćwiczenia syntezy mowy, transkrypcji i fonemów. Do nagrywania potrzebny jest dostęp do mikrofonu. Wurst zapisuje postęp, modele i diagnostykę w lokalnym katalogu `.wurst/`.
