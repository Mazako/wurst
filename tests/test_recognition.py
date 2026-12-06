import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
from transformers import Wav2Vec2CTCTokenizer

from wurst.audio import Audio, Clip
from wurst.recognition import (
    QwenChunk,
    best_distinct,
    ctc_prefix_scores,
    phoneme_candidates,
    relative_scores,
    search_transcripts,
    transcription_key,
)


class RecognitionTests(unittest.TestCase):
    def test_silence_returns_no_candidates_without_loading_models(self):
        with TemporaryDirectory() as temporary:
            audio = Audio(Path(temporary))
            silent = Clip(np.zeros(16000, dtype=np.float32), 16000)
            self.assertEqual(audio.recognize(silent, ipa=True), [])
            self.assertEqual(audio.recognize(silent, ipa=False), [])

    def test_ctc_sums_alignments_and_requires_blank_for_repeated_phonemes(self):
        frame_probs = np.array([[0.2, 0.8], [0.6, 0.4], [0.2, 0.8]], dtype=np.float32)
        paths = {tokens: np.exp(score) for tokens, score in ctc_prefix_scores(np.log(frame_probs), 0, set(), Event())}
        self.assertAlmostEqual(paths[(1, 1)], 0.384)
        self.assertAlmostEqual(paths[(1,)], 0.592)
        self.assertAlmostEqual(paths[()], 0.024)

    def test_ctc_includes_delimiters_and_sums_equivalent_hypotheses(self):
        with TemporaryDirectory() as temporary:
            vocab = {token: index for index, token in enumerate(("[PAD]", "y", "u", "i", "a", "|", "[UNK]"))}
            path = Path(temporary) / "vocab.json"
            path.write_text(json.dumps(vocab))
            tokenizer = Wav2Vec2CTCTokenizer(str(path), pad_token="[PAD]", unk_token="[UNK]")
            processor = SimpleNamespace(tokenizer=tokenizer, batch_decode=tokenizer.batch_decode)
            blank = vocab["[PAD]"]

            log_probs = np.full((2, len(tokenizer)), -np.inf, dtype=np.float32)
            log_probs[:, :6] = np.log([[0.01, 0.95, 0.01, 0.01, 0.01, 0.01], [0.01, 0.001, 0.19, 0.18, 0.17, 0.449]])
            results = phoneme_candidates(log_probs, processor, blank, Event())
            self.assertEqual([result.text for result in results], ["y", "yu", "yi"])

            log_probs.fill(-np.inf)
            log_probs[:, [0, 1, 2, 5]] = np.log([[0.1, 0.6, 0.1, 0.2], [0.1, 0.2, 0.3, 0.4]])
            results = phoneme_candidates(log_probs, processor, blank, Event())
            self.assertEqual([result.text for result in results], ["y", "yu", "u"])
            self.assertAlmostEqual(results[0].score, 0.48 / (0.48 + 0.18 + 0.17))

            log_probs = np.full((1, len(tokenizer)), -np.inf, dtype=np.float32)
            log_probs[0, :3] = np.log([0.4, 0.35, 0.25])
            results = phoneme_candidates(log_probs, processor, blank, Event())
            self.assertEqual([result.text for result in results], ["y", "u"])

    def test_transcript_variants_differing_only_in_punctuation_and_case_share_one_place(self):
        candidates = [("", -0.5), ("Café !", -1.0), ("café", -2.0), ("Le café", -3.0), ("Un café.", -4.0)]
        results = relative_scores(best_distinct(candidates, transcription_key))
        self.assertEqual([result.text for result in results], ["Café !", "Le café", "Un café."])
        self.assertAlmostEqual(sum(result.score for result in results), 1.0)

    def test_qwen_uses_ranked_completions_and_falls_back_to_partial_text_at_limit(self):
        chunk = Mock(spec=QwenChunk)
        chunk.endings = {0}
        chunk.decode.side_effect = {(1,): "Bonsoir", (2,): "Bonjour", (1, 3): "Bonsoir à tous"}.__getitem__
        chunk.options.side_effect = [
            [(0, 1, -0.2), (0, 2, -0.3)],
            [(1, 0, -0.4), (0, 0, -0.5), (0, 3, -0.6)],
        ]
        self.assertEqual(search_transcripts(chunk, Event(), max_tokens=2), [("Bonjour", -0.4), ("Bonsoir", -0.5)])
        self.assertEqual(chunk.advance.call_count, 1)

        chunk.options.side_effect = [[(0, 1, -0.2), (0, 2, -0.3)], [(0, 3, -0.6)]]
        self.assertEqual(search_transcripts(chunk, Event(), max_tokens=2), [("Bonsoir à tous", -0.6)])

    def test_qwen_stops_before_advancing_another_step(self):
        stop = Event()
        chunk = Mock(spec=QwenChunk)
        chunk.endings = {0}
        chunk.decode.return_value = "Bonjour"

        def options(beams):
            stop.set()
            return [(0, 1, -0.2)]

        chunk.options.side_effect = options
        self.assertEqual(search_transcripts(chunk, stop), [])
        chunk.options.assert_called_once()
        chunk.advance.assert_not_called()
