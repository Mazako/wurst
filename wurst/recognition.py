from collections.abc import Callable, Iterable
from dataclasses import dataclass
from math import exp, inf, isfinite
from operator import itemgetter
from threading import Event
from typing import cast
from unicodedata import name

import mlx.core as mx
import numpy as np
from mlx_audio.stt.models.qwen3_asr import Qwen3ASRModel
from mlx_audio.stt.models.qwen3_asr.qwen3_asr import split_audio_into_chunks
from numpy.typing import NDArray

from .answers import normalize_ipa, normalize_text, pronunciation_text

RESULT_COUNT = 3
TEXT_BEAM_WIDTH = 8
IPA_BEAM_WIDTH = 16
QWEN_TOKEN_LIMIT = 8192
QWEN_STEPS_AFTER_COMPLETION = 24


@dataclass(frozen=True)
class Recognition:
    text: str
    score: float


def format_recognitions(results: list[Recognition]) -> str:
    if not results:
        return "Nie udało się rozpoznać wypowiedzi."

    lines = ["Rozpoznano (oceny względne)"]
    for result in results:
        percent = f"{result.score:.1%}".replace(".", ",") if result.score >= 0.001 else "<0,1%"
        lines.append(f"{result.text} ({percent})")
    return "\n".join(lines)


def transcription_key(text: str) -> str:
    return normalize_text(pronunciation_text(text))


def uses_latin_script(text: str) -> bool:
    return all(
        character.isascii()
        or not (character.isalpha() or character.isdecimal())
        or "LATIN" in name(character, "")
        for character in text
    )


def best_distinct(
    candidates: Iterable[tuple[str, float]],
    normalize: Callable[[str], str],
) -> list[tuple[str, float]]:
    scores = {}
    for text, score in sorted(candidates, key=itemgetter(1), reverse=True):
        key = normalize(text)
        if key and key not in scores and isfinite(score):
            scores[key] = (text, score)
        if len(scores) == RESULT_COUNT:
            break
    return list(scores.values())


def relative_scores(candidates: list[tuple[str, float]]) -> list[Recognition]:
    if not candidates:
        return []
    best_score = candidates[0][1]
    weights = [(text, exp(score - best_score)) for text, score in candidates]
    total = sum(weight for _, weight in weights)
    return [Recognition(text, weight / total) for text, weight in weights]


def transcribe_candidates(model: Qwen3ASRModel, samples: NDArray[np.float32], stop: Event) -> list[Recognition]:
    combined = []
    for chunk, _ in split_audio_into_chunks(samples, sr=model.sample_rate, chunk_duration=60.0):
        if stop.is_set():
            return []
        if not chunk.any():
            continue
        candidates = search_transcripts(QwenChunk(model, chunk), stop)
        if stop.is_set():
            return []
        if candidates:
            combined = best_distinct(
                (
                    (f"{text} {suffix}".strip(), score + suffix_score)
                    for text, score in combined or [("", 0.0)]
                    for suffix, suffix_score in candidates
                ),
                transcription_key,
            )
    return relative_scores(combined)


@dataclass(frozen=True)
class TextBeam:
    tokens: tuple[int, ...]
    text: str
    score: float


class QwenChunk:
    def __init__(self, model: Qwen3ASRModel, samples: NDArray[np.float32]) -> None:
        self._model = model
        tokenizer = model._tokenizer
        if tokenizer is None:
            raise RuntimeError("The Qwen tokenizer has not been loaded.")
        self._tokenizer = tokenizer
        self.endings = model._eos_token_ids()
        blocked = set(tokenizer.get_added_vocab().values()) - self.endings
        self._blocked = mx.array(sorted(blocked), dtype=mx.int32)

        features, mask, audio_tokens = model._preprocess_audio(samples)
        prompt = model._build_prompt(audio_tokens, "German")
        embeddings = model._build_inputs_embeds(prompt, model.get_audio_features(features, mask))
        self._cache = model.make_cache()
        model.model(inputs_embeds=embeddings[:, :-1], cache=self._cache)
        self._logits = model(prompt[:, -1:], input_embeddings=embeddings[:, -1:], cache=self._cache)[:, -1]

    def decode(self, tokens: tuple[int, ...]) -> str:
        return self._tokenizer.decode(list(tokens), skip_special_tokens=True)

    def options(self, beams: list[TextBeam]) -> list[tuple[int, int, float]]:
        logits = self._logits.astype(mx.float32)
        log_probs = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
        log_probs[:, self._blocked] = -mx.inf
        scores = log_probs + mx.array([beam.score for beam in beams])[:, None]
        vocab_size = scores.shape[1]
        flat_scores = scores.reshape(-1)
        pool_size = min(4 * TEXT_BEAM_WIDTH, flat_scores.size)
        indices = mx.argpartition(-flat_scores, pool_size - 1)[:pool_size]
        indices = indices[mx.argsort(-flat_scores[indices])]
        best_indices = cast(list[int], indices.tolist())
        best_scores = cast(list[float], flat_scores[indices].tolist())
        options = []
        for index, score in zip(best_indices, best_scores, strict=True):
            if isfinite(score):
                parent, token = divmod(index, vocab_size)
                options.append((parent, token, score))
        return options

    def advance(self, continuations: list[tuple[int, TextBeam]]) -> None:
        parents = [parent for parent, _ in continuations]
        if parents != list(range(self._logits.shape[0])):
            parent_indices = mx.array(parents)
            for layer in self._cache:
                keys, values = layer.state
                layer.state = keys[parent_indices], values[parent_indices]
        tokens = mx.array([[beam.tokens[-1]] for _, beam in continuations])
        self._logits = self._model(tokens, cache=self._cache)[:, -1]


