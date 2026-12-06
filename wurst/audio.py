from __future__ import annotations

import json
import logging
import wave
from collections.abc import Iterable
from dataclasses import dataclass
from hashlib import sha256
from math import gcd
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event, RLock
from typing import cast

import numpy as np
import sounddevice as sd
import torch
from huggingface_hub import snapshot_download
from mlx_audio.stt.models.qwen3_asr import Qwen3ASRModel
from mlx_audio.stt.utils import load_model as load_stt_model
from mlx_audio.tts.models.qwen3_tts import Model as QwenModel
from mlx_audio.tts.utils import load_model as load_tts_model
from numpy.typing import NDArray
from scipy.signal import resample_poly
from tqdm import tqdm
from transformers import AutoModelForCTC, AutoProcessor

from .recognition import Recognition, phoneme_candidates, transcribe_candidates

logger = logging.getLogger(__name__)

MODELS = {
    "voice-design": "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit",
    "tts": "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit",
    "qwen3-asr": "mlx-community/Qwen3-ASR-1.7B-8bit",
    "ipa": "facebook/wav2vec2-xlsr-53-espeak-cv-ft",
}

VOICES = {
    "camille": "A native Standard German female speaker, clear and calm, medium pitch.",
    "luc": "A native Standard German male speaker, warm, low voice, clear articulation.",
    "claire": (
        "A mature native Standard German woman with a low alto speaking voice, "
        "warm, rounded resonance, relaxed delivery and clear conversational articulation."
    ),
    "hugo": "A native Standard German male speaker, lighter timbre, clear conversational speech.",
}

VOICE_TEXT = "Guten Tag. Haben Sie einen Moment Zeit? Ich würde Ihnen gerne eine Frage stellen."


class AudioError(RuntimeError):
    def __init__(self, message: str, user_message: str) -> None:
        super().__init__(message)
        self.user_message = user_message


def audio_error_message(error: Exception, fallback: str) -> str:
    return error.user_message if isinstance(error, AudioError) else fallback


