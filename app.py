"""Storybell Gradio entry point. Keep inference out of the web UI."""

import json
import os
from html import escape
from pathlib import Path

# Let the ZeroGPU worker initialize CUDA only after it has a GPU assigned.
os.environ.setdefault("PYTORCH_NVML_BASED_CUDA_CHECK", "1")

from pipeline import HOSTED, generate, preload

import gradio as gr

from book import LANGUAGES

ASSETS = Path(__file__).resolve().parent / "assets"
PUBLIC = "/gradio_api/file=assets/"


def css():
    style = (ASSETS / "story.css").read_text()
    for key, file in [
        ("BODY", "Figtree.ttf"), ("DISPLAY", "fraunces-600.woff2"),
        ("ITALIC", "fraunces-500.woff2"), ("READING", "fraunces-400.woff2"),
        ("COVER", "cover.svg"),
    ]:
        style = style.replace(f"__{key}__", PUBLIC + file)
    return style


def language_option(code, name):
    # Send just the title to the cover. The browser only requests audio on open.
    sample = ASSETS / ("sample.json" if code == "en" else f"sample-{code}.json")
    title = json.loads(sample.read_text())["title"]
    return f'<option value="{code}" data-title="{escape(title)}">{name}</option>'


def template():
    html = (ASSETS / "story.html").read_text()
    options = "".join(language_option(code, name) for code, name in LANGUAGES.items())
    hosting = ("Books are made on Hugging Face ZeroGPU. Daily limits and queues apply."
               if HOSTED else "This copy makes books on your computer.")
    return (html.replace("__LANGUAGES__", options).replace("__HERO__", PUBLIC + "reader.webp")
            .replace("__HOST_INFO__", hosting))


def build_app(generate_fn=generate):
    gr.set_static_paths(paths=[ASSETS])
    with gr.Blocks(title="Storybell", analytics_enabled=False) as app:
        screen = gr.HTML(
            html_template=template(), elem_id="story-shell", apply_default_css=False,
            js_on_load=(ASSETS / "reader.js").read_text(),
        )
        payload = gr.Textbox(visible=False)
        response = gr.HTML(
            html_template="<span></span>", elem_id="response",
            js_on_load="""watch('value', () => {
                if (props.value) window.storybellResult(JSON.parse(props.value));
            });""",
        )
        job = screen.submit(
            fn=None, outputs=payload, js="() => window.storybellInput", queue=False,
        ).then(
            generate_fn, inputs=payload, outputs=response, api_name="story",
            show_progress="hidden", concurrency_limit=1,
        )
        job.failure(
            fn=None, queue=False,
            js="""() => window.storybellResult({error:
              "The connection was interrupted or the queue is full. Please try again."
            })""",
        )
    return app


def launch(generate_fn=generate):
    if HOSTED:
        preload()
    else:
        import torch

        torch.set_num_threads(min(4, torch.get_num_threads()))
    build_app(generate_fn).queue(max_size=8).launch(
        server_name="0.0.0.0" if HOSTED else "127.0.0.1",
        server_port=int(os.environ.get("PORT", "7860" if HOSTED else "7877")),
        css=css(), footer_links=[], show_error=False,
        allowed_paths=[str(ASSETS)], theme=gr.themes.Base(font=["Arial", "sans-serif"]),
    )


if __name__ == "__main__":
    launch()
