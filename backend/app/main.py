"""API routes. Also serves the built React page when it exists."""

import json
import logging
import os
import time
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import sarvam, standin
from .game import Round

MARKET = json.loads((Path(__file__).parent / "markets" / "tamil.json").read_text("utf-8"))
ITEMS = {item["id"]: item for item in MARKET["items"]}
MAX_ROUNDS = 1000
MAX_AUDIO_BYTES = 2_000_000  # far more than 30 seconds from a browser mic

VOICE = bool(os.environ.get("SARVAM_API_KEY"))
shopkeeper = sarvam if VOICE else standin
log = logging.getLogger("uvicorn.error")

app = FastAPI(title="Haggle")
rounds: dict[str, Round] = {}  # in memory, so a restart ends every round


class NewRound(BaseModel):
    item_id: str


class Line(BaseModel):
    text: str = Field(min_length=1, max_length=300)


def find(round_id):
    if round_id not in rounds:
        raise HTTPException(404, "That round has ended. Please start a new one.")
    return rounds[round_id]


def public_item(item):
    return {k: v for k, v in item.items() if k != "floor"}  # the floor stays secret


def view(round_id, reply=None, heard=None):
    game = rounds[round_id]
    result = None
    if game.over:
        used = {line.casefold() for line in game.lines}
        unused = [h for h in MARKET["hints"] if h["say"].casefold() not in used and h["tamil"] not in used]
        result = {"won": game.won, "saved": game.saved, "phrases": (unused + MARKET["hints"])[:3]}
    return {
        "id": round_id,
        "item": public_item(game.item),
        "price": game.price,
        "status": game.status,
        "turns_left": game.turns_left,
        "heard": heard,
        "reply": reply,
        "result": result,
    }


greetings = {}  # a greeting never changes, so voice it once per price


def greet(price):
    if price in greetings:
        return greetings[price]
    greeting = shopkeeper.finish(standin.fill(standin.OPENING, price), MARKET)
    if greeting["audio"]:
        greetings[price] = greeting
    return greeting


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/market")
def market():
    return {**MARKET, "voice": VOICE, "items": [public_item(i) for i in MARKET["items"]]}


@app.post("/api/rounds")
def start(body: NewRound):
    if body.item_id not in ITEMS:
        raise HTTPException(404, "We don't sell that.")
    if len(rounds) >= MAX_ROUNDS:
        rounds.pop(next(iter(rounds)))
    round_id = uuid4().hex
    rounds[round_id] = Round(ITEMS[body.item_id])
    return view(round_id, greet(rounds[round_id].price))


@app.post("/api/rounds/{round_id}/turns")
def type_line(round_id: str, body: Line):
    return take_turn(round_id, lambda: (body.text, body.text))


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
    marks = [("start", time.perf_counter())]
    try:
        line, heard = get_line()
        marks.append(("listen", time.perf_counter()))
        if not line:
            raise HTTPException(422, "I could not hear you. Please try again.")
        rating = shopkeeper.rate(line, game)
        marks.append(("rate", time.perf_counter()))
    except HTTPException:
        raise
    except Exception as error:
        log.warning("Turn failed: %s", error)
        raise HTTPException(502, f"{MARKET['shopkeeper']} is not listening right now. Please try again.")
    try:
        outcome = game.play(line, rating)
    except ValueError as error:
        raise HTTPException(409, str(error))
    reply = shopkeeper.reply(outcome, game, MARKET)
    game.replies.append(reply)
    marks.append(("reply", time.perf_counter()))
    reply = shopkeeper.finish(reply, MARKET)
    marks.append(("speak", time.perf_counter()))

    steps = {name: round(end - begin, 2) for (_, begin), (name, end) in zip(marks, marks[1:])}
    log.info("%s %s total=%.2fs %s", outcome, steps, marks[-1][1] - marks[0][1], rating)
    return view(round_id, reply, heard)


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
