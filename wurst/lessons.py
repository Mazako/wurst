import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)

logger = logging.getLogger(__name__)

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Texts = Annotated[list[Text], Field(min_length=1)]
PartOfSpeech = Literal["noun", "adjective", "verb", "adverb", "expression", "other"]


class Content(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TextBlock(Content):
    type: Literal["text"]
    text: Text


class ListBlock(Content):
    type: Literal["list"]
    items: Texts


class TableBlock(Content):
    type: Literal["table"]
    headers: Texts
    rows: Annotated[list[Texts], Field(min_length=1)]

    @model_validator(mode="after")
    def check_width(self) -> Self:
        if any(len(row) != len(self.headers) for row in self.rows):
            raise ValueError("Each table row must match the number of headers.")
        return self


Block = Annotated[TextBlock | ListBlock | TableBlock, Field(discriminator="type")]


class Note(Content):
    id: Text
    type: Literal["note"]
    title: Text
    blocks: Annotated[list[Block], Field(min_length=1)]


class Image(Content):
    path: Text
    altPl: Text
    credit: Text | None = None


class CardFront(Content):
    pl: Text
    image: Image


class Example(Content):
    de: Text
    pl: Text


class Degrees(Content):
    comparative: Text
    superlative: Text


class Forms(Content):
    plural: Text | None = None
    feminine: Text | None = None
    degrees: Degrees | None = None
    exampleForm: Text | None = None


class CardBack(Content):
    de: Text
    partOfSpeech: PartOfSpeech
    example: Example
    forms: Forms | None = None

    @model_validator(mode="after")
    def check_forms(self) -> Self:
        allowed = {
            "noun": {"plural"},
            "adjective": {"feminine", "degrees"},
            "verb": {"exampleForm"},
        }
        if self.forms and self.forms.model_fields_set - allowed.get(self.partOfSpeech, set()):
            raise ValueError("Additional forms must match the part of speech.")
        return self


class Flashcard(Content):
    id: Text
    type: Literal["flashcard"]
    front: CardFront
    back: CardBack


class Pronunciation(Content):
    id: Text
    type: Literal["pronunciation"]
    targetDe: Text
    acceptedTranscripts: Texts | None = None
    acceptedIpa: Texts | None = None

    @model_validator(mode="after")
    def check_ipa_target(self) -> Self:
        if self.acceptedIpa and len(self.targetDe.split()) != 1:
            raise ValueError("acceptedIpa applies to a single word or syllable.")
        return self


class Translation(Content):
    id: Text
    type: Literal["translation"]
    promptPl: Text
    answersDe: Texts
    explanationPl: Text | None = None


class Utterance(Content):
    role: Text
    textDe: Text
    textPl: Text | None = None


class Choice(Content):
    id: Text
    text: Text
    textDe: Text | None = None
    textPl: Text | None = None


class Listening(Content):
    id: Text
    type: Literal["listening"]
    promptPl: Text
    mode: Literal["recognize", "extract", "respond"]
    textDe: Text | None = None
    textPl: Text | None = None
    utterances: Annotated[list[Utterance], Field(min_length=2)] | None = None
    choices: Annotated[list[Choice], Field(min_length=2)] | None = None
    correctChoiceId: Text | None = None
    answers: Texts | None = None
    explanationPl: Text | None = None

    @model_validator(mode="after")
    def check_listening(self) -> Self:
        if (self.textDe is None) == (self.utterances is None):
            raise ValueError("Provide exactly one of textDe and utterances.")
        if self.utterances and len({line.role for line in self.utterances}) < 2:
            raise ValueError("A dialogue must have at least two roles.")
        if self.mode == "extract":
            if not self.answers or self.choices is not None or self.correctChoiceId is not None:
                raise ValueError("Extract mode requires answers.")
        else:
            option_ids = {choice.id for choice in self.choices or []}
            if not self.choices or len(option_ids) != len(self.choices):
                raise ValueError("Choices must have unique identifiers.")
            if self.correctChoiceId not in option_ids or self.answers is not None:
                raise ValueError("correctChoiceId must refer to one of the choices.")
        return self


Slide = Annotated[Note | Flashcard | Pronunciation | Translation | Listening, Field(discriminator="type")]


class Lesson(Content):
    version: Annotated[int, Field(strict=True, ge=1, le=1)]
    id: Text
    title: Text
    objectivePl: Text
    slides: Annotated[list[Slide], Field(min_length=1)]

    @model_validator(mode="after")
    def check_ids(self) -> Self:
        if len({slide.id for slide in self.slides}) != len(self.slides):
            raise ValueError("Slide identifiers must be unique.")
        return self


@dataclass(frozen=True)
class CourseEntry:
    path: Path
    lesson: Lesson
    level: str = "A1"

    @property
    def folders(self) -> tuple[str, str]:
        return self.level, self.path.parent.parent.name

    def image_path(self, image: Image) -> Path:
        relative_path = Path(image.path)
        directory = self.path.parent.resolve()
        resolved = (directory / relative_path).resolve()
        if relative_path.is_absolute() or not resolved.is_relative_to(directory):
            raise ValueError(f"Image {image.path} must be inside the lesson directory.")
        if not resolved.is_file():
            raise ValueError(f"Image {image.path} is missing.")
        return resolved


def order_key(path: Path) -> tuple[int, str]:
    prefix = path.name.partition("-")[0]
    return (int(prefix) if prefix.isascii() and prefix.isdecimal() else 9999, path.name)


def module_title(directory_name: str) -> str:
    number, _, name = directory_name.partition("-")
    if not number.isdecimal() or not name:
        return directory_name.replace("-", " ").capitalize()
    return f"{int(number)} · {name.replace('-', ' ').capitalize()}"


def discover_lessons(directory: Path) -> tuple[list[CourseEntry], list[str]]:
    paths = [(path.parent.parent.parent.name, path) for path in directory.glob("*/*/*/lesson.json")]
    paths.extend(("A1", path) for path in directory.glob("*/*/lesson.json"))
    paths.sort(key=lambda item: (item[0], order_key(item[1].parent.parent), order_key(item[1].parent)))
    entries: dict[str, CourseEntry] = {}
    errors = []
    for level, path in paths:
        relative = path.relative_to(directory)
        try:
            lesson = Lesson.model_validate_json(path.read_bytes())
            entry = CourseEntry(path, lesson, level)
            for slide in lesson.slides:
                if isinstance(slide, Flashcard):
                    entry.image_path(slide.front.image)
                if isinstance(slide, Pronunciation) and slide.acceptedIpa and order_key(path.parent.parent)[0] != 1:
                    raise ValueError(f"{slide.id}: acceptedIpa is only available in module 1.")
            if lesson.id in entries:
                raise ValueError(f"Lesson identifier {lesson.id!r} is already in use.")
            entries[lesson.id] = entry
        except ValidationError as error:
            first = error.errors(include_input=False, include_url=False)[0]
            field = ".".join(map(str, first["loc"]))
            logger.error("Invalid lesson %s (%s): %s", relative, field or "lesson", first["msg"])
            location = f" ({field})" if field else ""
            errors.append(f"Niepoprawna lekcja {relative}{location}. Szczegóły w .wurst/textual.log.")
        except (OSError, ValueError) as error:
            logger.error("Could not load lesson %s: %s", relative, error)
            errors.append(f"Nie można wczytać lekcji {relative}. Szczegóły w .wurst/textual.log.")
    return list(entries.values()), errors
