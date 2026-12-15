"""Illustrate every spread, keeping the opening painting as a reference."""

import gc
from io import BytesIO

import torch
from diffusers import Flux2KleinPipeline
from huggingface_hub import snapshot_download
from transformers import AutoModelForCausalLM, AutoTokenizer

from book import art_prompt

MODEL = "black-forest-labs/FLUX.2-klein-4B"
REVISION = "e7b7dc27f91deacad38e78976d1f2b499d76a294"


def pack_image(image):
    if max(high - low for low, high in image.convert("RGB").getextrema()) < 15:
        raise ValueError("Blank illustration returned")
    data = BytesIO()
    image.save(data, format="WEBP", quality=89)
    return data.getvalue()


class Illustrator:
    def __init__(self, device):
        self.device = device
        self.dtype = torch.float32 if device == "cpu" else torch.bfloat16
        self.path = snapshot_download(
            MODEL, revision=REVISION,
            allow_patterns=["model_index.json", "transformer/*", "vae/*",
                            "tokenizer/*", "text_encoder/*", "scheduler/*"],
        )
        self.pipe = self.load() if device == "cuda" else None

    def load(self, **kw):
        pipe = Flux2KleinPipeline.from_pretrained(
            self.path, torch_dtype=self.dtype, **kw
        ).to(self.device)
        pipe.set_progress_bar_config(disable=True)
        return pipe

    def local_embeddings(self, prompts):
        # On a laptop the text encoder and diffusion transformer can take turns.
        tokenizer = AutoTokenizer.from_pretrained(self.path, subfolder="tokenizer")
        encoder = AutoModelForCausalLM.from_pretrained(
            self.path, subfolder="text_encoder", dtype=self.dtype
        ).to(self.device).eval()
        return [Flux2KleinPipeline._get_qwen3_prompt_embeds(
            encoder, tokenizer, prompt, max_sequence_length=256
        ) for prompt in prompts]

    @torch.inference_mode()
    def paint(self, story, seed):
        prompts = [art_prompt(story, i) for i in range(len(story["pages"]))]
        if self.pipe is None:
            embeddings = self.local_embeddings(prompts)
            gc.collect()
            if self.device == "mps":
                torch.mps.empty_cache()
            pipe = self.load(text_encoder=None, tokenizer=None)
        else:
            pipe = self.pipe
            embeddings = [None] * len(prompts)
        reference = None
        images = []
        for i, (prompt, embedding) in enumerate(zip(prompts, embeddings, strict=True)):
            image = pipe(
                prompt=prompt if embedding is None else None, prompt_embeds=embedding,
                image=reference, width=768, height=672, num_inference_steps=4,
                max_sequence_length=256, guidance_scale=1.0,
                generator=torch.Generator("cpu").manual_seed(seed + i),
            ).images[0]
            images.append(pack_image(image))
            if i == 0:
                reference = image.resize((512, 448))
        return images
