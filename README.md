# Storybell

**[Try Storybell on Hugging Face Spaces](https://huggingface.co/spaces/huathedev/storybell)**

Turn an idea into an illustrated bedtime story, read aloud in a Santa-style voice. Storybell runs in Gradio on Hugging Face ZeroGPU.

**52-second demo** · Follow Finn through the snowy woods in *The Little Red Fox and the Snowy Lullaby*. Storybell generated the four illustrated pages and narration locally. The video speeds up generation and plays the full reading at its original pace.

https://github.com/user-attachments/assets/471abd4b-c95b-4024-8182-e9f4cc1aedb2

Try *“Two penguins start a library inside an iceberg.”* Choose **4, 6 or 8 pages**, an age range of **3–5, 6–8 or 9–12**, and a language. Storybell writes the story, paints a different scene for each page and records the narration.

[![Storybell showing the first page of The Little Fox and the Falling Star. Pip finds a glowing star in the snow.](docs/reader.jpg)](https://huggingface.co/spaces/huathedev/storybell)

Choose **Read a sample story** to hear Pip’s adventure in English, Danish, German, Spanish, French, Italian or Portuguese. All seven sample editions are ready to play without a GPU request. The interface and **Hear Santa** preview are in English.

**Read aloud** turns the pages automatically. **Save book** keeps a copy in this browser. **Download** gives you a single HTML file with the pictures and audio embedded. Open it offline to listen again, or print it to PDF for a paper copy.

## How it works

```mermaid
flowchart TD
    UI["Gradio · HF Spaces<br/>Idea and options"]
    UI --> P["Validate input<br/>Translate Danish<br/>if needed"]
    P --> Q["Qwen3 4B · ZeroGPU<br/>Story and scenes"]
    Q --> V["Validate pages,<br/>language and scenes"]
    V -->|Art directions| F["FLUX.2 · ZeroGPU<br/>First illustration"]
    F -->|Visual reference| R["FLUX.2 · ZeroGPU<br/>Later illustrations"]
    V -->|Other languages| T["OPUS-MT · CPU<br/>Translate pages"]
    V -->|English| W["Title and page text"]
    T --> W
    W --> N["OmniVoice<br/>Narration · ZeroGPU"]
    S["Santa voice sample"] --> N
    R -->|WebP images| B["Gradio reader<br/>Page assembly"]
    W --> B
    N -->|MP3 clips| B
    B --> L["Browser library<br/>IndexedDB"]
    B --> D["Offline download<br/>HTML with audio"]
    classDef model fill:#faedd8,stroke:#ac7041,color:#172f40
    classDef reader fill:#172f40,stroke:#ac7041,color:#fffaf0
    classDef process fill:#f9f8f6,stroke:#7d8b92,color:#172f40
    class Q,F,R,N model
    class UI,B reader
    class P,T,S,V,W,D,L process
```

[The pipeline](pipeline.py) runs writing, illustration and narration in sequence. Each stage requests GPU time separately. The diagram shows which outputs feed each stage.

- **Writing.** [Qwen3](writer.py) drafts the English story, then describes the main character and one scene per page. [Validation](book.py) catches missing or repeated pages and checks the language. Each pass gets one retry if its output fails validation.
- **Translation.** [OPUS-MT](translation.py) translates detected Danish prompts before writing. For non-English books it translates the title and story while preserving the page boundaries. The English art directions stay attached to their original pages. Translation runs in a separate CPU process on the Space so it cannot interfere with GPU startup.
- **Illustration.** [FLUX.2 klein 4B](illustrator.py) paints the first scene from the character description and opening action. Later pages use that image as a visual reference, with a new scene prompt and seed each time.
- **Narration.** [OmniVoice](narrator.py) uses the same synthetic voice sample for each page. The [reader](assets/reader.js) advances when the current recording ends, so timing follows the speech in the selected language. If narration fails, the illustrated text remains available.

## Run locally

Use Python 3.12 or 3.13. The hosted app uses Python 3.12.12. From the repository root, run the following commands on macOS or Linux.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Open [localhost on port 7877](http://127.0.0.1:7877). On a Mac, you can also double-click `Storybell.command` in Finder after installing the dependencies.

The sample story works without downloading model weights. Generating a new book downloads the required models on first use. Allow roughly 25–30 GB for the full cache, depending on the device and languages. Once all required weights are cached, `HF_HUB_OFFLINE=1` skips Hub lookups.

Apple silicon uses the [4-bit MLX writer](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit) and loads the image text encoder separately to reduce peak memory. NVIDIA GPUs use PyTorch with CUDA. CPU-only generation can be very slow.

## Deploy to Hugging Face

Create a **Gradio Space** with [ZeroGPU hardware](https://huggingface.co/docs/hub/spaces-zerogpu). Hugging Face reads the app settings from the top of its README. To prepare a copy with the [Space metadata](docs/space-header.md) and [app.py](app.py) entry point, run these commands from the repository root.

```sh
mkdir -p .cache/space
git archive HEAD -- '*.py' assets docs packages.txt requirements.txt | tar -x -C .cache/space
cat docs/space-header.md README.md > .cache/space/README.md
```

Upload the contents of `.cache/space/` to the Space. Keep local model caches and personal books outside the upload.

The Space loads the GPU models at startup. Visitors may encounter queues and daily usage limits. The sample book and saved books work without a GPU allocation once the app is running.

## Tests

Run the offline checks for input validation, story structure, generation stages, failure handling and the seven sample editions.

```sh
.venv/bin/python -m unittest discover -s tests
```

With the local app running and Chrome installed, run the browser test in a second terminal.

```sh
.venv/bin/python -m pip install playwright
.venv/bin/python tests/browser_smoke.py --chrome
```

The test opens each sample edition and checks page turning, browser storage and offline playback. To verify the hosted models, generate a new story and check that every page has a picture and playable narration.

## Scope and limits

- Review each story before sharing it with a child. Translations, pronunciation, character details and reading level can vary.
- Leave out identifying details. The hosted app sends your idea to the Space for processing. Storybell has no server-side bookshelf.
- Anyone using the same browser profile can see saved books. Browser storage can be cleared or unavailable in private sessions. Download books you want to keep.

## Credits

Storybell uses [Qwen3 4B Instruct](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), [Helsinki-NLP OPUS-MT](https://huggingface.co/Helsinki-NLP), [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) and [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice). The Santa-style voice was generated with OmniVoice. The bundled sample is an edited story with seven recorded editions.

[Figtree](assets/FONT-LICENSE.txt) and [Fraunces](assets/Fraunces-OFL.txt) are bundled with their SIL Open Font Licenses.
