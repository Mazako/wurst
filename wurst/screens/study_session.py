from dataclasses import dataclass

from ..lessons import (
    CourseEntry,
    Flashcard,
    Slide,
)


@dataclass
class StudySession:
    title: str
    objective: str
    slides: list[tuple[CourseEntry, Slide]]
    lesson_id: str | None = None

    @classmethod
    def from_lesson(cls, entry: CourseEntry) -> "StudySession":
        lesson = entry.lesson
        return cls(lesson.title, lesson.objectivePl, [(entry, slide) for slide in lesson.slides], lesson.id)


def course_flashcards(entries: list[CourseEntry]) -> list[tuple[CourseEntry, Flashcard]]:
    return [
        (entry, slide) for entry in entries for slide in entry.lesson.slides
        if isinstance(slide, Flashcard)
    ]
