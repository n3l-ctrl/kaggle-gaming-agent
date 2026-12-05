"""Model backends. A backend turns (image, system text, user text, reply prefix) into the reply's text."""
from __future__ import annotations

from typing import Protocol

from PIL import Image


class Backend(Protocol):
    def complete(self, image: Image.Image, system: str, user: str, prefix: str, max_new_tokens: int) -> str:
        """Return the model's continuation after `prefix` (without the prefix)."""


class GemmaTransformers:
    """Gemma 4 31B (4-bit QAT weights) in plain transformers, as in the official starter notebook."""

    def __init__(self, weights_dir: str):
        import contextlib
        import io
        from pathlib import Path

        _prefetch(Path(weights_dir) / 'model.safetensors')

        import torch
        from compressed_tensors.offload import remove_dispatch
        from transformers import AutoConfig, AutoModelForImageTextToText, AutoProcessor

        self.processor = AutoProcessor.from_pretrained(weights_dir)
        config = AutoConfig.from_pretrained(weights_dir)
        config.quantization_config['dequantize'] = True  # unpack 4-bit weights to bfloat16 while loading
        with contextlib.redirect_stderr(io.StringIO()):
            self.model = AutoModelForImageTextToText.from_pretrained(
                weights_dir, config=config, dtype=torch.bfloat16, device_map='cuda')
        remove_dispatch(self.model)  # compressed-tensors leaves a per-layer wrapper that slows every token

    def complete(self, image, system, user, prefix, max_new_tokens=64):
        messages = [
            {'role': 'system', 'content': [{'type': 'text', 'text': system}]},
            {'role': 'user', 'content': [{'type': 'image'}, {'type': 'text', 'text': user}]},
        ]
        prompt = self.processor.apply_chat_template(messages, add_generation_prompt=True) + prefix
        inputs = self.processor(text=prompt, images=[image], return_tensors='pt').to(self.model.device)
        out = self.model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False,
                                  prompt_lookup_num_tokens=20)
        return self.processor.decode(out[0, inputs['input_ids'].shape[1]:], skip_special_tokens=True)


def _prefetch(path, piece: int = 64 * 2**20, streams: int = 16) -> None:
    """Read a file in parallel streams first: /kaggle/input is slow per stream but scales."""
    import os
    from concurrent.futures import ThreadPoolExecutor

    if not os.path.isfile(path):
        return
    fd = os.open(path, os.O_RDONLY)
    try:
        with ThreadPoolExecutor(streams) as pool:
            list(pool.map(lambda off: os.pread(fd, piece, off), range(0, os.fstat(fd).st_size, piece)))
    finally:
        os.close(fd)
