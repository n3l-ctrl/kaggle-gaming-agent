"""Split a Kaggle notebook into plain files, and build it back.

    python tools/nbsplit.py split upstream/<nb>.ipynb stack/     # once, to import a notebook
    python tools/nbsplit.py build stack/ notebooks/stack_submission.ipynb

`stack/manifest.json` keeps the cell order and the notebook metadata (Kaggle inputs, accelerator).
A `%%writefile /kaggle/working/<path>` cell is stored at stack/<path>, so modules keep their real names
and can be imported and tested locally; every other cell is stored as stack/cells/NN_<slug>.(py|md).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

WRITEFILE = re.compile(r'^%%writefile\s+/kaggle/working/(\S+)\s*$')


def _slug(text: str) -> str:
    words = re.findall(r'[a-z0-9]+', text.lower())[:6]
    return '_'.join(words)[:48] or 'cell'


def split(nb_path: Path, out: Path) -> None:
    nb = json.loads(nb_path.read_text(encoding='utf-8'))
    out.mkdir(parents=True, exist_ok=True)
    cells = []
    for i, cell in enumerate(nb['cells']):
        src = ''.join(cell['source'])
        first, _, rest = src.partition('\n')
        m = WRITEFILE.match(first) if cell['cell_type'] == 'code' else None
        if m:
            rel = m.group(1)
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            (out / rel).write_text(rest, encoding='utf-8')
            cells.append({'type': 'code', 'writefile': rel})
            continue
        ext = 'py' if cell['cell_type'] == 'code' else 'md'
        head = re.sub(r'^#.*?:\s*', '', first) if first.startswith('# From') else first
        rel = f'cells/{i:02d}_{_slug(head)}.{ext}'
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(src, encoding='utf-8')
        cells.append({'type': cell['cell_type'], 'file': rel})
    manifest = {'source': nb_path.name, 'metadata': nb.get('metadata', {}), 'nbformat': nb.get('nbformat', 4),
                'nbformat_minor': nb.get('nbformat_minor', 4), 'cells': cells}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def build_cells(stack: Path) -> dict:
    manifest = json.loads((stack / 'manifest.json').read_text(encoding='utf-8'))
    cells = []
    for c in manifest['cells']:
        if 'writefile' in c:
            src = f"%%writefile /kaggle/working/{c['writefile']}\n" + (stack / c['writefile']).read_text(encoding='utf-8')
        else:
            src = (stack / c['file']).read_text(encoding='utf-8')
        lines = src.splitlines(keepends=True)
        cell = {'cell_type': c['type'], 'metadata': {}, 'source': lines}
        if c['type'] == 'code':
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)
    return {'cells': cells, 'metadata': manifest['metadata'], 'nbformat': manifest['nbformat'],
            'nbformat_minor': manifest['nbformat_minor']}


def build(stack: Path, out: Path) -> None:
    out.write_text(json.dumps(build_cells(stack), indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    cmd, a, b = sys.argv[1:4]
    (split if cmd == 'split' else build)(Path(a), Path(b))
    print(f'{cmd}: {a} -> {b}')
