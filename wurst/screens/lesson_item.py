
from textual.widgets import ListItem, Static

from ..lessons import CourseEntry


class LessonItem(ListItem):
    def __init__(self, entry: CourseEntry, completed: bool) -> None:
        self.entry = entry
        self.title_label = Static(markup=False)
        super().__init__(self.title_label)
        self.refresh_status(completed)

    def refresh_status(self, completed: bool) -> None:
        mark = "✓" if completed else "○"
        self.title_label.update(f"{mark}  {self.entry.lesson.title}")
