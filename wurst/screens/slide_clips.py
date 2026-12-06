from hashlib import sha256

from ..audio import VOICES
from ..lessons import Flashcard, Listening, Pronunciation, Slide, Translation


def slide_clips(lesson_id: str, slide: Slide, *, answers: bool = False) -> list[tuple[str, str]]:
    if answers:
        if isinstance(slide, Translation):
            texts = slide.answersDe
        elif isinstance(slide, Listening) and slide.choices:
            texts = [choice.textDe or choice.text for choice in slide.choices]
        else:
            return []
        lines = [("client", text) for text in texts]
    elif isinstance(slide, Flashcard):
        lines = [("narrator", slide.back.de), ("narrator", slide.back.example.de)]
    elif isinstance(slide, Listening):
        lines = [(u.role, u.textDe) for u in slide.utterances] if slide.utterances else [("narrator", slide.textDe)]
    elif isinstance(slide, Pronunciation):
        lines = [("narrator", slide.targetDe)]
    else:
        return []
    offset = sha256(f"{lesson_id}/{slide.id}".encode()).digest()[0] + answers
    voices = tuple(VOICES)
    assigned = {}
    clips = []
    for role, text in lines:
        voice = assigned.setdefault(role, voices[(offset + len(assigned)) % len(voices)])
        clips.append((text, voice))
    return clips
