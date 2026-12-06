from itertools import groupby
from typing import ClassVar

from textual import getters, on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, ListItem, ListView, Static

from ..banner import CourseBanner
from ..course_app import CourseApp
from .flashcard_game import FlashcardGame
from .freestyle import PhonemFreestyle, SttFreestyle, TtsFreestyle
from .lesson_item import LessonItem
from .loading import LoadingScreen
from .study_session import StudySession, course_flashcards


class MenuScreen(Screen):
    app = getters.app(CourseApp)
    BINDINGS: ClassVar[list[BindingType]] = [Binding("q", "app.quit", "Wyjdź")]

    def compose(self) -> ComposeResult:
        yield CourseBanner(id="wordmark")
        yield Static("Niemiecki od zera do A1", id="subtitle")
        entries = self.app.entries
        items = []
        if entries:
            for module, group in groupby(entries, key=lambda entry: entry.module):
                items.append(ListItem(Static(module, classes="module-label", markup=False), disabled=True))
                items.extend(LessonItem(entry, entry.lesson.id in self.app.completed) for entry in group)
            self.flashcards = course_flashcards(entries)
            if self.flashcards:
                items.append(ListItem(Static("Tryb fiszek"), id="flashcards-mode"))
                items.append(ListItem(Static("Gra w fiszki"), id="flashcard-game"))
        else:
            yield Static(
                "Brak zapisanych lekcji. Zatwierdzone lekcje z katalogu lessons/ pojawią się tutaj.",
                id="empty",
            )
        items.append(ListItem(Static("TTS freestyle"), id="tts-freestyle"))
        items.append(ListItem(Static(SttFreestyle.heading), id="stt-freestyle"))
        items.append(ListItem(Static(PhonemFreestyle.heading), id="phonem-freestyle"))
        menu = ListView(*items, id="lessons")
        menu.border_title = "Menu"
        yield menu
        if self.app.errors:
            with VerticalScroll(id="menu-errors"):
                for error in self.app.errors:
                    yield Static(error, classes="error", markup=False)
        yield Footer()

    @on(ListView.Selected)
    def open_selection(self, event: ListView.Selected) -> None:
        if isinstance(event.item, LessonItem):
            self.app.push_screen(LoadingScreen(StudySession.from_lesson(event.item.entry)))
        elif event.item.id == "flashcards-mode":
            session = StudySession("Tryb fiszek", "Powtórz fiszki ze wszystkich lekcji.", list(self.flashcards))
            self.app.push_screen(LoadingScreen(session))
        elif event.item.id == "flashcard-game":
            self.app.push_screen(FlashcardGame(self.flashcards))
        elif event.item.id == "tts-freestyle":
            self.app.push_screen(TtsFreestyle())
        elif event.item.id == "stt-freestyle":
            self.app.push_screen(SttFreestyle())
        elif event.item.id == "phonem-freestyle":
            self.app.push_screen(PhonemFreestyle())

    def on_screen_resume(self) -> None:
        for item in self.query(LessonItem):
            item.refresh_status(item.entry.lesson.id in self.app.completed)