@dataclass(frozen=True)
class Clip:
    samples: NDArray[np.float32]
    rate: int

    def at_rate(self, rate: int) -> NDArray[np.float32]:
        if self.rate == rate:
            return self.samples

        divisor = gcd(self.rate, rate)
        return resample_poly(self.samples, rate // divisor, self.rate // divisor).astype("float32")


class Audio:
    def __init__(self, directory: Path) -> None:
        tqdm.set_lock(RLock())
        self.directory = directory
        self._recording = None
        self._parts = []
        self._overrun = False
        self._tts = None
        self._qwen_asr = None
        self._ipa = None

    def _model_path(self, name: str) -> Path:
        path = self.directory / "models" / name
        if not (path / "config.json").is_file():
            raise AudioError(
                f"Audio model {name!r} is missing. Run setup-audio.",
                "Brak modelu audio. Uruchom setup-audio.",
            )
        return path

    def start_recording(self) -> None:
        if self._recording is not None:
            raise AudioError("A recording is already in progress.", "Nagranie jest już w toku.")
        self._parts = []
        self._overrun = False

        def collect(data, frames, time, status):
            if status.input_overflow:
                self._overrun = True
            self._parts.append(data[:, 0].copy())

        stream = sd.InputStream(channels=1, dtype="float32", callback=collect)
        try:
            stream.start()
        except Exception:
            stream.close()
            raise
        self._recording = stream

    def cancel_recording(self) -> None:
        stream = self._recording
        self._recording = None
        if stream is not None:
            try:
                stream.abort()
            finally:
                stream.close()
        self._parts = []

    def stop_recording(self) -> Clip:
        stream = self._recording
        if stream is None:
            raise AudioError("No recording is in progress.", "Najpierw rozpocznij nagranie.")
        self._recording = None
        rate = round(stream.samplerate)
        try:
            stream.stop()
        finally:
            stream.close()
        parts, self._parts = self._parts, []
        if not parts or self._overrun:
            raise AudioError(
                "The full recording could not be captured.",
                "Nie udało się nagrać całej próby. Spróbuj ponownie.",
            )
        return Clip(np.concatenate(parts), rate)

    def play(self, clip: Clip, stop: Event) -> None:
        if stop.is_set():
            return
        rate = round(sd.query_devices(kind="output")["default_samplerate"])
        samples = clip.at_rate(rate)
        with sd.OutputStream(samplerate=rate, channels=1, dtype="float32") as stream:
            for index in range(0, len(samples), 1024):
                if stop.is_set():
                    stream.abort()
                    return
                stream.write(samples[index:index + 1024].reshape(-1, 1))

    def speak(self, clips: Iterable[tuple[str, str]], stop: Event) -> None:
        for text, voice in clips:
            if stop.is_set():
                return
            self.play(read_wave(self.synthesize(text, voice)), stop)

    def synthesize(self, text: str, voice: str) -> Path:
        reference = self._reference(voice)
        key = json.dumps([MODELS["tts"], voice, VOICE_TEXT, text], ensure_ascii=False).encode()
        digest = sha256(key + reference.read_bytes()).hexdigest()
        path = self.directory / "cache" / f"{digest}.wav"
        if path.exists():
            return path

        write_wave(path, self._generate_clip(text, reference))
        return path

    def _reference(self, voice: str) -> Path:
        reference = self.directory / "voices" / f"{voice}.wav"
        if not reference.is_file():
            raise AudioError(
                f"Voice sample {voice!r} is missing. Run setup-audio.",
                "Brak próbki głosu. Uruchom setup-audio.",
            )
        return reference

    def speak_freestyle(self, text: str, voice: str, stop: Event) -> None:
        if not stop.is_set():
            self.play(self._generate_clip(text, self._reference(voice)), stop)

    def _generate_clip(self, text: str, reference: Path) -> Clip:
        if self._tts is None:
            self._tts = cast(QwenModel, load_tts_model(self._model_path("tts")))
        results = self._tts.generate(
            text=text, lang_code="german", ref_audio=str(reference), ref_text=VOICE_TEXT
        )
        return collect_audio(results)

    def transcribe(self, clip: Clip, stop: Event | None = None) -> list[Recognition]:
        stop = stop or Event()
        if stop.is_set() or not clip.samples.any():
            return []
        if self._qwen_asr is None:
            self._qwen_asr = cast(Qwen3ASRModel, load_stt_model(self._model_path("qwen3-asr")))
        return transcribe_candidates(self._qwen_asr, clip.at_rate(self._qwen_asr.sample_rate), stop)

    def recognize(self, clip: Clip, ipa: bool, stop: Event | None = None) -> list[Recognition]:
        return self.recognize_phonemes(clip, stop) if ipa else self.transcribe(clip, stop)

    def recognize_phonemes(self, clip: Clip, stop: Event | None = None) -> list[Recognition]:
        stop = stop or Event()
        if stop.is_set() or not clip.samples.any():
            return []
        samples = clip.at_rate(16000)
        if self._ipa is None:
            path = self._model_path("ipa")
            processor = AutoProcessor.from_pretrained(path, local_files_only=True)
            model = AutoModelForCTC.from_pretrained(path, local_files_only=True)
            self._ipa = processor, model.eval()
        if stop.is_set():
            return []
        processor, model = self._ipa
        inputs = processor(samples, sampling_rate=16000, return_tensors="pt")
        with torch.inference_mode():
            log_probs = model(**inputs).logits[0].log_softmax(dim=-1, dtype=torch.float32)
        return phoneme_candidates(log_probs.cpu().numpy(), processor, model.config.pad_token_id, stop)


def collect_audio(results) -> Clip:
    parts = list(results)
    if not parts:
        raise AudioError("The model produced no audio.", "Model nie wygenerował dźwięku.")
    samples = np.concatenate([np.asarray(item.audio, dtype=np.float32).reshape(-1) for item in parts])
    return Clip(samples, int(parts[0].sample_rate))


def read_wave(path: Path) -> Clip:
    with wave.open(str(path)) as file:
        rate = file.getframerate()
        samples = np.frombuffer(file.readframes(file.getnframes()), dtype="<i2").astype(np.float32)
        samples /= 32768
    return Clip(samples, rate)


def write_wave(path: Path, clip: Clip) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".wav", delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        samples = (np.clip(clip.samples, -1, 1) * 32767).astype("<i2")
        with wave.open(str(temporary_path), "wb") as file:
            file.setparams((1, 2, clip.rate, 0, "NONE", ""))
            file.writeframes(samples.tobytes())
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def prepare_audio(directory: Path) -> None:
    for name, repo in MODELS.items():
        logger.info("Downloading %s.", repo)
        snapshot_download(
            repo_id=repo,
            local_dir=directory / "models" / name,
            ignore_patterns=["*.onnx", "*.h5", "*.msgpack"] + ([] if name == "ipa" else ["*.bin"]),
        )

    designer = None
    for voice, instruction in VOICES.items():
        reference = directory / "voices" / f"{voice}.wav"
        if reference.exists():
            continue
        if designer is None:
            designer = cast(QwenModel, load_tts_model(directory / "models" / "voice-design"))
        logger.info("Generating the local voice sample for %s.", voice)
        results = designer.generate_voice_design(VOICE_TEXT, instruct=instruction, language="german")
        write_wave(reference, collect_audio(results))
    logger.info("Audio models and voice samples are ready.")
