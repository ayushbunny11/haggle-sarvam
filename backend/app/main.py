"""API routes. Also serves the built React page when it exists."""

import json
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import standin as shopkeeper
from .game import Round

MARKET = json.loads((Path(__file__).parent / "markets" / "tamil.json").read_text("utf-8"))
ITEMS = {item["id"]: item for item in MARKET["items"]}
MAX_ROUNDS = 1000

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


def view(round_id, reply=None):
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
        "reply": reply,
        "result": result,
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/market")
def market():
    return {**MARKET, "items": [public_item(i) for i in MARKET["items"]]}


@app.post("/api/rounds")
def start(body: NewRound):
    if body.item_id not in ITEMS:
        raise HTTPException(404, "We don't sell that.")
    if len(rounds) >= MAX_ROUNDS:
        rounds.pop(next(iter(rounds)))
    round_id = uuid4().hex
    rounds[round_id] = Round(ITEMS[body.item_id])
    return view(round_id, f"Vaanga vaanga! {rounds[round_id].price} rupees. Best quality!")


@app.post("/api/rounds/{round_id}/turns")
def turn(round_id: str, body: Line):
    game = find(round_id)
    try:
        outcome = game.play(body.text, shopkeeper.rate(body.text))
    except ValueError as error:
        raise HTTPException(409, str(error))
    return view(round_id, shopkeeper.reply(outcome, game.price))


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
