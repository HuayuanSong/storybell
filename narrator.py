"""An original, synthetic storyteller. No voice samples come from visitors."""

from io import BytesIO
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from omnivoice import OmniVoice

MODEL = "k2-fsa/OmniVoice"
REVISION = "3fc979d1cd72492cd679c5ac2611e0d7ac047ba1"
ASSETS = Path(__file__).parent / "assets"
GREETING = "Ho, ho, ho! Come a little closer, my dear. The snow is falling, the stars are out, and I have a wonderful story for you."


def pack_audio(samples, rate):
    if len(samples) < rate * 0.6 or not np.isfinite(samples).all() or np.max(np.abs(samples)) < .001:
        raise ValueError("No clear speech returned")
    data = BytesIO()
    sf.write(data, samples, rate, format="MP3", subtype="MPEG_LAYER_III")
    return data.getvalue()


class Narrator:
    def __init__(self, device):
        path = snapshot_download(MODEL, revision=REVISION)
        self.model = OmniVoice.from_pretrained(
            path, device_map="cpu" if device == "mps" else device,
            dtype=torch.float32 if device == "cpu" else torch.bfloat16,
        ).eval()
        if device == "mps":
            self.model.to(device)
            self.model.audio_tokenizer.to("cpu")

    @torch.inference_mode()
    def read(self, texts, language):
        voice, rate = sf.read(ASSETS / "santa.wav", dtype="float32")
        reference = self.model.create_voice_clone_prompt(
            ref_audio=(torch.from_numpy(voice), rate), ref_text=GREETING,
            preprocess_prompt=False,
        )
        audio = self.model.generate(
            text=texts, language=language, voice_clone_prompt=reference,
            num_step=24, speed=0.93,
        )
        if len(audio) != len(texts):
            raise ValueError("Incomplete narration")
        return [pack_audio(sample, self.model.sampling_rate) for sample in audio]
