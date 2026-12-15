"""Generate one book in three steps, delivering completed pages to the requester."""

import base64
import gc
import json
import logging
import os
import secrets
from uuid import uuid4

import spaces

from book import validate
from translation import english_idea, translate

HOSTED = bool(os.environ.get("SPACE_ID"))
log = logging.getLogger("storybell")
_models = {}


def device():
    import torch

    if HOSTED or torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def preload():
    """ZeroGPU needs all CUDA weights initialized before the first request."""
    from illustrator import Illustrator
    from narrator import Narrator
    from writer import Writer

    for cls in (Writer, Illustrator, Narrator):
        _models[cls] = cls("cuda")


def run_model(cls, method, *args):
    if HOSTED:
        return getattr(_models[cls], method)(*args)

    import torch

    # Local machines only hold one model at a time.
    target = device()
    try:
        model = cls(target)
        return getattr(model, method)(*args)
    finally:
        model = None
        gc.collect()
        if target == "mps":
            torch.mps.empty_cache()
            if method == "write":
                import mlx.core as mx

                mx.clear_cache()
        elif target == "cuda":
            torch.cuda.empty_cache()


@spaces.GPU(duration=90)
def write(idea, age, length):
    from writer import Writer

    return run_model(Writer, "write", idea, age, length)


@spaces.GPU(duration=90)
def paint(story, seed):
    from illustrator import Illustrator

    return run_model(Illustrator, "paint", story, seed)


@spaces.GPU(duration=60)
def speak(texts, language):
    from narrator import Narrator

    return run_model(Narrator, "read", texts, language)


def data_url(mime, data):
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def package(story, language, images, audio):
    pages = []
    for page, image, sound in zip(story["pages"], images, audio, strict=True):
        pages.append({
            "text": page["text"], "alt": page["scene"],
            "image": data_url("image/webp", image),
            "audio": data_url("audio/mpeg", sound) if sound else None,
        })
    return {"id": uuid4().hex, "lang": language, "title": story["title"], "pages": pages}


def failure(exc, stage):
    # Avoid logging user input or returning exception data to the client.
    log.warning("Failed at %s (%s)", stage, type(exc).__name__)
    detail = str(exc).casefold()
    if ("quota" in detail or "zerogpu" in detail or "gpu duration" in detail
            or type(exc).__name__.startswith("ZeroGPU")):
        return "GPU time is unavailable. Try again later, or enjoy the sample book now."
    return f"Something went wrong while {stage}. Try again with a shorter story."


def generate(payload):
    try:
        if not isinstance(payload, str) or len(payload) > 4000:
            raise TypeError
        item = json.loads(payload)
        language, age, length = item["language"], item["age"], item["length"]
        idea = validate(item["idea"], language, age, length)
    except (TypeError, KeyError, json.JSONDecodeError):
        yield json.dumps({"error": "Check your story idea and selections."})
        return
    except ValueError as exc:
        yield json.dumps({"error": str(exc)})
        return

    stage = "writing"
    try:
        yield json.dumps({"stage": 0})
        story = write(english_idea(idea), age, length)
        if language != "en":
            stage = "translating"
            story = translate(story, language)
        stage = "illustrating"
        yield json.dumps({"stage": 1})
        pictures = paint(story, secrets.randbelow(2**31))
        stage = "narrating"
        yield json.dumps({"stage": 2})
        warning = None
        try:
            audio = speak([p["text"] for p in story["pages"]], language)
        except Exception as exc:
            audio = [None] * length
            warning = "This book is ready to read without sound. " + failure(exc, stage)
        result = package(story, language, pictures, audio)
        if warning:
            result["warning"] = warning
        yield json.dumps({"book": result}, ensure_ascii=False)
    except Exception as exc:
        error = failure(exc, stage)
        if stage == "writing" and isinstance(exc, ValueError):
            error = str(exc) if str(exc).startswith(("The writer could", "Let’s try")) else error
        yield json.dumps({"error": error})
