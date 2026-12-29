"""Every Sarvam call: listen, rate, understand, reply and speak."""

import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from functools import cache

from sarvamai import SarvamAI

from . import standin
from .game import Rating
from .prompts import ENGLISH, RATING_QUESTIONS, REACTIONS, SHOPKEEPER, TURN, UNDERSTAND

log = logging.getLogger("uvicorn.error")
TAMIL_WORD = re.compile(r"[\u0b80-\u0bff]+")
WORD = re.compile(r"[a-z]+|[\u0b80-\u0bff]+", re.IGNORECASE)
ONE_KILO = re.compile(r"\b1 ?(?:kg|kilo|கிலோ)", re.IGNORECASE)  # an amount, not a price
pool = ThreadPoolExecutor(max_workers=16)


@cache
def client():
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"], timeout=20)


def listen(audio, content_type, market):
    """Return what was said, in mixed script and in English letters."""

    def transcribe(mode):
        return client().speech_to_text.transcribe(
            file=("line", audio, content_type),
            model="saaras:v4",
            language_code=market["language_code"],
            mode=mode,
        ).transcript.strip()

    in_letters = pool.submit(transcribe, "translit")
    return transcribe("codemix"), in_letters.result()


def judge(line, game):
    """Rate the line and work out what it means."""
    if TAMIL_WORD.search(line):
        understood = pool.submit(understand, line, game)
        return rate(line, game), *understood.result()
    # Prism misreads Tamil typed in English letters, so tell it what the line means.
    offer, shown = understand(line, game)
    return rate(line, game, shown), offer, shown


def rate(line, game, shown=None):
    state = {"item": game.item["name"], "current_price": game.price, "customer_line": line}
    if shown and shown["tamil"]:
        state |= {"line_in_tamil_script": shown["tamil"], "line_in_english": shown["meaning"]}
    answers = client().decisions.create(
        model="sarvam-prism",
        state=state,
        questions=RATING_QUESTIONS,
    ).answers
    return Rating(
        politeness=answers["politeness"].score / 4,
        tactic=answers["tactic"].score / 4,
        tamil=tamil_share(line, answers["tamil"].score / 4),
        clear=answers["clear"].noul > 0.4,
        rude=answers["rude"].noul > 0.8,
        accepts=answers["accepts"].noul > 0.7,
        needs_help=answers["needs_help"].noul > 0.6,
    )


def tamil_share(line, estimate):
    """Count Tamil words when the script shows them, else trust the model."""
    tamil = len(TAMIL_WORD.findall(line))
    return tamil / len(WORD.findall(line)) if tamil else estimate


def understand(line, game):
    """Return the price offered, if any, and the line in all three forms."""
    try:
        answer = chat(
            [
                {"role": "system", "content": UNDERSTAND.format(item=game.item["name"], price=game.price)},
                {"role": "user", "content": json.dumps({"customer_line": line}, ensure_ascii=False)},
            ],
            temperature=0,
        )
        offer = answer.get("offer")
        if isinstance(offer, bool) or not isinstance(offer, (int, float)) or offer <= 0:
            offer = None
        shown = {key: str(answer.get(key) or "") for key in ("tamil", "say", "meaning")}
        better = answer.get("in_tamil")
        if isinstance(better, dict) and TAMIL_WORD.search(str(better.get("tamil"))) and better.get("say"):
            shown["in_tamil"] = {"say": str(better["say"]), "tamil": str(better["tamil"]), "meaning": shown["meaning"]}
        return offer and round(offer), shown
    except Exception as error:
        log.warning("Could not work out the meaning: %s", brief(error))
        return None, {"tamil": "", "say": "", "meaning": ""}


def reply(game, market):
    """The shopkeeper's answer to the last turn, or his greeting."""
    turn = game.turns[-1] if game.turns else None
    outcome = turn.outcome if turn else "greeting"
    offer = turn.offer if turn else None

    messages = [{"role": "system", "content": SHOPKEEPER.format(name=market["shopkeeper"], item=game.item["name"])}]
    past = [("A customer arrives.", game.greeting)] + [(t.line, t.reply) for t in game.turns]
    for said, answered in past:
        if answered:
            kept = {key: answered[key] for key in ("tamil", "say", "meaning")}
            messages += [{"role": "user", "content": said}, {"role": "assistant", "content": json.dumps(kept, ensure_ascii=False)}]
    said = f"The customer said: {turn.line}" if turn else ""
    reaction = REACTIONS[outcome].format(offer=offer)
    if turn and turn.english:
        reaction += " " + ENGLISH
    messages.append({"role": "user", "content": TURN.format(said=said, reaction=reaction, price=game.price).strip()})

    for _ in range(2):
        try:
            return checked(chat(messages, temperature=0.8), game.price, offer)
        except Exception as error:
            log.warning("Reply not usable: %s", brief(error))
    return standin.reply(game, market)


def chat(messages, temperature):
    content = client().chat.completions_v2(
        model="sarvam-105b-conversations", messages=messages, temperature=temperature, max_tokens=400,
        response_format={"type": "json_object"},
    ).choices[0].message.content
    return json.loads(content[content.index("{") : content.rindex("}") + 1])


def checked(answer, price, offer=None):
    """Accept a reply only if it quotes the real price and invents no other."""
    answer = {key: str(answer[key]).strip() for key in ("tamil", "say", "meaning")}
    for text in answer.values():
        numbers = {int(n) for n in re.findall(r"\d+", ONE_KILO.sub("", text.replace(",", "")))}
        if price not in numbers or numbers - {price, offer}:
            raise ValueError(f"wrong price in {text!r}")
    if not TAMIL_WORD.search(answer["tamil"]) or TAMIL_WORD.search(answer["say"]):
        raise ValueError(f"wrong script in {answer!r}")
    return answer


def brief(error):
    """Sarvam's errors print pages of headers, so keep only what matters."""
    return f"{error.status_code} {error.body}" if hasattr(error, "status_code") else repr(error)


def speak(text, market):
    """Yield MP3 audio as it is made, so the voice can start early."""
    yield from client().text_to_speech.convert_stream(
        text=spoken(text),
        language_code=market["language_code"],
        model="bulbul:v4-flash",
        speaker=market["voice"],
        output_audio_codec="mp3",
    )


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def spoken(text):
    """Swap digits for English words, or the voice reads them in formal Tamil."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    return re.sub(r"\d+", lambda match: number_words(int(match.group())), text)


def number_words(n):
    """Say a number the way shops do: 150 is "one fifty"."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (f" {ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        if rest < 10:
            return f"{ONES[hundreds]} hundred" + (f" {ONES[rest]}" if rest else "")
        return f"{ONES[hundreds]} {number_words(rest)}"
    if n < 100_000:
        thousands, rest = divmod(n, 1000)
        return f"{number_words(thousands)} thousand" + (f" {number_words(rest)}" if rest else "")
    return str(n)
