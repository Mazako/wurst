from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.content import Content
from textual.widgets import Button, DataTable, Input, Static

from .answers import pronunciation_text
from .card_image import CardImage
from .lessons import (
    CourseEntry,
    Flashcard,
    ListBlock,
    Listening,
    Note,
    Pronunciation,
    Slide,
    TableBlock,
    Translation,
)


def flashcard_front(entry: CourseEntry, slide: Flashcard, kitty: bool) -> ComposeResult:
    image = slide.front.image
    yield Static(slide.front.pl, classes="slide-title", markup=False)
    if kitty:
        yield CardImage(
            entry.image_path(image), id="card-image",
            on_error=lambda _: Static(image.altPl, markup=False),
        )
    else:
        yield Static(image.altPl, markup=False)


class SlideView(Vertical):
    def __init__(
        self, entry: CourseEntry, slide: Slide, *, kitty: bool, flipped: bool, heard: bool
    ) -> None:
        super().__init__()
        self.entry = entry
        self.slide = slide
        self.kitty = kitty
        self.flipped = flipped
        self.heard = heard

    def compose(self) -> ComposeResult:
        match self.slide:
            case Note() as slide:
                yield Static(slide.title, classes="slide-title", markup=False)
                for block in slide.blocks:
                    if isinstance(block, ListBlock):
                        yield Static("\n".join(f"• {item}" for item in block.items), markup=False)
                    elif isinstance(block, TableBlock):
                        table = DataTable(show_cursor=False)
                        table.add_columns(*(Text(header) for header in block.headers))
                        table.add_rows([Text(cell) for cell in row] for row in block.rows)
                        yield table
                    else:
                        yield Static(block.text, markup=False)
            case Flashcard() as slide:
                yield from self.flashcard(slide)
            case Translation() as slide:
                yield Static(slide.promptPl, classes="slide-title", markup=False)
                yield Input(placeholder="Wpisz odpowiedź po niemiecku", id="answer")
                yield Button("Sprawdź", id="check", variant="primary")
            case Listening() as slide:
                yield Static(slide.promptPl, classes="slide-title", markup=False)
                yield Button("Odtwórz", id="listen", variant="primary")
                if slide.mode == "extract":
                    yield Input(placeholder="Wpisz odpowiedź", id="answer", disabled=not self.heard)
                    yield Button("Sprawdź", id="check", disabled=not self.heard)
                else:
                    for index, choice in enumerate(slide.choices or []):
                        yield Button(
                            Content(choice.text), id=f"choice-{index}", classes="answer-choice",
                            disabled=not self.heard,
                        )
                lines = [(u.textDe, u.textPl) for u in slide.utterances or []]
                if slide.textDe:
                    lines.append((slide.textDe, slide.textPl))
                if slide.mode == "respond":
                    answer = next(choice for choice in slide.choices or [] if choice.id == slide.correctChoiceId)
                    lines.append((answer.text, answer.textPl))
                transcript = Static(
                    "\n\n".join(de + ("\n" + pl if pl else "") for de, pl in lines),
                    id="transcript", markup=False,
                )
                transcript.display = False
                yield transcript
            case Pronunciation() as slide:
                yield Static(pronunciation_text(slide.targetDe), classes="slide-title", markup=False)
                yield Button("Odsłuchaj wzór", id="listen")
                yield Button("Nagraj próbę", id="record", variant="primary")
                yield Button("Odsłuchaj swoją próbę", id="replay", disabled=True)

    def flashcard(self, slide: Flashcard) -> ComposeResult:
        if not self.flipped:
            yield from flashcard_front(self.entry, slide, self.kitty)
        else:
            back = slide.back
            yield Static(back.de, classes="slide-title", markup=False)
            if back.forms:
                forms = back.forms
                if forms.plural:
                    yield Static(f"Liczba mnoga · {forms.plural}", markup=False)
                if forms.feminine:
                    yield Static(f"Forma żeńska · {forms.feminine}", markup=False)
                if forms.degrees:
                    degrees = forms.degrees
                    yield Static(f"Stopniowanie · {degrees.comparative} · {degrees.superlative}", markup=False)
                if forms.exampleForm:
                    yield Static(f"Forma w zdaniu · {forms.exampleForm}", markup=False)
            yield Static(back.example.de, classes="example", markup=False)
            yield Static(back.example.pl, classes="muted", markup=False)
            yield Button("Odtwórz dźwięk", id="listen")
        yield Button("Odwróć fiszkę", id="flip", variant="primary")
