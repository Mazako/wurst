import logging
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TextIO

from rich.console import Console
from textual.app import App

from .audio import Audio
from .lessons import discover_lessons
from .progress import Progress

logger = logging.getLogger(__name__)


def in_kitty() -> bool:
    return bool(os.environ.get("KITTY_WINDOW_ID")) or os.environ.get("TERM") == "xterm-kitty"


class CourseApp(App[None]):
    def __init__(
        self,
        root: Path,
        *,
        audio: Audio | None = None,
        kitty: bool | None = None,
        diagnostics: TextIO | None = None,
    ) -> None:
        super().__init__()
        if diagnostics is not None:
            self._capture_stdout = self._capture_stderr = diagnostics
            self.error_console = Console(file=diagnostics, markup=False, highlight=False, force_terminal=False)
        self._lessons_directory = root / "lessons"
        self._progress_error: str | None = None
        directory = root / ".wurst"
        self.progress = Progress(directory / "data.json")
        try:
            self.progress.migrate_from(root / "data.json")
            self.completed = self.progress.read()
        except (OSError, ValueError):
            logger.exception("Could not load progress from %s.", self.progress.path)
            self.completed = set()
            self._progress_error = "Nie można odczytać data.json. Szczegóły znajdziesz w .wurst/textual.log."
        self.reload_lessons()
        self.audio = audio if audio is not None else Audio(directory)
        self.audio_executor = ThreadPoolExecutor(max_workers=1)
        self.kitty = in_kitty() if kitty is None else kitty

    def reload_lessons(self) -> None:
        self.entries, self.errors = discover_lessons(self._lessons_directory)
        if self._progress_error is not None:
            self.errors.append(self._progress_error)

    def on_unmount(self) -> None:
        self.audio_executor.shutdown(wait=False, cancel_futures=True)