def expand_text_beams(
    chunk: QwenChunk,
    beams: list[TextBeam],
) -> tuple[list[tuple[int, TextBeam]], list[tuple[str, float]]]:
    completed = []
    distinct: dict[str, tuple[int, TextBeam]] = {}
    duplicates = []
    for rank, (parent, token, score) in enumerate(chunk.options(beams)):
        beam = beams[parent]
        if token in chunk.endings:
            if rank < 2 * TEXT_BEAM_WIDTH and "\ufffd" not in beam.text:
                completed.append((beam.text.strip(), score))
            continue
        if len(distinct) == TEXT_BEAM_WIDTH:
            continue

        tokens = (*beam.tokens, token)
        text = chunk.decode(tokens)
        if not uses_latin_script(text.rstrip("\ufffd")):
            continue
        continuation = (parent, TextBeam(tokens, text, score))
        key = transcription_key(text)
        if key in distinct:
            duplicates.append(continuation)
        else:
            distinct[key] = continuation

    spare = TEXT_BEAM_WIDTH - len(distinct)
    continuations = [*distinct.values(), *duplicates[:spare]]
    continuations.sort(key=lambda continuation: continuation[1].score, reverse=True)
    return continuations, completed


def search_transcripts(
    chunk: QwenChunk, stop: Event, max_tokens: int = QWEN_TOKEN_LIMIT,
) -> list[tuple[str, float]]:
    beams = [TextBeam((), "", 0.0)]
    finished = []
    best_score = -inf
    best_completion_step = 0

    for step in range(1, max_tokens + 1):
        if stop.is_set():
            return []
        continuations, completed = expand_text_beams(chunk, beams)
        if stop.is_set():
            return []
        finished = best_distinct([*finished, *completed], transcription_key)
        if not continuations:
            return finished
        if finished and finished[0][1] > best_score:
            best_completion_step = step
            best_score = finished[0][1]
        best_active_score = continuations[0][1].score
        if len(finished) == RESULT_COUNT and finished[-1][1] >= best_active_score:
            return finished
        if (
            best_completion_step
            and step - best_completion_step >= QWEN_STEPS_AFTER_COMPLETION
            and best_score >= best_active_score
        ):
            return finished
        beams = [beam for _, beam in continuations]
        if step < max_tokens:
            chunk.advance(continuations)

    partial = ((beam.text.strip(), beam.score) for beam in beams if "\ufffd" not in beam.text)
    return finished or best_distinct(partial, transcription_key)


def ctc_prefix_scores(
    log_probs: NDArray[np.float32],
    blank: int,
    ignored: set[int],
    stop: Event,
) -> list[tuple[tuple[int, ...], float]]:
    impossible = -inf
    beams: dict[tuple[int, ...], list[float]] = {(): [0.0, impossible]}
    tokens = [token for token in range(log_probs.shape[1]) if token not in ignored and token != blank]

    for frame in log_probs.tolist():
        if stop.is_set():
            return []
        next_beams: dict[tuple[int, ...], list[float]] = {}
        for prefix, (blank_score, token_score) in beams.items():
            total = np.logaddexp(blank_score, token_score)
            same = next_beams.setdefault(prefix, [impossible, impossible])
            same[0] = total + frame[blank]

            for token in tokens:
                previous = total
                if prefix and token == prefix[-1]:
                    same[1] = np.logaddexp(same[1], token_score + frame[token])
                    previous = blank_score
                extended = next_beams.setdefault(prefix + (token,), [impossible, impossible])
                extended[1] = np.logaddexp(extended[1], previous + frame[token])

        ranked = sorted(next_beams.items(), key=lambda item: np.logaddexp(item[1][0], item[1][1]), reverse=True)
        beams = dict(ranked[:IPA_BEAM_WIDTH])

    return [
        (prefix, float(np.logaddexp(blank_score, token_score)))
        for prefix, (blank_score, token_score) in beams.items()
    ]


def phoneme_candidates(log_probs: NDArray[np.float32], processor, blank: int, stop: Event) -> list[Recognition]:
    tokenizer = processor.tokenizer
    ignored = set(tokenizer.all_special_ids) - {tokenizer.word_delimiter_token_id}
    paths = ctc_prefix_scores(log_probs, blank, ignored, stop)
    if not paths or stop.is_set():
        return []
    texts = processor.batch_decode(
        [list(tokens) for tokens, _ in paths], group_tokens=False, skip_special_tokens=True,
    )
    scores = {}
    for text, (_, score) in zip(texts, paths, strict=True):
        key = normalize_ipa(text)
        if key and isfinite(score):
            scores[key] = float(np.logaddexp(scores.get(key, -inf), score))

    return relative_scores(sorted(scores.items(), key=itemgetter(1), reverse=True)[:RESULT_COUNT])
