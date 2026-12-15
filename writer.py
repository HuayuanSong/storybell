"""Use the same Qwen writer with a smaller, quantized build on Apple silicon."""

from book import GentlePrompt, add_scenes, messages, picture_messages, read_story

WRITER = "Qwen/Qwen3-4B-Instruct-2507"
REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
MLX_MODEL = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
MLX_REVISION = "50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b"


class Writer:
    def __init__(self, device):
        self.mac = device == "mps"
        if self.mac:
            from huggingface_hub import snapshot_download
            from mlx_lm import load

            self.model, self.tokenizer = load(snapshot_download(MLX_MODEL, revision=MLX_REVISION))
        else:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            self.tokenizer = AutoTokenizer.from_pretrained(WRITER, revision=REVISION)
            self.model = AutoModelForCausalLM.from_pretrained(
                WRITER, revision=REVISION,
                dtype=torch.float32 if device == "cpu" else torch.bfloat16,
            ).to(device).eval()

    def complete(self, prompt, limit, temperature):
        if self.mac:
            from mlx_lm import generate
            from mlx_lm.sample_utils import make_sampler

            return generate(
                self.model, self.tokenizer, prompt,
                max_tokens=limit, sampler=make_sampler(temp=temperature, top_p=0.9, top_k=20),
                verbose=False,
            )
        import torch

        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        with torch.inference_mode():
            result = self.model.generate(
                **inputs, max_new_tokens=limit, do_sample=True, temperature=temperature,
                top_p=0.90, top_k=20, pad_token_id=self.tokenizer.eos_token_id,
            )
        return self.tokenizer.decode(
            result[0, inputs.input_ids.shape[-1]:], skip_special_tokens=True
        )

    def draft(self, chat, limit, parse):
        for attempt in range(2):
            prompt = self.tokenizer.apply_chat_template(
                chat, tokenize=False, add_generation_prompt=True, enable_thinking=False
            )
            answer = self.complete(prompt, limit, 0.64 if not attempt else 0.42)
            try:
                return parse(answer)
            except GentlePrompt:
                raise
            except ValueError as exc:
                if attempt:
                    raise ValueError("The writer could not finish this book. Try a simpler idea.") from exc
                chat[-1]["content"] += (
                    "\nFollow the format carefully. One unnumbered first line, "
                    "then just one short line per numbered paragraph. No other lines."
                )

    def write(self, idea, age, length):
        story = self.draft(
            messages(idea, age, length), 80 + 110 * length,
            lambda answer: read_story(answer, "en", length),
        )
        return self.draft(
            picture_messages(story), 100 + 65 * length,
            lambda answer: add_scenes(story, answer),
        )
