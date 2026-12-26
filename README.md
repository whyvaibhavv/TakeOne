# Take One

A voice coach for people who record reels after work. Hear your hook performed well, record your own take, and get one thing to fix before you retake.

Built with Sarvam's speech and language models. Work in progress.

## Setup

Copy `.env.example` to `.env` and fill in the values. `.env` is never committed.

You need [uv](https://docs.astral.sh/uv/) and Node. Run each of these in its own terminal, from this folder:

```bash
uv run --directory backend uvicorn app.api:app --reload --port 8000 --env-file ../.env
```

```bash
npm --prefix frontend install && npm --prefix frontend run dev
```

Then open http://localhost:5173.

The app starts in sample mode, which uses saved clips and never calls Sarvam. To make real calls, set `SPEECH_MODE=sarvam` in `.env` and restart the backend.

Real mode stops at `DAILY_CALL_LIMIT` calls a day, and new visitors get sample mode after that. If the latest voice isn't available, a public Sarvam voice takes over.

## Run it as one server

This is how it's hosted. FastAPI serves the built page too, on http://localhost:8000.

```bash
npm --prefix frontend run build && uv run --directory backend uvicorn app.api:app --port 8000 --env-file ../.env
```

The `Dockerfile` does the same. Give the host the values from `.env` as environment variables. Run a single instance, because takes are kept in memory. The mic needs `https`, except on localhost.

## Tests

They run offline and need no key.

```bash
uv run --directory backend pytest
```

## Layout

```text
backend/            Python and FastAPI. Holds the API key and makes every Sarvam call.
  app/
    api.py          The routes
    services.py     Picks sample mode or real Sarvam
    store.py        Takes and audio, kept in memory while the app runs
    core/           Our own logic: measuring a take, picking the fix, the daily limit
    providers/      Speech and language services: Sarvam, and the saved samples
  scripts/          Manual checks that make paid Sarvam calls
  tests/            Offline tests
frontend/           React, TypeScript and Vite. Only talks to the backend.
  src/
    screens/        One file per step
    components/     Pieces shared by screens
    hooks/          React hooks: the recorder and button actions
    lib/            API client, flow state, metric rules, WAV encoding
```
