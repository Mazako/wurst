from collections import deque
from random import shuffle
from typing import ClassVar

from textual import getters, on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Input, Static

from ..answers import matches_answer
from ..course_app import CourseApp
from ..lessons import CourseEntry, Flashcard
from ..slides import flashcard_front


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
            yield Input(placeholder="Wpisz hasło po niemiecku i naciśnij Enter", id="answer")
        else:
            yield Static("Wszystkie fiszki opanowane!", id="feedback")
            yield Button("Wróć do menu", id="finish", variant="success")
        yield Footer()

    @on(Input.Submitted, "#answer")
    async def answer(self, event: Input.Submitted) -> None:
        if not event.value.strip():
            return
        entry, card = self.cards.popleft()
        correct = matches_answer(event.value, [card.back.de])
        if correct:
            self.feedback = "Dobrze!"
        else:
            self.cards.append((entry, card))
            self.feedback = f"Poprawna odpowiedź: {card.back.de}. Fiszka wraca na koniec kolejki."
        await self.recompose()
        self.query_one("#feedback", Static).set_class(not correct, "error")
        self.query_one("#answer" if self.cards else "#finish").focus()

    @on(Button.Pressed, "#finish")
    def finish(self) -> None:
        self.dismiss()
