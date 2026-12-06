# Instrukcje dla Wurst

Pisz po polsku. Unikaj komentarzy w kodzie. Do wyszukiwania preferuj rg i fd.

Przy tworzeniu lub aktualizacji lekcji korzystaj z [wurst-lesson](.agents/skills/wurst-lesson/SKILL.md), [sylabusa](docs/syllabus.md) i [rejestru](docs/lesson-progress.md).

Przed zakończeniem każdego zadania w tym repozytorium uruchom obie kontrole z katalogu głównego projektu:

```sh
ruff check --no-cache .
pyright --pythonpath .venv/bin/python
```

W razie potrzeby uruchom narzędzia przez `uvx` albo użyj lokalnych binariów. Pyright ma korzystać z interpretera projektu z zainstalowanymi zależnościami audio. Po poprawkach ponów obie kontrole. W podsumowaniu zadania podaj ich wyniki i ewentualne pozostałe błędy.
