import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from PIL import Image
from textual.containers import VerticalScroll
from textual.widgets import Button, Input, ListView, Static
from textual_image.widget import TGPImage

from wurst.answers import matches_answer
from wurst.app import Wurst
from wurst.audio import Audio, Clip
from wurst.lessons import Flashcard, Pronunciation, discover_lessons
from wurst.progress import Progress
from wurst.recognition import Recognition
from wurst.screens import FlashcardGame, LessonItem, LessonScreen


class FakeAudio:
    def __init__(self):
        self.prepared = []
        self.played = []
        self.recording = False
        self.replayed = []
        self.ipa_calls = []
        self.results = iter((
            [Recognition("Bonjour.", 0.6), Recognition("« Bonjour ! Ça va ? »", 0.3), Recognition("Bonsoir.", 0.1)],
            [Recognition("tu", 0.6), Recognition("tø", 0.3), Recognition("ti", 0.1)],
            [Recognition("tu", 0.6), Recognition("tø", 0.3), Recognition("t y", 0.1)],
        ))

    def synthesize(self, text, voice):
        self.prepared.append((text, voice))

    def speak(self, clips, stop):
        assert all(clip in self.prepared for clip in clips)
        self.played.append(clips)

    def play(self, clip, stop):
        self.replayed.append(clip)

    def start_recording(self):
        self.recording = True

    def stop_recording(self):
        self.recording = False
        return Mock(spec=Clip)

    def cancel_recording(self):
        self.recording = False

    def recognize(self, clip, ipa, stop):
        self.ipa_calls.append(ipa)
        return next(self.results)


def create_lesson(root, *, course_path="A1/01-wymowa"):
    directory = root / "lessons" / course_path / "01-proba"
    directory.mkdir(parents=True)
    Image.new("RGB", (32, 24)).save(directory / "cup.png")
    document = {
        "version": 1,
        "id": "proba",
        "title": "Próba Wurst",
        "objectivePl": "Sprawdzić nawigację i odpowiedzi.",
        "slides": [
            {
                "id": "note", "type": "note", "title": "Wprowadzenie",
                "blocks": [
                    {"type": "text", "text": "Cześć!"},
                    {"type": "list", "items": ["Jeden", "Dwa"]},
                    {"type": "table", "headers": ["PL", "FR"], "rows": [["kawa", "café"]]},
                ],
            },
            {
                "id": "card", "type": "flashcard",
                "front": {"pl": "kawa", "image": {"path": "cup.png", "altPl": "Filiżanka"}},
                "back": {
                    "de": "un café",
                    "partOfSpeech": "noun",
                    "example": {"de": "Je voudrais un café.", "pl": "Poproszę kawę."},
                    "forms": {"plural": "des cafés"},
                },
            },
            {"id": "translate", "type": "translation", "promptPl": "kawa", "answersDe": ["café"]},
            {
                "id": "hear", "type": "listening", "mode": "recognize", "promptPl": "Co słyszysz?",
                "textDe": "Bonjour.", "choices": [{"id": "a", "text": "Cześć", "textDe": "Bonjour."}, {"id": "b", "text": "Do widzenia", "textDe": "Au revoir."}],
                "correctChoiceId": "a", "explanationPl": "To powitanie.",
            },
            {
                "id": "dialogue", "type": "listening", "mode": "extract", "promptPl": "Wpisz cenę.",
                "utterances": [
                    {"role": "client", "textDe": "Ça coûte combien ?"},
                    {"role": "serveur", "textDe": "Deux euros."},
                ],
                "answers": ["2"],
            },
            {"id": "speak", "type": "pronunciation", "targetDe": "Bonjour, ça va ?"},
            {"id": "ipa", "type": "pronunciation", "targetDe": "tu", "acceptedIpa": ["ty"]},
        ],
    }
    path = directory / "lesson.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path, document


