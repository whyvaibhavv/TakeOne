# Take One

**You act. He calls cut.**

A voice coach for people who record reels. Say your idea out loud, pick an opening line, and record it. A dry, unimpressed director stops you for one mistake, makes you go again, and checks whether you fixed it.

**[Try it: takeone.whyvaibhavv.com](https://takeone.whyvaibhavv.com)**. Use Chrome and allow the microphone. It runs on a free server that sleeps when nobody is around, so the first visit can take about a minute.

![The landing page: a film script where the director calls cut](docs/landing.jpg)

## How it works

1. **Say your idea**, up to 60 seconds, in Hindi, Hinglish or English.
2. **Hear three opening lines**, cut from your own words and performed three ways: tired, hype and skeptic.
3. **Record your take.**
4. **He calls cut.** One problem, one order. You can hear the line done right, by an AI voice or in a copy of your own.
5. **Go again.** You see the one number he asked about, before and after.

![The director calling cut on a long pause](docs/cut.jpg)

If nothing is wrong, he says so. He never invents a fault.

## What he listens for

Long pauses, filler words, a voice that fades, a point that comes too late, and speaking too fast or too slow. He picks the worst one.

These are measured by code, not judged by a model, so the same take always gets the same result. Pauses and loudness come straight from the sound. Pace, fillers and the main point also need the transcript.

## What it uses from Sarvam

| For | Model |
|---|---|
| Turning speech into text, with word times | Saaras v4 |
| Finding the opening lines | Sarvam 105B |
| Performing the lines, and the director's voice | Sarvam's latest TTS model |
| Backup voice | Bulbul v3 |
| Your line in your own voice, only if you ask | Voice cloning |

The app also has a [voice report](backend/app/core/report.py), linked at the bottom of the page: we asked the TTS model for one line in three styles and three languages, then measured the clips the way we measure you. It passed 5 of 6 checks.

## Your recordings

Takes stay in memory and a temporary folder, and are gone when the server restarts. In real mode your audio is sent to Sarvam to be transcribed, and to copy your voice if you ask for that. We don't save a voice profile.

## What isn't proven yet

- The full loop has mostly been tested with saved clips and one person's voice.
- Filler words depend on the transcript keeping them, which we haven't confirmed on real speech.
- Safari and real phones are untested.
- The limits, such as one second for a long pause, are starting guesses.

## Setup

Copy `.env.example` to `.env` and fill in the values. `.env` is never committed.

You need [uv](https://docs.astral.sh/uv/) and Node 24. Run each of these in its own terminal, from this folder:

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

## Put it online

[`render.yaml`](render.yaml) sets the app up on [Render](https://render.com) from the `Dockerfile`. The key and voice names are typed into Render's dashboard. Run only one copy: takes and the daily limit live in memory.

## Tests

They run offline and need no key.

```bash
uv run --directory backend pytest
```

```bash
npm --prefix frontend test
```

`backend/evals` has 20 rambling voice notes for comparing models at writing opening lines. This shows how many calls a run would make, without making them:

```bash
uv run --directory backend python -m scripts.hook_eval run
```

## Layout

```text
backend/            Python and FastAPI. Holds the API key and makes every Sarvam call.
  app/
    api.py          The routes
    services.py     Picks sample mode or real Sarvam
    store.py        Takes and audio, kept in memory while the app runs
    core/           Our own logic: measuring a take, picking the fix, the director's lines
    providers/      Speech and language services: Sarvam, and the saved samples
  evals/            Test notes and checks for the opening lines
  scripts/          Manual tools. Most of them make paid Sarvam calls
  tests/            Offline tests
frontend/           React, TypeScript and Vite. Only talks to the backend.
  src/
    screens/        One file per step
    components/     Pieces shared by screens
    hooks/          React hooks: the recorder and button actions
    lib/            API client, flow state, metric rules, WAV encoding
  tests/            How a retake is judged
```
