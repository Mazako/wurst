import asyncio
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import Mock, patch

import numpy as np
from textual.widgets import Button, Input, Static

from wurst.app import Wurst
from wurst.audio import Audio, Clip
from wurst.recognition import Recognition
from wurst.screens.freestyle import PhonemFreestyle, SttFreestyle


class FreestyleTests(unittest.IsolatedAsyncioTestCase):
    async def test_tts_generates_each_time_with_one_voice_per_visit(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            audio = Audio(root)
            voices = root / "voices"
            voices.mkdir()
            (voices / "luc.wav").touch()
            clip = Clip(np.zeros(16, dtype=np.float32), 16000)
            with (
                patch("wurst.screens.freestyle.choice", side_effect=["luc", "claire"]) as choose,
                patch.object(audio, "_generate_clip", return_value=clip) as generate,
                patch.object(audio, "play") as play,
            ):
                async with Wurst(root, audio=audio).run_test() as pilot:
                    await pilot.press("enter")
                    screen = pilot.app.screen
                    screen.query_one(Input).value = "Bonjour."
                    for _ in range(2):
                        await pilot.press("enter")
                        await screen.workers.wait_for_complete()
                    self.assertEqual(generate.call_count, 2)
                    generate.assert_called_with("Bonjour.", voices / "luc.wav")
                    self.assertEqual(play.call_count, 2)
                    self.assertFalse((root / "cache").exists())
                    choose.assert_called_once()
                    await pilot.press("escape", "enter")
                    self.assertIn("Claire", str(pilot.app.screen.query_one("#objective", Static).render()))

    async def test_stt_transcribes_and_releases_microphone_on_exit(self):
        with TemporaryDirectory() as temporary:
            audio = Mock(spec=Audio)
            audio.transcribe.return_value = [
                Recognition("Un café.", 0.8), Recognition("Un quai.", 0.15), Recognition("Un cas.", 0.05),
            ]
            async with Wurst(Path(temporary), audio=audio).run_test() as pilot:
                await pilot.press("down", "enter")
                screen = pilot.app.screen
                assert isinstance(screen, SttFreestyle)
                for _ in range(2):
                    screen.query_one(Button).press()
                    await pilot.pause()
                await screen.workers.wait_for_complete()
                audio.transcribe.assert_called_once_with(audio.stop_recording.return_value, screen.stop_audio)
                feedback = str(screen.query_one("#feedback", Static).render())
                self.assertIn("Un café. (80,0%)\nUn quai. (15,0%)\nUn cas. (5,0%)", feedback)
                screen.query_one(Button).press()
                await pilot.pause()
                await pilot.press("escape")
                audio.cancel_recording.assert_called_once()

    async def test_phonem_freestyle_recognizes_ipa_from_the_main_menu(self):
        with TemporaryDirectory() as temporary:
            audio = Mock(spec=Audio)
            audio.recognize_phonemes.return_value = [Recognition("ty", 0.9), Recognition("tu", 0.1)]
            async with Wurst(Path(temporary), audio=audio).run_test() as pilot:
                await pilot.press("down", "down", "enter")
                screen = pilot.app.screen
                assert isinstance(screen, PhonemFreestyle)
                for _ in range(2):
                    screen.query_one(Button).press()
                    await pilot.pause()
                await screen.workers.wait_for_complete()
                audio.recognize_phonemes.assert_called_once_with(audio.stop_recording.return_value, screen.stop_audio)
                audio.transcribe.assert_not_called()
                self.assertIn("ty (90,0%)\ntu (10,0%)", str(screen.query_one("#feedback", Static).render()))

    async def test_stt_exit_signals_running_transcription(self):
        with TemporaryDirectory() as temporary:
            audio = Mock(spec=Audio)
            started = Event()
            stopped = Event()

            def transcribe(clip, stop):
                started.set()
                if stop.wait(timeout=3):
                    stopped.set()
                return []

            audio.transcribe.side_effect = transcribe
            async with Wurst(Path(temporary), audio=audio).run_test() as pilot:
                await pilot.press("down", "enter")
                screen = pilot.app.screen
                for _ in range(2):
                    screen.query_one(Button).press()
                    await pilot.pause()
                self.assertTrue(await asyncio.to_thread(started.wait, 1))
                await pilot.press("escape")
                self.assertTrue(await asyncio.to_thread(stopped.wait, 1))
