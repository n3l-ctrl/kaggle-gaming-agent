import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'notebooks'))
import build  # noqa: E402


def test_notebook_is_up_to_date():
    on_disk = json.loads((ROOT / 'notebooks' / 'gga_submission.ipynb').read_text())
    assert on_disk == build.build(), 'run: python notebooks/build.py'


def test_writefile_cells_rebuild_the_package(tmp_path):
    for cell in build.build()['cells']:
        src = ''.join(cell['source'])
        if src.startswith('%%writefile /kaggle/working/gga_agent/'):
            first, body = src.split('\n', 1)
            target = tmp_path / 'gga_agent' / Path(first.split()[-1]).name
            target.parent.mkdir(exist_ok=True)
            target.write_text(body)
    names = {p.name for p in (tmp_path / 'gga_agent').glob('*.py')}
    assert names == {p.name for p in (ROOT / 'gga_agent').glob('*.py')}
    for p in (tmp_path / 'gga_agent').glob('*.py'):
        compile(p.read_text(), str(p), 'exec')
