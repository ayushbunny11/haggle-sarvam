# Haggle

A voice game where you bargain in Tamil with a stubborn AI shopkeeper. Built for the Sarvam Year-End Hackathon.

> Work in progress: the project skeleton runs, but the game is not playable yet.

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
