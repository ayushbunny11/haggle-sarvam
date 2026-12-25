# Haggle

A voice game where you bargain in Tamil with a stubborn AI shopkeeper. Built for the Sarvam Year-End Hackathon.

> Work in progress: you can play a full spoken round.

## How it works

| Step | Sarvam model | Job |
|---|---|---|
| Listen | Saaras v4 | Turns mixed Tamil and English speech into text |
| Rate | Sarvam Prism | Scores each line for politeness, tactic and Tamil |
| Reply | Sarvam 105B Conversations | Writes the shopkeeper's line |
| Speak | Bulbul V4 Flash | Voices the shopkeeper |

The models never set the price. `backend/app/game.py` does, from the scores.

## Setup

You need Python 3.11 or later and Node.js 22.12 or later.

**Backend**

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # then add your Sarvam API key
uvicorn app.main:app --reload --env-file .env
```

**Frontend**, in a second terminal

```sh
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

To serve everything from Python instead, run `npm run build` in `frontend`, restart the backend and open http://localhost:8000.

Without a Sarvam key you can still play by typing, against a simple keyword matcher.

## Tests

```sh
cd backend
pytest
```
