"""Translate a finished story on CPU without changing which scene goes on each page."""

import json
import os
import re
import subprocess
import sys

from lingua import Language

from book import checked_story, clean, detector

MODELS = {
    "da": ("opus-mt-tc-big-en-gmq", "2f5da939880f7b69e9b5142074474b74889b8685"),
    "de": ("opus-mt-en-de", "6183067f769a302e3861815543b9f312c71b0ca4"),
    "es": ("opus-mt-tc-big-en-es", "8f4d4924189681076e9c642b2fd85278d793fd4d"),
    "fr": ("opus-mt-tc-big-en-fr", "6e062862ced6f5622a589ab2aadc2a1d4978db78"),
    "it": ("opus-mt-tc-big-en-it", "592d2cfb0797867f1dd223e49141de051faa65c7"),
    "pt": ("opus-mt-tc-big-en-pt", "9f2863d807ecf91a374bdbecb8d01e402e90622e"),
}

TO_ENGLISH = ("opus-mt-tc-big-gmq-en", "b243b46fc9e1eaf068ae0d8ae896ac1acd7d2380")


def translate_lines(spec, texts):
    if not os.environ.get("SPACE_ID"):
        return _translate_cpu(spec, texts)

    # Even CPU model loading can probe CUDA. Keep that state out of the parent
    # process that ZeroGPU forks to run the next writing, art or speech job.
    result = subprocess.run(
        [sys.executable, __file__],
        input=json.dumps([spec, texts]), text=True, stdout=subprocess.PIPE,
        env={**os.environ, "CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": "2"},
        timeout=180, check=True,
    )
    return json.loads(result.stdout)


def _translate_cpu(spec, texts):
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    name, revision = spec
    repo = "Helsinki-NLP/" + name
    tokenizer = MarianTokenizer.from_pretrained(repo, revision=revision)
    model = MarianMTModel.from_pretrained(repo, revision=revision).eval()
    chunks = []
    with torch.inference_mode():
        for i in range(0, len(texts), 12):
            inputs = tokenizer(texts[i:i + 12], return_tensors="pt", padding=True)
            out = model.generate(**inputs, max_length=160, num_beams=4, no_repeat_ngram_size=4)
            chunks.extend(tokenizer.batch_decode(out, skip_special_tokens=True))

    return [clean(chunk, 480) for chunk in chunks]


def english_idea(idea):
    # The small writer sometimes copies Danish words into English scene directions.
    if detector().detect_language_of(idea) == Language.DANISH:
        return translate_lines(TO_ENGLISH, [idea])[0]
    return idea


def translate(story, language):
    prefix = ">>dan<< " if language == "da" else ""

    # Marian translates one sentence at a time more reliably than whole paragraphs.
    groups = [[story["title"]]]
    for page in story["pages"]:
        groups.append(re.split(r'(?<=[.!?])\s+(?=[A-Z“"])', page["text"]))
    texts = [prefix + line for group in groups for line in group]
    translated = iter(translate_lines(MODELS[language], texts))
    title = next(translated)
    pages = [" ".join(next(translated) for _ in group) for group in groups[1:]]
    localized = checked_story(title, pages, language)
    localized["hero"] = story["hero"]
    for target, original in zip(localized["pages"], story["pages"], strict=True):
        target["scene"] = original["scene"]
    return localized


if __name__ == "__main__":
    model_spec, lines = json.load(sys.stdin)
    if model_spec not in [list(spec) for spec in (TO_ENGLISH, *MODELS.values())]:
        raise ValueError("Unknown translation model")
    json.dump(_translate_cpu(model_spec, lines), sys.stdout)
