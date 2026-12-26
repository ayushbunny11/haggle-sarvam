"""API routes. Also serves the built React page when it exists."""

import json
import logging
import os
import time
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import sarvam, standin
from .game import MAX_TURNS, Round
from .limits import REQUESTS_PER_ROUND, ROUNDS_PER_DAY, ROUNDS_PER_VISITOR, DailyLimit

MARKET = json.loads((Path(__file__).parent / "markets" / "tamil.json").read_text("utf-8"))
ITEMS = {item["id"]: item for item in MARKET["items"]}
MAX_ROUNDS = 1000
MAX_AUDIO_BYTES = 2_000_000  # far more than 30 seconds from a browser mic

VOICE = bool(os.environ.get("SARVAM_API_KEY"))
shopkeeper = sarvam if VOICE else standin
log = logging.getLogger("uvicorn.error")

app = FastAPI(title="Haggle", docs_url=None, redoc_url=None, openapi_url=None)
limit = DailyLimit(ROUNDS_PER_VISITOR, ROUNDS_PER_DAY)
rounds: dict[str, Round] = {}  # in memory, so a restart ends every round


class NewRound(BaseModel):
    item_id: str


class Line(BaseModel):
    text: str = Field(min_length=1, max_length=300)


def find(round_id):
    if round_id not in rounds:
        raise HTTPException(404, "That round has ended. Please start a new one.")
    return rounds[round_id]


def spend(game):
    """Count a request that costs credits, so one round can't be used forever."""
    game.requests += 1
    if game.requests > REQUESTS_PER_ROUND:
        raise HTTPException(429, "This round has gone on too long. Please take the price or walk away.")


def public_item(item):
    return {k: v for k, v in item.items() if k not in ("floor", "step")}  # the floor stays secret


def hints_for(item):
    return [*MARKET["hints"][:2], item["offer_hint"], *MARKET["hints"][2:]]


def unused_hints(game):
    used = {plain(text) for turn in game.turns for text in (turn.line, turn.shown.get("say", ""), turn.shown.get("tamil", ""))}
    unused = [hint for hint in hints_for(game.item) if not {plain(hint["say"]), plain(hint["tamil"])} & used]
    return unused or hints_for(game.item)


def lesson(turn, game):
    """Pick a Tamil line to try next, if the player needs one."""
    hints = unused_hints(game)
    next_hint = hints[sum(t.teach is not None for t in game.turns) % len(hints)]
    if turn.outcome in ("help", "unclear"):
        return next_hint
    if turn.english and turn.outcome in ("lower", "same", "repeated"):
        return turn.shown.get("in_tamil") or next_hint
    return None


def view(round_id):
    """What the page needs to draw the round."""
    game = rounds[round_id]
    return {
        "id": round_id,
        "item": public_item(game.item),
        "price": game.price,
        "status": game.status,
        "won": game.won,
        "saved": game.saved,
        "turn": game.turns_used,
        "max_turns": MAX_TURNS,
        "greeting": game.greeting,
        "turns": [
            {"shown": t.shown, "reply": t.reply, "change": t.change, "label": t.label, "outcome": t.outcome, "free": t.free, "teach": t.teach}
            for t in game.turns
        ],
        "hints": unused_hints(game),
    }


def plain(text):
    return text.casefold().strip(" .,!?")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/market")
def market():
    return {"language": MARKET["language"], "shopkeeper": MARKET["shopkeeper"], "voice": VOICE, "items": [public_item(i) for i in MARKET["items"]]}


@app.post("/api/rounds")
def start(body: NewRound, request: Request):
    if body.item_id not in ITEMS:
        raise HTTPException(404, "We don't sell that.")
    if VOICE and (reason := limit.use(request.client.host if request.client else "unknown")):
        raise HTTPException(429, reason)
    game = Round(ITEMS[body.item_id])
    game.greeting = shopkeeper.reply(game, MARKET)
    while len(rounds) >= MAX_ROUNDS:
        rounds.pop(next(iter(rounds)), None)
    round_id = uuid4().hex
    rounds[round_id] = game
    return view(round_id)


