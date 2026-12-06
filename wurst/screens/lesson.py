import asyncio
import logging
from collections.abc import Callable
from threading import Event
from typing import ClassVar

from textual import getters, on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Input, Static

from ..answers import matches_answer, pronunciation_text
from ..audio import Clip, audio_error_message
from ..course_app import CourseApp
from ..lessons import (
    CourseEntry,
    Flashcard,
    Listening,
    Note,
    Pronunciation,
    Slide,
    Translation,
)
from ..recognition import Recognition, format_recognitions
from ..slides import SlideView
from .slide_clips import slide_clips
from .study_session import StudySession

logger = logging.getLogger(__name__)


class LessonScreen(Screen):
    app = getters.app(CourseApp)
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "leave", "Menu"),
        Binding("left", "previous", "Wstecz", priority=True),
        Binding("right", "next", "Dalej", priority=True),
        Binding("up", "move_control(-1)", show=False, priority=True),
        Binding("down", "move_control(1)", "Wybierz", key_display="↑↓", priority=True),
    ]

    def __init__(self, session: StudySession) -> None:
        super().__init__()
        self.session = session
        self.index = 0
        self.passed: set[str] = set()
        self.flipped: set[int] = set()
        self.heard: set[str] = set()
        self.feedback: dict[str, tuple[str, bool]] = {}
        self.clip: Clip | None = None
        self.stop_audio = Event()
        self.busy = False
        self.recording = False

    @property
    def entry(self) -> CourseEntry:
        return self.session.slides[self.index][0]

    @property
    def slide(self) -> Slide:
        return self.session.slides[self.index][1]

    def compose(self) -> ComposeResult:
        yield Static(self.session.title, id="lesson-title", markup=False)
        yield Static(self.session.objective, id="objective", markup=False)
        yield Static(id="position")
        with VerticalScroll(id="slide-content"):
            yield self.slide_view()
        with VerticalScroll(id="lesson-feedback"):
            yield Static(id="feedback", markup=False)
        with Horizontal(id="navigation"):
            yield Button("Wstecz", id="back")
            yield Button("Dalej", variant="success", id="next")
        yield Footer()

    def slide_view(self) -> SlideView:
        return SlideView(
            self.entry, self.slide, kitty=self.app.kitty,
            flipped=self.index in self.flipped, heard=self.slide.id in self.heard,
        )

    def on_mount(self) -> None:
        self.refresh_slide_controls()
        self.focus_slide()

    def refresh_slide_controls(self) -> None:
        slide = self.slide
        count = len(self.session.slides)
        self.query_one("#position", Static).update(f"SLAJD {self.index + 1} / {count}")
        self.query_one("#back", Button).disabled = self.index == 0
        next_button = self.query_one("#next", Button)
        next_button.label = "Zakończ lekcję" if self.index + 1 == count else "Dalej"
        next_button.disabled = self.busy or self.recording or not self.can_advance()
        message, error = self.feedback.get(slide.id, ("", False))
        feedback = self.query_one("#feedback", Static)
        if feedback.content != message:
            feedback.update(message)
            self.query_one("#lesson-feedback", VerticalScroll).scroll_home(animate=False)
        feedback.set_class(error, "error")
        for button in self.query(SlideView).first().query(Button):
            if button.id == "replay":
                button.disabled = self.clip is None or self.busy or self.recording
            elif button.id == "record":
                button.label = "Zakończ nagranie" if self.recording else "Nagraj próbę"
                button.disabled = self.busy
            elif button.id == "listen":
                button.disabled = self.busy or self.recording
            elif isinstance(slide, Listening):
                button.disabled = self.busy or slide.id not in self.heard
        for transcript in self.query("#transcript"):
            transcript.display = slide.id in self.passed
        for field in self.query(Input):
            field.disabled = self.busy or (isinstance(slide, Listening) and slide.id not in self.heard)

    def focus_slide(self) -> None:
        for selector in ("#answer", "#flip", "#listen", "#next"):
            widgets = self.query(selector)
            if widgets and not widgets.first().disabled:
                widgets.first().focus()
                break

    def can_advance(self) -> bool:
        if isinstance(self.slide, Note):
            return True
        if isinstance(self.slide, Flashcard):
            return self.index in self.flipped
        return self.slide.id in self.passed

    async def redraw_slide(self) -> None:
        content = self.query_one("#slide-content", VerticalScroll)
        await content.remove_children()
        await content.mount(self.slide_view())
        content.scroll_home(animate=False)
        self.refresh_slide_controls()
        self.focus_slide()

    def stop_recording_or_audio(self) -> None:
        self.stop_audio.set()
        self.busy = False
        if self.recording:
            self.recording = False
            self.app.audio.cancel_recording()

    def action_leave(self) -> None:
        self.stop_recording_or_audio()
        self.dismiss()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action in ("previous", "next") and isinstance(self.focused, Input):
            return False
        if action == "move_control":
            return not self.busy
        return super().check_action(action, parameters)

    def action_move_control(self, direction: int) -> None:
        if isinstance(self.slide, Note):
            self.query_one("#slide-content", VerticalScroll).scroll_relative(y=direction, animate=False)
            return
        controls = [widget for widget in self.query("SlideView Button, SlideView Input") if not widget.disabled]
        if not controls:
            return
        if self.focused in controls:
            index = max(0, min(controls.index(self.focused) + direction, len(controls) - 1))
        else:
            index = 0 if direction > 0 else len(controls) - 1
        controls[index].focus()

    async def action_previous(self) -> None:
        if self.index:
            await self.move_to(self.index - 1)

    async def action_next(self) -> None:
        if self.busy or self.recording or not self.can_advance():
            return
        if self.index + 1 < len(self.session.slides):
            await self.move_to(self.index + 1)
            return
        if self.session.lesson_id is None:
            self.dismiss()
            return
        try:
            self.app.progress.complete(self.session.lesson_id)
        except (OSError, ValueError):
            logger.exception("Could not save lesson progress.")
            self.show_feedback("Błąd zapisu postępu. Spróbuj ponownie.", error=True)
        else:
            self.app.completed.add(self.session.lesson_id)
            self.app.notify("Lekcja ukończona.")
            self.dismiss()

    async def move_to(self, index: int) -> None:
        self.stop_recording_or_audio()
        self.index = index
        self.clip = None
        await self.redraw_slide()

    def show_feedback(self, text: str, *, error: bool = False) -> None:
        self.feedback[self.slide.id] = text, error
        self.refresh_slide_controls()

    def submit(self, value: str) -> None:
        slide = self.slide
        if self.busy or self.recording:
            return
        if isinstance(slide, Translation):
            correct = matches_answer(value, slide.answersDe)
        elif isinstance(slide, Listening) and slide.id in self.heard:
            correct = matches_answer(value, slide.answers or []) if slide.mode == "extract" else value == slide.correctChoiceId
        else:
            return
        explanation = f" {slide.explanationPl}" if slide.explanationPl else ""
        if correct:
            self.passed.add(slide.id)
            self.show_feedback("Dobrze." + explanation)
            if isinstance(slide, Listening):
                self.call_after_refresh(self.query_one("#transcript").scroll_visible, animate=False)
        else:
            self.passed.discard(slide.id)
            self.show_feedback("Spróbuj ponownie." + explanation, error=True)

        if isinstance(slide, Listening) and slide.choices:
            clips = slide_clips(self.entry.lesson.id, slide, answers=True)
            index = next(i for i, choice in enumerate(slide.choices) if choice.id == value)
            self.speak([clips[index]], kind="answer")
        elif correct:
            if isinstance(slide, Translation):
                clips = slide_clips(self.entry.lesson.id, slide, answers=True)
                clips = [next(clip for clip in clips if matches_answer(value, [clip[0]]))]
            else:
                clips = slide_clips(self.entry.lesson.id, slide)
            self.speak(clips, kind="answer")

    @on(Input.Submitted, "#answer")
    def submit_input(self, event: Input.Submitted) -> None:
        self.submit(event.value)

    @on(Button.Pressed)
    async def handle_button(self, event: Button.Pressed) -> None:
        name = event.button.id or ""
        match name:
            case "next":
                await self.action_next()
            case "back":
                await self.action_previous()
            case "flip":
                self.flipped.add(self.index)
                view = self.query_one(SlideView)
                view.flipped = not view.flipped
                await view.recompose()
                self.refresh_slide_controls()
                if view.flipped:
                    self.query_one("#listen", Button).focus()
                else:
                    self.focus_slide()
            case "check":
                self.submit(self.query_one("#answer", Input).value)
            case "listen":
                self.listen()
            case "record":
                self.record()
            case "replay":
                if self.clip is not None:
                    clip = self.clip
                    self.do_audio("Odtwarzanie nagrania…", lambda stop: self.app.audio.play(clip, stop))
            case choice if choice.startswith("choice-"):
                if isinstance(self.slide, Listening) and self.slide.choices:
                    index = int(choice.removeprefix("choice-"))
                    self.submit(self.slide.choices[index].id)

    def listen(self) -> None:
        self.speak(slide_clips(self.entry.lesson.id, self.slide), kind="listen")

    def speak(self, clips: list[tuple[str, str]], *, kind: str) -> None:
        audio = self.app.audio
        self.do_audio(
            "Odtwarzanie…",
            lambda stop: audio.speak(clips, stop),
            kind=kind,
        )

    def record(self) -> None:
        slide = self.slide
        if not isinstance(slide, Pronunciation) or self.busy:
            return
        try:
            if not self.recording:
                self.app.audio.start_recording()
                self.clip = None
                self.recording = True
                self.show_feedback("Nagrywanie… Wybierz „Zakończ nagranie”.")
                return
            self.recording = False
            self.clip = clip = self.app.audio.stop_recording()
        except Exception as error:
            logger.exception("Could not record lesson audio.")
            self.show_feedback(
                audio_error_message(error, "Błąd mikrofonu. Szczegóły w .wurst/textual.log."), error=True
            )
            return
        audio = self.app.audio
        self.do_audio(
            "Rozpoznawanie wypowiedzi…",
            lambda stop: audio.recognize(clip, bool(slide.acceptedIpa), stop),
            kind="recognize",
        )

    def do_audio(self, message: str, work: Callable, *, kind: str = "") -> None:
        if self.busy or self.recording:
            return
        slide = self.slide
        stop = self.stop_audio = Event()
        self.busy = True
        previous_focus = self.focused
        if kind == "answer":
            self.refresh_slide_controls()
        else:
            self.show_feedback(message)

        async def run() -> None:
            try:
                result = await asyncio.get_running_loop().run_in_executor(self.app.audio_executor, work, stop)
            except Exception as error:
                logger.exception("Lesson audio operation failed.")
                if not stop.is_set():
                    self.busy = False
                    self.show_feedback(
                        audio_error_message(error, "Błąd audio. Szczegóły w .wurst/textual.log."), error=True
                    )
                return
            if stop.is_set():
                return
            self.busy = False
            if kind == "listen" and isinstance(slide, Listening):
                self.heard.add(slide.id)
                self.show_feedback("")
                if slide.id not in self.passed:
                    self.query_one("#answer" if slide.mode == "extract" else "#choice-0").focus()
            elif kind == "answer":
                self.refresh_slide_controls()
                if slide.id in self.passed:
                    self.query_one("#next", Button).focus()
                elif previous_focus is not None:
                    previous_focus.focus()
            elif kind == "recognize" and isinstance(slide, Pronunciation):
                self.pronunciation_result(slide, result)
            else:
                self.show_feedback("")
                if previous_focus is not None:
                    previous_focus.focus()

        self.run_worker(run())

    def pronunciation_result(self, slide: Pronunciation, recognized: list[Recognition]) -> None:
        answers = slide.acceptedIpa or [slide.targetDe, *(slide.acceptedTranscripts or [])]
        ipa = bool(slide.acceptedIpa)
        if not ipa:
            answers = [pronunciation_text(answer) for answer in answers]
        texts = (result.text if ipa else pronunciation_text(result.text) for result in recognized)
        feedback = format_recognitions(recognized)
        if any(matches_answer(text, answers, ipa=ipa) for text in texts):
            self.passed.add(slide.id)
            self.show_feedback(f"Dobrze.\n{feedback}")
            self.query_one("#next", Button).focus()
        else:
            self.passed.discard(slide.id)
            self.show_feedback(f"Spróbuj ponownie.\n{feedback}", error=True)
            self.query_one("#record", Button).focus()

    def on_unmount(self) -> None:
        self.stop_recording_or_audio()
