import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import nbsplit  # noqa: E402

UPSTREAM = ROOT / 'upstream' / 'gga-0-399-thinking-coach-fast-actor-turn-mode.ipynb'


def sources(nb):
    return [(c['cell_type'], ''.join(c['source'])) for c in nb['cells']]


def test_submission_notebook_is_up_to_date():
    on_disk = json.loads((ROOT / 'notebooks' / 'stack_submission.ipynb').read_text(encoding='utf-8'))
    assert on_disk == nbsplit.build_cells(ROOT / 'stack'), 'run: python tools/nbsplit.py build stack notebooks/stack_submission.ipynb'


def test_split_then_build_gives_back_the_notebook(tmp_path):
    nbsplit.split(UPSTREAM, tmp_path)
    upstream = json.loads(UPSTREAM.read_text(encoding='utf-8'))
    rebuilt = nbsplit.build_cells(tmp_path)
    assert sources(rebuilt) == sources(upstream)
    assert rebuilt['metadata'] == upstream['metadata']


def test_every_python_file_compiles():
    for p in sorted((ROOT / 'stack').rglob('*.py')):
        compile(p.read_text(encoding='utf-8'), str(p), 'exec')