@app.post("/api/rounds/{round_id}/turns")
def type_line(round_id: str, body: Line):
    return take_turn(round_id, lambda: (body.text, None))


@app.post("/api/rounds/{round_id}/speech")
def say_line(round_id: str, audio: UploadFile):
    if not VOICE:
        raise HTTPException(503, "Voice is off because no Sarvam key is set.")
    sound = audio.file.read(MAX_AUDIO_BYTES + 1)
    if len(sound) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "That recording is too long. Please keep it short.")
    content_type = (audio.content_type or "").split(";")[0]  # Sarvam rejects "; codecs="
    return take_turn(round_id, lambda: sarvam.listen(sound, content_type, MARKET))


def take_turn(round_id, get_line):
    """Listen, rate, set the price, then reply. Failing early costs no turn."""
    game = find(round_id)
    if game.status != "open":
        raise HTTPException(409, "This round is not taking more lines.")
    spend(game)
    marks = [("start", time.perf_counter())]
    try:
        line, heard = get_line()
        marks.append(("listen", time.perf_counter()))
        if not line:
            raise HTTPException(422, "I could not hear you. Please try again.")
        rating, offer, shown = shopkeeper.judge(line, game)
        marks.append(("judge", time.perf_counter()))
    except HTTPException:
        raise
    except Exception as error:
        log.warning("Turn failed: %s", sarvam.brief(error))
        raise HTTPException(502, f"{MARKET['shopkeeper']} is not listening right now. Please try again.")
    try:
        turn = game.play(line, rating, offer)
    except ValueError as error:
        raise HTTPException(409, str(error))
    # Show the player's own words, and the model's version only for what is missing.
    turn.shown = {**shown, "say": heard or line}
    if heard:
        turn.shown["tamil"] = line
    turn.teach = lesson(turn, game)
    turn.reply = shopkeeper.reply(game, MARKET)
    marks.append(("reply", time.perf_counter()))

    steps = {name: round(end - begin, 2) for (_, begin), (name, end) in zip(marks, marks[1:])}
    log.info("%s offer=%s %s total=%.2fs %s", turn.outcome, offer, steps, marks[-1][1] - marks[0][1], rating)
    return view(round_id)


sounds: dict[str, bytes] = {}
MAX_SOUNDS = 300


@app.get("/api/rounds/{round_id}/voice")
def voice(round_id: str, text: str):
    """Say a hint or a line from this round. Nothing else, so it can't be misused."""
    game = find(round_id)
    known = [*hints_for(game.item), game.greeting]
    for turn in game.turns:
        known += [turn.shown, turn.reply, turn.teach or {}]
    if not text or text not in [line.get("tamil") for line in known]:
        raise HTTPException(404, "I don't know that line.")
    if not VOICE:
        raise HTTPException(503, "Voice is off because no Sarvam key is set.")
    if text in sounds:
        return Response(sounds[text], media_type="audio/mpeg")
    spend(game)
    chunks = sarvam.speak(text, MARKET)
    try:
        first = next(chunks)  # so a failure is still a proper error
    except Exception as error:
        log.warning("No voice for this line: %s", sarvam.brief(error))
        raise HTTPException(503, "The voice is not available right now.")
    return StreamingResponse(remember(text, first, chunks), media_type="audio/mpeg")


def remember(text, first, chunks):
    """Pass the audio on as it arrives, and keep it for Replay."""
    heard = [first]
    yield first
    for chunk in chunks:
        heard.append(chunk)
        yield chunk
    while len(sounds) >= MAX_SOUNDS:
        sounds.pop(next(iter(sounds)), None)
    sounds[text] = b"".join(heard)


@app.post("/api/rounds/{round_id}/accept")
def accept(round_id: str):
    return finish(round_id, Round.accept)


@app.post("/api/rounds/{round_id}/walk-away")
def walk_away(round_id: str):
    return finish(round_id, Round.walk_away)


def finish(round_id, action):
    try:
        action(find(round_id))
    except ValueError as error:
        raise HTTPException(409, str(error))
    return view(round_id)


# Keep this last: it catches every path the API does not.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
