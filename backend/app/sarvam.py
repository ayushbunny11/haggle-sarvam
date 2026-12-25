"""Every Sarvam call: listen, rate, reply and speak."""

import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from functools import cache

from sarvamai import SarvamAI

from . import standin
from .game import Rating
from .prompts import RATING_QUESTIONS, REACTIONS, SHOPKEEPER, TURN

log = logging.getLogger("uvicorn.error")
TAMIL_WORD = re.compile(r"[\u0b80-\u0bff]+")
WORD = re.compile(r"[a-z]+|[\u0b80-\u0bff]+", re.IGNORECASE)
pool = ThreadPoolExecutor(max_workers=8)


@cache
def client():
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"], timeout=20)


def listen(audio, content_type, market):
    """Return what was said twice: as mixed script, and in English letters."""

    def transcribe(mode):
        return client().speech_to_text.transcribe(
            file=("line", audio, content_type),
            model="saaras:v4",
            language_code=market["language_code"],
            mode=mode,
        ).transcript.strip()

    in_letters = pool.submit(transcribe, "translit")
    return transcribe("codemix"), in_letters.result()


def rate(line, game):
    answers = client().decisions.create(
        model="sarvam-prism",
        state={"item": game.item["name"], "current_price": game.price, "customer_line": line},
        questions=RATING_QUESTIONS,
    ).answers
    return Rating(
        politeness=answers["politeness"].score / 4,
        tactic=answers["tactic"].score / 4,
        tamil=tamil_share(line, answers["tamil"].score / 4),
        clear=answers["clear"].noul > 0.4,
        rude=answers["rude"].noul > 0.6,
        accepts=answers["accepts"].noul > 0.7,
    )


def tamil_share(line, estimate):
    """Count Tamil words when the script shows them, else trust the model."""
    tamil = len(TAMIL_WORD.findall(line))
    return tamil / len(WORD.findall(line)) if tamil else estimate


def reply(outcome, game, market):
    line = game.lines[-1]
    messages = [{"role": "system", "content": SHOPKEEPER.format(name=market["shopkeeper"], item=game.item["name"])}]
    for said, answered in zip(game.lines, game.replies):
        messages += [{"role": "user", "content": said}, {"role": "assistant", "content": json.dumps({k: answered[k] for k in ("tamil", "say", "meaning")}, ensure_ascii=False)}]
    messages.append({"role": "user", "content": TURN.format(line=line, reaction=REACTIONS[outcome], price=game.price)})
    try:
        content = client().chat.completions_v2(
            model="sarvam-105b-conversations", messages=messages, temperature=0.6, max_tokens=300
        ).choices[0].message.content
        answer = checked(content, game.price)
    except Exception as error:
        log.warning("Using a stock reply: %s", error)
        return standin.reply(outcome, game, market)
    if TAMIL_WORD.search(answer["say"]):
        answer["say"] = None  # finish() fills this in
    return answer


def checked(content, price):
    """Accept the model's line only if it quotes the real price and no other."""
    answer = json.loads(content[content.index("{") : content.rindex("}") + 1])
    answer = {key: str(answer[key]).strip() for key in ("tamil", "say", "meaning")}
    for text in answer.values():
        if set(re.findall(r"\d+", text.replace(",", ""))) != {str(price)}:
            raise ValueError(f"wrong price in {text!r}")
    return answer


def in_english_letters(text, market):
    """Spell Tamil so a newcomer can read it, or None if that fails."""
    try:
        return client().text.transliterate(
            input=text,
            source_language_code=market["language_code"],
            target_language_code="en-IN",
            numerals_format="international",
        ).transliterated_text
    except Exception as error:
        log.warning("No English spelling for this reply: %s", error)
        return None


def finish(reply, market):
    """Add the voice, and the English spelling if it is missing, side by side."""
    spelling = None if reply["say"] else pool.submit(in_english_letters, reply["tamil"], market)
    audio = speak(reply["tamil"], market)
    return {**reply, "say": reply["say"] or spelling.result(), "audio": audio}


def speak(text, market):
    """Return MP3 audio as base64, or None if the voice is unavailable."""
    try:
        return client().text_to_speech.convert(
            text=text,
            language_code=market["language_code"],
            model="bulbul:v4-flash",
            speaker=market["voice"],
            output_audio_codec="mp3",
        ).audios[0]
    except Exception as error:
        log.warning("No voice for this reply: %s", error)
        return None
