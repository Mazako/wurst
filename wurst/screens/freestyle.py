import asyncio
import logging
from collections.abc import Callable
from random import choice
from threading import Event
from typing import ClassVar

from textual import getters, on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Input, Static

from ..audio import VOICES, Audio, Clip, audio_error_message
from ..course_app import CourseApp
from ..recognition import Recognition, format_recognitions

logger = logging.getLogger(__name__)


class FreestyleScreen(Screen):
    app = getters.app(CourseApp)
    BINDINGS: ClassVar[list[BindingType]] = [Binding("escape", "leave", "Menu")]

    def __init__(self) -> None:
        super().__init__()
        self.stop_audio = Event()

    def action_leave(self) -> None:
        self.stop_audio.set()
        self.dismiss()

    def on_unmount(self) -> None:
        self.stop_audio.set()

    def run_audio(self, message: str, work: Callable[[], str | None]) -> None:
        button = self.query_one(Button)
        if button.disabled:
            return
        button.disabled = True
        feedback = self.query_one("#feedback", Static)
        feedback.update(message)

        async def run() -> None:
            try:
                result = await asyncio.get_running_loop().run_in_executor(self.app.audio_executor, work)
            except Exception as error:
                logger.exception("Freestyle audio operation failed.")
                result = audio_error_message(error, "Błąd audio. Szczegóły w .wurst/textual.log.")
            if not self.stop_audio.is_set():
                feedback.update(result or "")
                button.disabled = False
                if not self.query(Input):
                    button.focus()

        self.run_worker(run())


class TtsFreestyle(FreestyleScreen):
    def __init__(self) -> None:
        super().__init__()
        self.voice = choice(tuple(VOICES))

    def compose(self) -> ComposeResult:
        yield Static("TTS freestyle", id="lesson-title")
        yield Static(f"Głos: {self.voice.capitalize()}", id="objective")
        yield Input(placeholder="Wpisz tekst po niemiecku")
        yield Button("Odczytaj", variant="success")
        yield Static(id="feedback", markup=False)
        yield Footer()

    @on(Input.Submitted)
    @on(Button.Pressed)
    def speak(self) -> None:
        field = self.query_one(Input)
        text = field.value.strip()
        if text:
            audio = self.app.audio
            self.run_audio("Odczytywanie…", lambda: audio.speak_freestyle(text, self.voice, self.stop_audio))
        field.focus()


class RecognitionFreestyle(FreestyleScreen):
    heading: ClassVar[str]
    objective: ClassVar[str]

    def __init__(self) -> None:
        super().__init__()
        self.recording = False

    def compose(self) -> ComposeResult:
        yield Static(self.heading, id="lesson-title")
        yield Static(self.objective, id="objective")
        yield Button("Nagraj", variant="success")
        with VerticalScroll():
            yield Static(id="feedback", markup=False)
        yield Footer()

    @on(Button.Pressed)
    def record(self, event: Button.Pressed) -> None:
        audio = self.app.audio
        feedback = self.query_one("#feedback", Static)
        try:
            if not self.recording:
                audio.start_recording()
                self.recording = True
                event.button.label = "Zakończ nagranie"
                feedback.update("Nagrywanie…")
                return
            self.recording = False
            event.button.label = "Nagraj"
            clip = audio.stop_recording()
        except Exception as error:
            logger.exception("Could not record freestyle audio.")
            feedback.update(audio_error_message(error, "Błąd mikrofonu. Szczegóły w .wurst/textual.log."))
            return

        self.run_audio("Rozpoznawanie…", lambda: format_recognitions(self.recognize(audio, clip)))

    def recognize(self, audio: Audio, clip: Clip) -> list[Recognition]:
        raise NotImplementedError

    def on_unmount(self) -> None:
        super().on_unmount()
        if self.recording:
            self.app.audio.cancel_recording()


class SttFreestyle(RecognitionFreestyle):
    heading = "STT freestyle"
    objective = "Nagraj wypowiedź po niemiecku, aby zobaczyć jej transkrypcję."

    def recognize(self, audio: Audio, clip: Clip) -> list[Recognition]:
        return audio.transcribe(clip, self.stop_audio)


class PhonemFreestyle(RecognitionFreestyle):
    heading = "Phonem freestyle"
    objective = "Nagraj wypowiedź po niemiecku, aby zobaczyć rozpoznane fonemy w zapisie IPA."

    def recognize(self, audio: Audio, clip: Clip) -> list[Recognition]:
        return audio.recognize_phonemes(clip, self.stop_audio)
