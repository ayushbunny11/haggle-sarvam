# Haggle

A voice game where you bargain in Tamil with a stubborn AI shopkeeper. Built for the Sarvam Year-End Hackathon by Ayush Padhy, with Claude.

**Play it: https://haggle-x3np.onrender.com** (allow the mic; the first load can take a minute if the site is asleep)

Pick an item, then just talk: the mic stays open and Murugan answers when you pause. You have six turns to get the price down. Polite Tamil and good reasons lower it. Rudeness raises it, and a silly offer gets you nothing. No Tamil yet? Murugan understands English, and shows you a Tamil line to try next. Reach the target price to win, then see what each of your phrases saved.

## How it works

| Step | Sarvam model | Job |
|---|---|---|
| Listen | Saaras v4 | Turns mixed Tamil and English speech into text |
| Rate | Sarvam Prism | Scores each line for politeness, tactic and Tamil |
| Understand | Sarvam 105B Conversations | Finds any price you offered, and what your line means |
| Reply | Sarvam 105B Conversations | Writes the shopkeeper's line in Tamil, English letters and English |
| Speak | Bulbul V4 Flash | Voices the shopkeeper |

The models never set the price. `backend/app/game.py` does, from the scores and any offer you make. A reply that quotes the wrong price is thrown away.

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

## Put it online

The `Dockerfile` builds the page and the server into one container. `render.yaml` sets it up on [Render](https://render.com):

1. In Render, choose **New > Blueprint** and pick this repository.
2. Paste your Sarvam API key when it asks for `SARVAM_API_KEY`.

It must run as one instance, because rounds and limits are kept in memory. Browsers only allow the mic over HTTPS, which Render provides.

| Setting | Default | Meaning |
|---|---|---|
| `ROUNDS_PER_VISITOR` | 8 | Rounds one visitor (IP address) can start each day |
| `ROUNDS_PER_DAY` | 60 | Rounds everyone together can start each day |

Days start at midnight in India. A restart resets the counts.

## Tests

```sh
cd backend
pytest
```
