import fcntl
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile


class Progress:
    def __init__(self, path: Path) -> None:
        self.path = path

    def migrate_from(self, previous_path: Path) -> None:
        if self.path.exists() or not previous_path.exists():
            return

        with self._locked():
            if not self.path.exists():
                previous_path.replace(self.path)

    def read(self) -> set[str]:
        try:
            content = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return set()

        data = json.loads(content)
        if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
            raise ValueError("Unsupported progress file version.")
        ids = data.get("completedLessonIds")
        if not isinstance(ids, list) or not all(isinstance(item, str) and item.strip() for item in ids):
            raise ValueError("Invalid completed lesson list.")
        return set(ids)

    @contextmanager
    def _locked(self) -> Iterator[None]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = self.path.with_name(f".{self.path.name}.lock")
        with lock_path.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def complete(self, lesson_id: str) -> None:
        with self._locked():
            completed = self.read()
            if lesson_id in completed:
                return
            completed.add(lesson_id)

            data = {"version": 1, "completedLessonIds": sorted(completed)}
            temporary_path = None
            try:
                with NamedTemporaryFile(dir=self.path.parent, mode="w", encoding="utf-8", delete=False) as file:
                    temporary_path = Path(file.name)
                    json.dump(data, file, ensure_ascii=False, indent=2)
                    file.write("\n")
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temporary_path, self.path)
            finally:
                if temporary_path is not None:
                    temporary_path.unlink(missing_ok=True)
