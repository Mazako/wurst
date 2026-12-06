import asyncio
import logging
from typing import ClassVar

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.screen import Screen
from textual.widgets import Footer, Static

from ..audio import audio_error_message
from ..course_app import CourseApp
from .lesson import LessonScreen
from .slide_clips import slide_clips
from .study_session import StudySession

logger = logging.getLogger(__name__)


class LoadingScreen(Screen):
    app = getters.app(CourseApp)
    BINDINGS: ClassVar[list[BindingType]] = [Binding("escape", "dismiss", "Menu")]

    def __init__(self, session: StudySession) -> None:
        super().__init__()
        self.session = session

    def compose(self) -> ComposeResult:
        yield Static(self.session.title, classes="slide-title", markup=False)
        yield Static("Przygotowywanie dźwięków…", id="loading", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.run_worker(self.prepare())

    async def prepare(self) -> None:
        clips = dict.fromkeys(
            clip for entry, slide in self.session.slides for answers in (False, True)
            for clip in slide_clips(entry.lesson.id, slide, answers=answers)
        )
        status = self.query_one("#loading", Static)
        loop = asyncio.get_running_loop()
        try:
            for index, (text, voice) in enumerate(clips, 1):
                status.update(f"Przygotowywanie dźwięków… {index} / {len(clips)}")
                await loop.run_in_executor(self.app.audio_executor, self.app.audio.synthesize, text, voice)
        except Exception as error:
            logger.exception("Could not prepare lesson audio.")
            message = audio_error_message(error, "Błąd przygotowania dźwięku. Szczegóły w .wurst/textual.log.")
            status.update(f"{message}\nWróć do menu klawiszem Esc, aby spróbować ponownie.")
            return
        if self.is_current:
            self.app.switch_screen(LessonScreen(self.session))
