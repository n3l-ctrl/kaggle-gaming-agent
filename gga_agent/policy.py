"""The Agent the competition server loads: Agent.step(obs, tools) -> Action."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass

from PIL import Image

from . import prompts, vision
from .compat import Action


@dataclass
class Config:
    reply_seconds: float = 1.25   # pad every reply to this wall time (repeatable runs); 0 = send when ready
    max_side: int = 768           # longest side of the image the model sees
    max_upscale: float = 3.0      # a small cropped canvas is enlarged up to this factor
    crop: bool = True             # show only the game area when the page around it is one flat colour
    still_threshold: float = 3 / 65536  # fewer changed pixels than this fraction: screen unchanged
    max_new_tokens: int = 64


def parse_reply(text: str) -> dict | None:
    """First JSON object of the reply as {'tool':..., 'params':...}, or None."""
    try:
        choice = json.JSONDecoder().raw_decode(text.strip())[0]
    except ValueError:
        return None
    if not isinstance(choice, dict) or not isinstance(choice.get('tool'), str):
        return None
    params = choice.get('params', {})
    if not isinstance(params, dict):
        return None
    return {'tool': choice['tool'], 'params': params}


def grid_to_pixels(params: dict, box: vision.Box) -> dict:
    """Map 0-999 grid coordinates on the model's image (the crop `box`) to page pixels, in place."""
    targets = [params, *[s for s in params.get('steps', []) if isinstance(s, dict)]]
    for t in targets:
        if 'x' in t and 'y' in t:
            gx = min(max(int(float(t['x'])), 0), 999)
            gy = min(max(int(float(t['y'])), 0), 999)
            t['x'] = box.left + gx * (box.width - 1) // 999
            t['y'] = box.top + gy * (box.height - 1) // 999
    return params


class Agent:
    def __init__(self, backend=None, config: Config | None = None):
        self.cfg = config or Config()
        self.backend = backend if backend is not None else _default_backend()
        self.thought_s = 0.0
        self._reset()
        self.last_elapsed = float('inf')

    def _reset(self):
        self.last_action = 'none'
        self.last_good: dict | None = None   # last parsed action whose effect changed the screen
        self.last_sent: dict | None = None
        self.prev_frame: Image.Image | None = None
        self.box: vision.Box | None = None

    def _view(self, frame: Image.Image) -> tuple[Image.Image, vision.Box]:
        box = vision.game_area(frame) if self.cfg.crop else vision.Box(0, 0, *frame.size)
        img = frame.crop((box.left, box.top, box.right, box.bottom))
        scale = min(self.cfg.max_side / max(img.size), self.cfg.max_upscale)
        if abs(scale - 1) > 1e-3:
            img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))))
        return img, box

    def step(self, obs, tools=None):
        start = time.time()
        if obs.elapsed_s < self.last_elapsed:   # the clock started again: a new game
            self._reset()
        self.last_elapsed = obs.elapsed_s

        frame = vision.decode(obs.image)
        moved = None
        if self.prev_frame is not None and self.prev_frame.size == frame.size:
            moved = vision.change(self.prev_frame, frame) >= self.cfg.still_threshold
            if moved and self.last_sent is not None:
                self.last_good = self.last_sent
        self.prev_frame = frame
        feedback = {None: '', True: 'The screen changed since then.',
                    False: 'The screen did not change since then.'}[moved]

        img, box = self._view(frame)
        text = self.backend.complete(img, prompts.RULES, prompts.brief(obs.info, self.last_action, feedback),
                                     prompts.START, self.cfg.max_new_tokens)
        reply = prompts.START + text
        self.last_action = reply.strip().splitlines()[0][:300] if reply.strip() else 'none'

        choice = parse_reply(reply)
        if choice is None and self.last_good is not None:   # unusable reply: repeat what last moved the screen
            choice = {'tool': self.last_good['tool'], 'params': json.loads(json.dumps(self.last_good['params']))}
            grid = None
        else:
            grid = choice
        self.thought_s = time.time() - start
        time.sleep(max(0.0, self.cfg.reply_seconds - self.thought_s))
        if choice is None:
            self.last_sent = None
            return Action('skip', {})
        if grid is not None:   # fresh model reply: keep its grid form for repeats, send pixels
            self.last_sent = {'tool': choice['tool'], 'params': json.loads(json.dumps(choice['params']))}
            try:
                params = grid_to_pixels(choice['params'], box)
            except (TypeError, ValueError):
                self.last_sent = None
                return Action('skip', {})
        else:
            self.last_sent = self.last_good
            params = grid_to_pixels(choice['params'], box)
        return Action(choice['tool'], params)


_BACKEND = None


def _default_backend():  # pragma: no cover - needs the GPU and the attached weights
    """Load the model once per process: the notebook's play cell and the server share it."""
    global _BACKEND
    if _BACKEND is None:
        from pathlib import Path

        from .backend import GemmaTransformers
        weights = next(Path('/kaggle/input').rglob('gemma-4-31b-it-qat-w4a16-ct/*/model.safetensors')).parent
        _BACKEND = GemmaTransformers(str(weights))
    return _BACKEND
