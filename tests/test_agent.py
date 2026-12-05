import io
from types import SimpleNamespace

from PIL import Image, ImageDraw

from gga_agent import vision
from gga_agent.policy import Agent, Config, grid_to_pixels, parse_reply


def jpeg(img):
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=90)
    return buf.getvalue()


def page(canvas_color=(200, 30, 30), dot=None):
    """A 1280x720 flat grey page with a 400x300 canvas at (440, 210)."""
    img = Image.new('RGB', (1280, 720), (40, 40, 40))
    d = ImageDraw.Draw(img)
    d.rectangle([440, 210, 839, 509], fill=canvas_color)
    if dot:
        d.ellipse([dot[0] - 10, dot[1] - 10, dot[0] + 10, dot[1] + 10], fill=(255, 255, 255))
    return img


def obs(img, elapsed):
    return SimpleNamespace(image=jpeg(img), elapsed_s=elapsed,
                           info={'description': 'Score points.', 'controls': 'Arrows.', 'width': img.width,
                                 'height': img.height})


class FakeBackend:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, image, system, user, prefix, max_new_tokens):
        self.calls.append((image.size, user))
        return self.replies.pop(0)


def test_game_area_finds_canvas():
    box = vision.game_area(page())
    assert abs(box.left - 440) <= 2 and abs(box.top - 210) <= 2
    assert abs(box.width - 400) <= 3 and abs(box.height - 300) <= 3


def test_game_area_full_frame_on_busy_border():
    img = Image.effect_noise((320, 240), 80).convert('RGB')
    assert vision.game_area(img) == vision.Box(0, 0, 320, 240)


def test_parse_reply():
    assert parse_reply('{"tool":"click","params":{"x":1,"y":2}} trailing') == {'tool': 'click',
                                                                            'params': {'x': 1, 'y': 2}}
    assert parse_reply('nope') is None
    assert parse_reply('{"tool":"click","params":3}') is None


def test_grid_to_pixels_maps_into_box():
    box = vision.Box(100, 50, 500, 350)
    p = grid_to_pixels({'x': 0, 'y': 999}, box)
    assert p == {'x': 100, 'y': 349}
    s = grid_to_pixels({'steps': [{'x': 999, 'y': 0, 'keys': []}]}, box)
    assert s['steps'][0]['x'] == 499 and s['steps'][0]['y'] == 50


def test_step_crops_and_scales_and_repeats_on_bad_reply():
    backend = FakeBackend([
        'press_key","params":{"key":"Space"}}',
        'click","params":{"x":500,"y":500}}',
        'garbage',
    ])
    agent = Agent(backend, Config(reply_seconds=0))
    a1 = agent.step(obs(page(), 0.0))
    assert a1.tool == 'press_key'
    w, h = backend.calls[0][0]  # 400x300 canvas enlarged to the 768 side
    assert w == 768 and abs(h - 576) <= 3
    a2 = agent.step(obs(page(dot=(600, 300)), 0.2))   # screen changed after the key press
    assert 'changed' in backend.calls[1][1]
    assert a2.tool == 'click' and 438 <= a2.params['x'] <= 842 and 208 <= a2.params['y'] <= 512
    a3 = agent.step(obs(page(dot=(700, 400)), 0.4))   # bad reply: repeat the click, which moved the screen
    assert a3.tool == 'click'


def test_new_game_resets_state():
    backend = FakeBackend(['press_key","params":{"key":"a"}}', 'garbage'])
    agent = Agent(backend, Config(reply_seconds=0))
    agent.step(obs(page(), 30.0))
    a = agent.step(obs(page(dot=(500, 300)), 0.1))   # clock went back: new game, nothing to repeat
    assert a.tool == 'skip'
    assert 'Previous action: none' in backend.calls[1][1]


def test_change_ignores_identical_and_sees_small_sprite():
    assert vision.change(vision.decode(jpeg(page())), vision.decode(jpeg(page()))) == 0
    assert vision.change(vision.decode(jpeg(page())), vision.decode(jpeg(page(dot=(600, 300))))) >= 3 / 65536
