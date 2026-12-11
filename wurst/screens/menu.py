from typing import ClassVar

from textual import getters, on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, ListItem, ListView, Static

from ..banner import CourseBanner
from ..course_app import CourseApp
from ..lessons import CourseEntry, Flashcard, module_title
from .flashcard_game import FlashcardGame
from .freestyle import PhonemFreestyle, SttFreestyle, TtsFreestyle
from .lesson_item import LessonItem
from .loading import LoadingScreen
from .study_session import StudySession, course_flashcards


class FolderItem(ListItem):
    def __init__(self, folder: str, title: str) -> None:
        super().__init__(Static(f"{title}  ›", markup=False))
        self.folder = folder


class MenuScreen(Screen):
    app = getters.app(CourseApp)
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("f", "lesson_flashcards", "Wyświetl fiszki"),
        Binding("g", "flashcard_game", "Gra w fiszki"),
        Binding("r", "reload_lessons", "Odśwież lekcje"),
        Binding("escape,left", "back", "Wstecz"),
        Binding("right", "open_highlighted", "Otwórz", show=False),
        Binding("q", "app.quit", "Wyjdź"),
    ]

    def __init__(self, folders: tuple[str, ...] = (), *, selected: str | None = None) -> None:
        super().__init__()
        self.folders = folders
        self.selected = selected
        self.flashcards: list[tuple[CourseEntry, Flashcard]] = []

    def compose(self) -> ComposeResult:
        yield CourseBanner(id="wordmark")
        yield Static("Niemiecki od zera", id="subtitle")
        if not self.app.entries:
            yield Static(
                "Brak zapisanych lekcji. Zatwierdzone lekcje z katalogu lessons/ pojawią się tutaj.",
                id="empty",
            )
        items = self.menu_items()
        selected_index = next((
            index for index, item in enumerate(items) if self.item_key(item) == self.selected
        ), 0)
        menu = ListView(*items, initial_index=selected_index, id="lessons")
        menu.border_title = "Menu"
        if self.folders:
            level, *modules = self.folders
            menu.border_title = " › ".join([level, *map(module_title, modules)])
        yield menu
        if self.app.errors:
            with VerticalScroll(id="menu-errors"):
                for error in self.app.errors:
                    yield Static(error, classes="error", markup=False)
        yield Footer()

    def menu_items(self) -> list[ListItem]:
        if len(self.folders) == 2:
            return [
                LessonItem(entry, entry.lesson.id in self.app.completed)
                for entry in self.app.entries if entry.folders == self.folders
            ]
        if self.folders:
            modules = dict.fromkeys(
                entry.folders[1] for entry in self.app.entries if entry.level == self.folders[0]
            )
            return [FolderItem(module, module_title(module)) for module in modules]

        levels = dict.fromkeys(entry.level for entry in self.app.entries)
        items: list[ListItem] = [FolderItem(level, level) for level in levels]
        self.flashcards = course_flashcards(self.app.entries)
        if self.flashcards:
            items.extend([
                ListItem(Static("Tryb fiszek"), id="flashcards-mode"),
                ListItem(Static("Gra w fiszki"), id="flashcard-game"),
            ])
        items.extend([
            ListItem(Static("TTS freestyle"), id="tts-freestyle"),
            ListItem(Static(SttFreestyle.heading), id="stt-freestyle"),
            ListItem(Static(PhonemFreestyle.heading), id="phonem-freestyle"),
        ])
        return items

    @staticmethod
    def item_key(item: ListItem | None) -> str | None:
        if isinstance(item, FolderItem):
            return item.folder
        if isinstance(item, LessonItem):
            return item.entry.lesson.id
        return item.id if item is not None else None

    @on(ListView.Selected)
    def open_selection(self, event: ListView.Selected) -> None:
        if isinstance(event.item, FolderItem):
            self.app.switch_screen(MenuScreen((*self.folders, event.item.folder)))
        elif isinstance(event.item, LessonItem):
            self.app.push_screen(LoadingScreen(StudySession.from_lesson(event.item.entry)))
        elif event.item.id == "flashcards-mode":
            self.open_flashcards("Tryb fiszek", "Powtórz fiszki ze wszystkich lekcji.", self.flashcards)
        elif event.item.id == "flashcard-game":
            self.app.push_screen(FlashcardGame(self.flashcards))
        elif event.item.id == "tts-freestyle":
            self.app.push_screen(TtsFreestyle())
        elif event.item.id == "stt-freestyle":
            self.app.push_screen(SttFreestyle())
        elif event.item.id == "phonem-freestyle":
            self.app.push_screen(PhonemFreestyle())

    def open_flashcards(self, title: str, objective: str, cards: list[tuple[CourseEntry, Flashcard]]) -> None:
        if cards:
            self.app.push_screen(LoadingScreen(StudySession(title, objective, list(cards))))

    @on(ListView.Highlighted, "#lessons")
    def refresh_menu_bindings(self) -> None:
        self.refresh_bindings()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action == "back":
            return bool(self.folders)
        if action == "flashcard_game":
            return bool(self.highlighted_game_cards())
        if action == "lesson_flashcards":
            item = self.query_one("#lessons", ListView).highlighted_child
            return isinstance(item, LessonItem) and bool(course_flashcards([item.entry]))
        return super().check_action(action, parameters)

    def action_lesson_flashcards(self) -> None:
        item = self.query_one("#lessons", ListView).highlighted_child
        if isinstance(item, LessonItem):
            self.open_flashcards(item.entry.lesson.title, "Powtórz fiszki z tej lekcji.", course_flashcards([item.entry]))

    def highlighted_game_cards(self) -> list[tuple[CourseEntry, Flashcard]]:
        item = self.query_one("#lessons", ListView).highlighted_child
        if isinstance(item, LessonItem):
            return course_flashcards([item.entry])
        if len(self.folders) == 1 and isinstance(item, FolderItem):
            module = (*self.folders, item.folder)
            return course_flashcards([entry for entry in self.app.entries if entry.folders == module])
        return []

    def action_flashcard_game(self) -> None:
        if cards := self.highlighted_game_cards():
            self.app.push_screen(FlashcardGame(cards))

    def action_open_highlighted(self) -> None:
        self.query_one("#lessons", ListView).action_select_cursor()

    def action_reload_lessons(self) -> None:
        item = self.query_one("#lessons", ListView).highlighted_child
        selected = self.item_key(item)
        self.app.reload_lessons()
        folders = self.folders
        while folders and not any(entry.folders[:len(folders)] == folders for entry in self.app.entries):
            folders = folders[:-1]
        self.app.switch_screen(MenuScreen(folders, selected=selected if folders == self.folders else None))

    def action_back(self) -> None:
        self.app.switch_screen(MenuScreen(self.folders[:-1], selected=self.folders[-1]))

    def on_screen_resume(self) -> None:
        for item in self.query(LessonItem):
            item.refresh_status(item.entry.lesson.id in self.app.completed)
