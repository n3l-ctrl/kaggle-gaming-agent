"""Build the Kaggle submission notebook from the gga_agent package.

    python notebooks/build.py   ->   notebooks/gga_submission.ipynb

Each module of gga_agent/ becomes a %%writefile cell, so the notebook is self-contained (no extra dataset).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / 'gga_agent'
OUT = ROOT / 'notebooks' / 'gga_submission.ipynb'

INTRO = """# GGA agent: modular Gemma 4 31B baseline

Built from `gga_agent/` in the repo by `notebooks/build.py`; do not edit this notebook by hand.

**Inputs**: the competition data and `gemma-4-31b-it-qat-w4a16-ct` (as in the official starter).
**Accelerator**: RTX Pro 6000. **Internet**: off.

To submit: Save & Run All, wait for it to finish, then *Submit to Competition* from the version viewer.
"""

SETUP = """import os, subprocess, sys
from pathlib import Path

root = Path('/kaggle/input')
harness = next(root.rglob('gga/protocol.py')).parents[1]
kit = next(root.rglob('kit/wheels')).parent

# Chromium is only needed for the local play cell; the competition rerun brings its own games.
chromium = subprocess.Popen(f'cp -r {kit}/browsers /tmp && chmod -R +x /tmp/browsers'
                            f' && dpkg -i {kit}/debs/*.deb > /dev/null 2>&1', shell=True)
subprocess.run(f'pip install -q --no-index --find-links {kit}/wheels playwright compressed-tensors',
               shell=True, check=True)
subprocess.Popen(['Xvfb', ':99', '-screen', '0', '1920x1080x24'],
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
sys.path.insert(0, str(harness))
sys.path.insert(0, '/kaggle/working')
os.environ.update(GGA_ROOT=str(harness), GGA_SEED='0', DISPLAY=':99', PLAYWRIGHT_BROWSERS_PATH='/tmp/browsers')
Path('/kaggle/working/gga_agent').mkdir(parents=True, exist_ok=True)
"""

ENTRY = """%%writefile /kaggle/working/agent.py
import sys
sys.path.insert(0, '/kaggle/working')
from gga_agent.policy import Agent  # noqa: E402,F401  (the server instantiates Agent())
"""

LOAD = """from gga_agent.policy import Agent
agent = Agent()   # loads Gemma once; the server reuses the same model
"""

PLAY = """# Plays one sample game for a short while to check the agent (skipped in the competition rerun).
GAME, PLAY_SECONDS = 'asteroid_capitalist', 30
if not os.getenv('KAGGLE_IS_COMPETITION_RERUN'):
    from gga.game import Game
    if chromium.wait():
        raise RuntimeError('Installing Chromium failed')
    game = Game(GAME, video_dir='/kaggle/working')
    game.initialize({'minutes': PLAY_SECONDS / 60})
    tools, turns, refused = game.tools(), 0, []
    while not game.is_terminal():
        obs = game.get_observation()
        result = game.handle_tool(*(lambda a: (a.tool, a.params))(agent.step(obs, tools)))
        turns += 1
        if not result['ok'] and not game.is_terminal():
            refused.append(result.get('error'))
    game.stop()
    print(f'{turns} turns, last reply {agent.last_action!r}, {len(refused)} refused {refused[:2]}')
"""

SERVE = """from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer
GGAInferenceServer().run()
"""


def md(text):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': text.splitlines(keepends=True)}


def code(text):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [],
            'source': text.splitlines(keepends=True)}


def build() -> dict:
    cells = [md(INTRO), code(SETUP)]
    for path in sorted(PKG.glob('*.py')):
        cells.append(code(f'%%writefile /kaggle/working/gga_agent/{path.name}\n' + path.read_text()))
    cells += [code(ENTRY), code(LOAD), code(PLAY), code(SERVE)]
    return {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python',
                                                        'name': 'python3'}},
            'nbformat': 4, 'nbformat_minor': 5}


if __name__ == '__main__':
    OUT.write_text(json.dumps(build(), indent=1) + '\n')
    print(f'wrote {OUT.relative_to(ROOT)}')
