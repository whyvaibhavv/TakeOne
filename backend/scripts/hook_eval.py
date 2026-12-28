"""Compare models at writing hooks. Only `run --yes` spends credits.

From backend/:
  uv run python -m scripts.hook_eval run MODEL ...        shows how many calls it would make
  uv run python -m scripts.hook_eval run MODEL ... --yes  makes them, one per note
  uv run python -m scripts.hook_eval score                code checks for every saved run
  uv run python -m scripts.hook_eval blind MODEL MODEL    a page to pick favourites on

Each note gets one try, without the app's retry, so we see what a model does unaided.
Replies are saved as they arrive, and a note that already has one is never paid for again.
"""

import argparse
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from app.core.budget import Budget
from app.core.hooks import HOOKS_PROMPT, HOOKS_SCHEMA, read_hooks
from app.core.speech import ServiceError
from app.providers.sarvam import LLM_MODEL, Sarvam
from evals.blind import blind_page
from evals.score import CHECKS, check

BACKEND = Path(__file__).resolve().parents[1]
NOTES = json.loads((BACKEND / "evals" / "notes.json").read_text())
OUT = BACKEND / "out" / "evals"

# Thinking is billed as output, so there has to be room for it and the answer.
ROOM = {"max_tokens": 4000}
MODELS = {
    "sarvam": {"model": LLM_MODEL},  # what the app uses today
    "sarvam-thinking": {"model": LLM_MODEL, "reasoning_effort": "low"} | ROOM,
    "gemma": {"model": "gemma4"},
    "deepseek": {"model": "deepseekv4.1-flash-1214"},
    "glm": {"model": "glm5.3", "reasoning_effort": "low"} | ROOM,  # can't stop thinking
}


def load(name: str) -> dict[str, dict]:
    path = OUT / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else {}


def missing(name: str) -> list[dict]:
    """Errors are tried again. Bad hooks are not: they're the result."""
    saved = load(name)
    return [note for note in NOTES if "reply" not in saved.get(note["id"], {})]


def run(names: list[str], spend: bool) -> None:
    calls = {name: len(missing(name)) for name in names}
    print(", ".join(f"{name}: {count}" for name, count in calls.items()), f"= {sum(calls.values())} calls")
    if not spend:
        return print("Nothing was sent. Add --yes to run it.")
    load_dotenv(BACKEND.parent / ".env")
    sarvam = Sarvam(os.environ["SARVAM_API_KEY"], None, Budget(sum(calls.values())))
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        saved = load(name)
        for note in missing(name):
            start = time.monotonic()
            try:
                result = {"reply": sarvam.ask_json(HOOKS_PROMPT, note["note"], HOOKS_SCHEMA, **MODELS[name])}
            except ServiceError as error:
                result = {"error": str(error)}
            saved[note["id"]] = result | {"seconds": round(time.monotonic() - start, 1)}
            (OUT / f"{name}.json").write_text(json.dumps(saved, ensure_ascii=False, indent=2))
        print(f"{name}: {len(saved) - len(missing(name))} of {len(NOTES)} answered")


def score() -> None:
    names = [name for name in MODELS if load(name)]
    if not names:
        return print("No saved runs yet.")
    print(f"{'':16}" + "".join(f"{name:>17}" for name in names))
    rows = {name: [check(note, load(name).get(note["id"], {}).get("reply", {})) for note in NOTES] for name in names}
    for label in CHECKS:
        print(f"{label:16}" + "".join(f"{sum(row[label] for row in rows[name]):>14}/{len(NOTES)}" for name in names))
    print(f"{'ALL PASS':16}" + "".join(f"{sum(all(row.values()) for row in rows[name]):>14}/{len(NOTES)}" for name in names))
    waits = {name: sorted(result["seconds"] for result in load(name).values()) for name in names}
    print(f"{'typical wait':16}" + "".join(f"{waits[name][len(waits[name]) // 2]:>16}s" for name in names))


def blind(names: list[str]) -> None:
    hooks = {
        name: {id: [hook.text for hook in read_hooks(r["reply"])] for id, r in load(name).items() if read_hooks(r.get("reply", {}))}
        for name in names
    }
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"blind_{'_vs_'.join(names)}.html"
    path.write_text(blind_page(NOTES, hooks))
    print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["run", "score", "blind"])
    parser.add_argument("models", nargs="*", metavar="MODEL", help=", ".join(MODELS))
    parser.add_argument("--yes", action="store_true", help="spend the credits")
    args = parser.parse_args()
    if not set(args.models) <= set(MODELS):
        parser.error(f"Models are: {', '.join(MODELS)}")
    if args.action == "blind" and len(args.models) != 2:
        parser.error("blind needs exactly two models")
    {"run": lambda: run(args.models or list(MODELS), args.yes), "score": score, "blind": lambda: blind(args.models)}[args.action]()