class CourseTests(unittest.IsolatedAsyncioTestCase):
    async def test_menu_filters_levels_and_modules_and_restores_selection(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            create_lesson(root)
            for course_path, lesson_id in [("A1/02-rozmowy", "rozmowa"), ("A2/01-wymowa", "powtorka")]:
                path, document = create_lesson(root, course_path=course_path)
                document["slides"] = document["slides"][:1]
                path.write_text(json.dumps(document | {"id": lesson_id}), encoding="utf-8")

            async with Wurst(root, kitty=False).run_test() as pilot:
                await pilot.press("left", "down", "right", "right")
                self.assertEqual(pilot.app.screen.query_one(LessonItem).entry.lesson.id, "powtorka")

                await pilot.press("left", "left", "up", "right", "down", "right")
                self.assertEqual(pilot.app.screen.query_one(LessonItem).entry.lesson.id, "rozmowa")

                await pilot.press("left", "right")
                self.assertEqual(pilot.app.screen.query_one(LessonItem).entry.lesson.id, "rozmowa")
                await pilot.press("right")
                screen = pilot.app.screen
                assert isinstance(screen, LessonScreen)
                self.assertEqual(screen.entry.lesson.id, "rozmowa")

    async def test_long_recognitions_scroll_without_hiding_navigation(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            create_lesson(root)
            audio = Mock(spec=Audio, wraps=FakeAudio())
            async with Wurst(root, audio=audio, kitty=False).run_test(size=(80, 24)) as pilot:
                await pilot.press("enter", "enter", "enter")
                screen = pilot.app.screen
                assert isinstance(screen, LessonScreen)
                await screen.move_to(5)
                slide = screen.slide
                assert isinstance(slide, Pronunciation)
                screen.pronunciation_result(slide, [
                    Recognition("Bonjour " * 42, 0.6),
                    Recognition("Salut " * 42, 0.3),
                    Recognition("Bonsoir " * 42, 0.1),
                ])
                await pilot.pause()
                feedback = screen.query_one("#lesson-feedback", VerticalScroll)
                self.assertGreater(feedback.max_scroll_y, 0)
                self.assertLessEqual(screen.query_one("#navigation").region.bottom, 24)
                feedback.focus()
                await pilot.press("pagedown")
                await pilot.wait_for_animation()
                self.assertGreater(feedback.scroll_y, 0)

    async def test_full_lesson_and_persisted_completion(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            create_lesson(root)
            audio = FakeAudio()
            with (
                patch.dict("os.environ", {"NO_COLOR": "1"}),
                patch("textual_image.renderable.tgp._send_tgp_message") as send_image,
            ):
                await self.run_lesson(root, audio, send_image)
            self.assertEqual(Progress(root / ".wurst" / "data.json").read(), {"proba"})
            async with Wurst(root, kitty=False).run_test() as pilot:
                await pilot.press("enter", "enter")
                item = pilot.app.screen.query_one(LessonItem)
                self.assertIn("✓", str(item.title_label.render()))

    async def run_lesson(self, root, audio, send_image):
        app = Wurst(root, audio=Mock(spec=Audio, wraps=audio), kitty=True)
        async with app.run_test(size=(100, 40)) as pilot:
            await pilot.press("enter", "enter", "enter")
            screen = pilot.app.screen
            assert isinstance(screen, LessonScreen)
            await pilot.press("right")
            self.assertEqual(screen.index, 1)
            image = screen.query_one("#card-image", TGPImage)
            strips = image.render_lines(image.size.region)
            image_id = next(
                call.kwargs["i"] for call in reversed(send_image.call_args_list) if call.kwargs.get("a") == "p"
            )
            placeholder = next(segment for strip in strips for segment in strip if "\U0010eeee" in segment.text)
            assert placeholder.style is not None and placeholder.style.color is not None
            self.assertEqual(
                placeholder.style.color.triplet, ((image_id >> 16) & 255, (image_id >> 8) & 255, image_id & 255),
            )
            await pilot.press("right")
            self.assertEqual(screen.index, 1)
            await pilot.press("enter")
            self.assertFalse(screen.query("#card-image"))
            await pilot.press("right")

            field = screen.query_one("#answer", Input)
            field.value = "cafe"
            await pilot.press("enter")
            self.assertTrue(screen.query_one("#next", Button).disabled)
            field.value = " CAFÉ ! "
            await pilot.press("enter")
            await pilot.press("right")

            self.assertTrue(screen.query_one("#choice-0", Button).disabled)
            await pilot.press("down")
            self.assertTrue(screen.query_one("#listen").has_focus)
            await pilot.press("enter")
            await screen.workers.wait_for_complete()
            self.assertTrue(screen.query_one("#choice-0").has_focus)
            await pilot.press("down")
            self.assertTrue(screen.query_one("#choice-1").has_focus)
            await pilot.press("enter")
            self.assertTrue(screen.query_one("#next", Button).disabled)
            self.assertEqual(audio.played[-1][0][0], "Au revoir.")
            await pilot.press("up")
            self.assertTrue(screen.query_one("#choice-0").has_focus)
            await pilot.press("enter")
            self.assertEqual(audio.played[-1][0][0], "Bonjour.")
            self.assertIn("To powitanie.", str(screen.query_one("#feedback", Static).render()))
            await pilot.press("right")

            await pilot.press("enter")
            await pilot.pause()
            self.assertEqual(audio.played[-1][1][0], "Deux euros.")
            screen.query_one("#answer", Input).value = "2"
            await pilot.press("enter")
            await pilot.press("right")

            self.assertEqual(audio.played[-1], audio.played[-2])

            self.assertEqual(str(screen.query_one(".slide-title", Static).content), "Bonjour ça va")

            for correct in (True, False, True):
                await pilot.pause(0.22)
                if screen.query_one("#listen").has_focus:
                    await pilot.press("down")
                self.assertTrue(screen.query_one("#record").has_focus)
                await pilot.press("enter")
                self.assertTrue(audio.recording)
                await pilot.pause(0.22)
                await pilot.press("enter")
                await screen.workers.wait_for_complete()
                self.assertEqual(
                    screen.query_one("#next", Button).disabled, not correct,
                    str(screen.query_one("#feedback", Static).render()),
                )
                feedback = str(screen.query_one("#feedback", Static).render())
                self.assertIn("60,0%", feedback)
                self.assertIn("30,0%", feedback)
                self.assertIn("10,0%", feedback)
                if correct:
                    await pilot.press("right")
                else:
                    await pilot.press("down")
                    self.assertTrue(screen.query_one("#replay").has_focus)
                    await pilot.press("enter")
                    await screen.workers.wait_for_complete()
                    self.assertEqual(audio.replayed, [screen.clip])
                    await pilot.press("up")

            self.assertEqual(audio.ipa_calls, [False, True, True])
            self.assertIsInstance(pilot.app.screen.query_one("#lessons"), ListView)

    async def test_refresh_reloads_lessons_and_flashcards_from_disk(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root)
            Progress(root / ".wurst" / "data.json").complete("proba")
            app = Wurst(root, audio=Mock(spec=Audio, wraps=FakeAudio()), kitty=False)
            async with app.run_test() as pilot:
                await pilot.press("enter", "enter")
                other = path.parent.with_name("00-nowa")
                other.mkdir()
                (other / "cup.png").write_bytes((path.parent / "cup.png").read_bytes())
                (other / "lesson.json").write_text(json.dumps(document | {"id": "nowa", "title": "Nowa lekcja"}))
                path.write_text(json.dumps(document | {"title": "Zmieniona lekcja"}))

                await pilot.press("r")
                menu = app.screen.query_one("#lessons", ListView)
                items = list(menu.query(LessonItem))
                self.assertEqual([item.entry.lesson.title for item in items], ["Nowa lekcja", "Zmieniona lekcja"])
                self.assertIs(menu.highlighted_child, items[1])
                self.assertIn("✓", str(items[1].title_label.render()))

                await pilot.press("escape", "escape", "down", "enter")
                screen = app.screen
                assert isinstance(screen, LessonScreen)
                self.assertEqual([entry.lesson.id for entry, _ in screen.session.slides], ["nowa", "proba"])

    async def test_flashcard_mode_uses_cards_from_each_lesson(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root)
            other = path.parent.with_name("02-powtorka")
            other.mkdir()
            (other / "cup.png").write_bytes((path.parent / "cup.png").read_bytes())
            document["id"] = "powtorka"
            (other / "lesson.json").write_text(json.dumps(document))
            audio = FakeAudio()
            app = Wurst(root, audio=Mock(spec=Audio, wraps=audio), kitty=False)
            async with app.run_test() as pilot:
                await pilot.press("down", "enter")
                screen = pilot.app.screen
                assert isinstance(screen, LessonScreen)
                self.assertEqual(screen.session.title, "Tryb fiszek")
                for source in (path.parent, other):
                    card = screen.slide
                    assert isinstance(card, Flashcard) and card.front.image is not None
                    self.assertEqual(screen.entry.image_path(card.front.image), (source / "cup.png").resolve())
                    self.assertFalse(screen.can_advance())
                    await pilot.press("enter")
                    await pilot.click("#listen")
                    await screen.workers.wait_for_complete()
                    await pilot.press("right")
                self.assertEqual(len(audio.played), 2)
                self.assertIsInstance(pilot.app.screen.query_one("#lessons"), ListView)
                self.assertFalse((root / ".wurst" / "data.json").exists())

    async def test_lesson_flashcard_shortcuts_use_only_highlighted_lesson(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root)
            other = path.parent.with_name("02-powtorka")
            other.mkdir()
            (other / "cup.png").write_bytes((path.parent / "cup.png").read_bytes())
            (other / "lesson.json").write_text(json.dumps(document | {"id": "powtorka", "title": "Powtórka"}))
            audio = FakeAudio()
            app = Wurst(root, audio=Mock(spec=Audio, wraps=audio), kitty=False)
            async with app.run_test() as pilot:
                root_menu = app.screen.query_one("#lessons", ListView)
                await pilot.press("down", "f", "g")
                self.assertIs(app.screen.query_one("#lessons", ListView), root_menu)

                await pilot.press("up", "enter", "enter")
                menu = app.screen.query_one("#lessons", ListView)
                await pilot.press("down", "f")
                screen = app.screen
                assert isinstance(screen, LessonScreen)
                self.assertEqual(screen.session.title, "Powtórka")
                self.assertEqual([(entry.lesson.id, card.id) for entry, card in screen.session.slides], [
                    ("powtorka", "card"),
                ])
                await pilot.press("enter")
                await pilot.click("#listen")
                await screen.workers.wait_for_complete()
                self.assertEqual(len(audio.played), 1)
                await pilot.press("right")
                self.assertIs(app.screen.query_one("#lessons", ListView), menu)

                await pilot.press("g")
                game = app.screen
                assert isinstance(game, FlashcardGame)
                self.assertEqual([(entry.lesson.id, card.id) for entry, card in game.cards], [
                    ("powtorka", "card"),
                ])
                game.query_one("#answer", Input).value = "un café"
                await pilot.press("enter")
                plural = game.query_one("#plural-answer", Input)
                self.assertIs(game.focused, plural)
                self.assertIn("0 / 1", str(game.query_one("#position", Static).render()))
                plural.value = "des cafés"
                await pilot.press("enter")
                self.assertIn("1 / 1", str(game.query_one("#position", Static).render()))
                await pilot.press("escape")
                self.assertIs(app.screen.query_one("#lessons", ListView), menu)
                self.assertFalse((root / ".wurst" / "data.json").exists())

    async def test_module_flashcard_game_uses_all_cards_from_only_that_module(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root)
            other = path.parent.with_name("02-powtorka")
            other.mkdir()
            (other / "cup.png").write_bytes((path.parent / "cup.png").read_bytes())
            (other / "lesson.json").write_text(json.dumps(document | {"id": "powtorka"}))
            for course_path, lesson_id in [("A1/02-rozmowy", "rozmowa"), ("A2/01-wymowa", "wymowa")]:
                outside_path, outside_lesson = create_lesson(root, course_path=course_path)
                outside_path.write_text(json.dumps(outside_lesson | {"id": lesson_id, "slides": outside_lesson["slides"][1:2]}))

            app = Wurst(root, kitty=False)
            async with app.run_test() as pilot:
                self.assertFalse(app.errors)
                await pilot.press("enter")
                menu = pilot.app.screen.query_one("#lessons", ListView)
                await pilot.press("g")
                game = pilot.app.screen
                assert isinstance(game, FlashcardGame)
                self.assertEqual(game.total, 2)
                self.assertCountEqual(
                    [(entry.lesson.id, card.id) for entry, card in game.cards],
                    [("proba", "card"), ("powtorka", "card")],
                )
                await pilot.press("escape")
                self.assertIs(pilot.app.screen.query_one("#lessons", ListView), menu)

                await pilot.press("down", "g")
                game = pilot.app.screen
                assert isinstance(game, FlashcardGame)
                self.assertEqual([(entry.lesson.id, card.id) for entry, card in game.cards], [("rozmowa", "card")])
                await pilot.press("escape", "up", "enter")
                lesson_menu = pilot.app.screen.query_one("#lessons", ListView)
                self.assertEqual(list(lesson_menu.children), list(lesson_menu.query(LessonItem)))

    async def test_flashcard_game_retries_and_counts_only_mastered_cards(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root)
            other = path.parent.with_name("02-herbata")
            other.mkdir()
            (other / "cup.png").write_bytes((path.parent / "cup.png").read_bytes())
            card = document["slides"][1]
            card["front"]["pl"] = "herbata"
            card["back"]["de"] = "«un thé»"
            del card["back"]["forms"]
            (other / "lesson.json").write_text(json.dumps(document | {"id": "herbata", "slides": [card]}))
            async with Wurst(root, kitty=False).run_test() as pilot:
                with patch("wurst.screens.flashcard_game.shuffle", side_effect=list.reverse) as shuffle_deck:
                    await pilot.press("down", "down", "enter")
                    shuffle_deck.assert_called_once()
                screen = pilot.app.screen
                for prompt, progress, answer, plural, incorrect in [
                    ("herbata", "0 / 2", "unthé", None, True),
                    ("kawa", "0 / 2", "un café", "descafés", True),
                    ("herbata", "0 / 2", "un thé", None, False),
                    ("kawa", "1 / 2", " «UN, CAFÉ!» ", " «DES, CAFÉS!» ", False),
                ]:
                    self.assertIn(prompt, str(screen.query_one(".slide-title", Static).render()))
                    self.assertIn(progress, str(screen.query_one("#position", Static).render()))
                    field = screen.focused
                    assert isinstance(field, Input)
                    field.value = answer
                    if plural is None:
                        self.assertFalse(screen.query("#plural-answer"))
                    else:
                        screen.query_one("#plural-answer", Input).value = plural
                    await pilot.press("enter")
                    self.assertEqual(screen.query_one("#feedback").has_class("error"), incorrect)
                    if plural and incorrect:
                        self.assertIn("des cafés", str(screen.query_one("#feedback", Static).render()))
                self.assertIn("2 / 2", str(screen.query_one("#position", Static).render()))
                await pilot.press("enter")
                self.assertIsInstance(pilot.app.screen.query_one("#lessons"), ListView)
                self.assertFalse((root / ".wurst" / "data.json").exists())

    async def test_app_migrates_existing_progress(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            previous = root / "data.json"
            Progress(previous).complete("proba")

            app = Wurst(root, audio=Mock(spec=Audio, wraps=FakeAudio()))
            async with app.run_test():
                self.assertEqual(app.completed, {"proba"})

            self.assertFalse(previous.exists())
            self.assertEqual(Progress(root / ".wurst" / "data.json").read(), {"proba"})

    def test_invalid_lesson_does_not_hide_the_valid_one(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root, course_path="01-wymowa")
            bad = path.parent.with_name("02-bledna") / "lesson.json"
            bad.parent.mkdir()
            document["slides"] = [document["slides"][3] | {"correctChoiceId": "brak"}]
            bad.write_text(json.dumps(document))
            with self.assertLogs("wurst.lessons", level="ERROR") as logs:
                entries, errors = discover_lessons(root / "lessons")
            self.assertEqual([entry.lesson.id for entry in entries], ["proba"])
            self.assertEqual(entries[0].level, "A1")
            self.assertIn("Niepoprawna lekcja", errors[0])
            self.assertIn("correctChoiceId must refer to one of the choices.", logs.output[0])

    def test_corrupt_progress_is_preserved(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "data.json"
            path.write_text("{")
            with self.assertRaises(ValueError):
                Progress(path).complete("proba")
            self.assertEqual(path.read_text(), "{")

    def test_answer_normalization_keeps_french_spelling(self):
        self.assertTrue(matches_answer("  C’EST   UN CAFÉ ! ", ["C'est un café."]))
        self.assertFalse(matches_answer("cafe", ["café"]))
        self.assertTrue(matches_answer("t y", ["ty"], ipa=True))
        self.assertFalse(matches_answer("tu", ["ty"], ipa=True))
