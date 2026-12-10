from collections import deque
from random import shuffle
from typing import ClassVar

from textual import getters, on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Input, Static

from ..answers import normalize_text
from ..course_app import CourseApp
from ..lessons import CourseEntry, Flashcard
from ..slides import flashcard_front


def _normalize_answer(text: str) -> str:
    letters_and_spaces = "".join(char for char in normalize_text(text) if char.isalpha() or char == " ")
    return " ".join(letters_and_spaces.split())


class FlashcardGame(Screen):
    app = getters.app(CourseApp)
    AUTO_FOCUS = "#answer"
    BINDINGS: ClassVar[list[BindingType]] = [Binding("escape", "dismiss", "Menu")]

    def __init__(self, cards: list[tuple[CourseEntry, Flashcard]]) -> None:
        super().__init__()
        deck = cards.copy()
        shuffle(deck)
        self.cards = deque(deck)
        self.total = len(self.cards)
        self.feedback = ""

    def compose(self) -> ComposeResult:
        yield Static("Gra w fiszki", id="lesson-title")
        yield Static(f"Opanowane fiszki · {self.total - len(self.cards)} / {self.total}", id="position")
        if self.cards:
            entry, card = self.cards[0]
            with VerticalScroll(id="slide-content"):
                yield from flashcard_front(entry, card, self.app.kitty)
            yield Static(self.feedback, id="feedback", markup=False)
            if card.back.forms and card.back.forms.plural:
                yield Input(placeholder="Liczba pojedyncza", id="answer")
                yield Input(placeholder="Liczba mnoga · zatwierdź Enterem", id="plural-answer")
            else:
                yield Input(placeholder="Wpisz hasło po niemiecku i naciśnij Enter", id="answer")
        else:
            yield Static("Wszystkie fiszki opanowane!", id="feedback")
            yield Button("Wróć do menu", id="finish", variant="success")
        yield Footer()

    @on(Input.Submitted)
    async def answer(self) -> None:
        entry, card = self.cards[0]
        answer = self.query_one("#answer", Input)
        if not answer.value.strip():
            answer.focus()
            return
        value = _normalize_answer(answer.value)
        correct = bool(value) and value == _normalize_answer(card.back.de)
        expected = card.back.de
        if card.back.forms and (plural := card.back.forms.plural):
            plural_answer = self.query_one("#plural-answer", Input)
            if not plural_answer.value.strip():
                plural_answer.focus()
                return
            plural_value = _normalize_answer(plural_answer.value)
            correct = correct and bool(plural_value) and plural_value == _normalize_answer(plural)
            expected = f"{expected} → {plural}"

        self.cards.popleft()
        if correct:
            self.feedback = "Dobrze!"
        else:
            self.cards.append((entry, card))
            self.feedback = f"Poprawna odpowiedź: {expected}. Fiszka wraca na koniec kolejki."
        await self.recompose()
        self.query_one("#feedback", Static).set_class(not correct, "error")
        self.query_one("#answer" if self.cards else "#finish").focus()

    @on(Button.Pressed, "#finish")
    def finish(self) -> None:
        self.dismiss()
