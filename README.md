---
title: Storybell
emoji: 📖
colorFrom: red
colorTo: yellow
sdk: gradio
sdk_version: 6.31.0
python_version: "3.12.12"
app_file: app.py
pinned: false
short_description: Illustrated bedtime stories read by a Santa-style voice
models:
  - Qwen/Qwen3-4B-Instruct-2507
  - black-forest-labs/FLUX.2-klein-4B
  - k2-fsa/OmniVoice
  - Helsinki-NLP/opus-mt-tc-big-gmq-en
  - Helsinki-NLP/opus-mt-tc-big-en-gmq
  - Helsinki-NLP/opus-mt-en-de
  - Helsinki-NLP/opus-mt-tc-big-en-fr
  - Helsinki-NLP/opus-mt-tc-big-en-es
  - Helsinki-NLP/opus-mt-tc-big-en-it
  - Helsinki-NLP/opus-mt-tc-big-en-pt
---

# Storybell

Turn a short idea into a picture book for a grown-up and child to enjoy together. Each page has an illustration and its own Santa-style reading. Choose **Read a sample story** to hear the little fox's adventure in the selected language without running any models.

- Choose **English, Danish, German, Spanish, French, Italian or Portuguese** for the words and narration. The interface and the short voice preview are in English.
- Pick 4, 6 or 8 pages for ages 3–5, 6–8 or 9–12. Start with a simple idea, such as “Two penguins start a library inside an iceberg.”
- Use the arrows to turn pages, or choose **Read aloud** for automatic page turns. **Save book** stores a copy in this browser. **Download** saves an HTML book with images and audio that opens offline and can be printed to PDF.

## How a book is made

```mermaid
flowchart TD
    A["Idea, age and page count"] --> B["Qwen3 4B Instruct<br/>English story and scene descriptions"]
    B --> C["Check structure, length and language"]
    C --> D["FLUX.2 klein 4B<br/>Opening illustration"]
    D -->|Visual reference| E["FLUX.2 klein 4B<br/>Remaining scenes"]
    C -->|English| H["Final text"]
    C -->|Other language| F["OPUS-MT on CPU<br/>Translate title and sentences"]
    F --> G["Language check"] --> H
    H --> I["OmniVoice<br/>Narration per page"]
    J["Synthetic Santa voice sample"] --> I
    E --> K["Gradio reader"]
    H --> K
    I --> K
    K --> L["Browser library or offline HTML"]
```

Storybell translates detected Danish prompts to English first to help keep the writing and images consistent. Qwen writes the text and then prepares separate art directions. The first picture anchors character design. Each later scene gets a different prompt and seed. The speaker reference is an original synthetic voice created with OmniVoice. Visitors do not upload recordings. The opening artwork, edited sample story and seven sample readings are bundled assets. New books are generated on demand.

## Run locally

Use a virtual environment on Apple silicon or a machine with a suitable NVIDIA GPU. Plan for roughly 25 GB of model downloads with all languages cached. A CPU-only machine can be very slow.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

On a Mac with the dependencies installed, double-click `Storybell.command` in Finder to start the app and open your browser. Alternatively, open [Storybell on localhost](http://127.0.0.1:7877). The first request downloads pinned weights. On Apple silicon the writer uses the [4-bit MLX version](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit) and the image pipeline loads its text encoder separately to reduce peak memory. Once the weights are cached, set `HF_HUB_OFFLINE=1` to skip model hub lookups. Run the tests with `.venv/bin/python -m unittest discover -s tests`.

To test the reader against a running local app, install Playwright with `.venv/bin/python -m pip install playwright` and run `.venv/bin/python tests/browser_smoke.py --chrome` with Chrome installed. The test uses an isolated browser profile, opens all seven sample editions and checks offline playback.

## Host on Hugging Face

Choose a **Gradio Space** with [ZeroGPU hardware](https://huggingface.co/docs/hub/spaces-zerogpu). Upload the root Python modules, `assets/`, `requirements.txt` and this README. Do not upload local caches or generated books. The Space loads the CUDA weights at startup. Writing, painting and narration request GPU time separately. Time limits, queues and quota apply. The included sample and saved books work without a GPU allocation once the app is running.

## Privacy and limitations

Leave out personal details. Hosted requests send the story idea to the Space for processing. The app does not intentionally log prompts or maintain a server-side library. Other people using the same browser profile can see saved books. Browser storage may be cleared or unavailable in private or embedded sessions. Download important books.

Review every book before sharing it with a child. Model instructions and format checks cannot guarantee suitable content. Translations, character details, pronunciation and reading level can vary. The reader keeps the illustrated text available if narration fails.
