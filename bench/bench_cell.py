"""GGA bench: play our in-notebook agent on the open jam games (alexchilton/gga-open-jam-games-test-set)
during a commit run, score each game, and print a table. Never runs in the competition rerun.

The harness loads an agent *file* in a spawned process, but our agent lives in this notebook
(the model backends, the coach thread). So the agent file is a thin proxy that sends each
observation to a small HTTP server in this process, where the real Agent answers.

Variants: VARIANTS is a list of (tag, setup) where setup() changes globals of this notebook
before the pass. Results go to /kaggle/working/bench/<tag>.json and a summary table.
"""
import http.server, json, os, pickle, shutil, statistics, subprocess, sys, threading, time, traceback
from pathlib import Path

BENCH_MINUTES = float(os.environ.get('BENCH_MINUTES', '2'))
BENCH_PORT = 8765
_G = globals()


def _bench_setup():
    t0 = time.time()
    inp = Path('/kaggle/input')
    harness = next(inp.rglob('gga/protocol.py')).parents[1]
    kit = next(inp.rglob('kit/wheels')).parent
    games_ds = next(inp.rglob('tools/extra_games_score.py')).parents[1]
    work = Path('/tmp/gga_games')
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(games_ds, work)
    raw = work / 'data' / 'raw'
    raw.mkdir(parents=True, exist_ok=True)
    shutil.copytree(harness / 'gga', raw / 'gga')
    for f in ['games.json', '__init__.py']:
        shutil.copy(harness / f, raw / f)
    if not Path('/tmp/browsers').exists():
        subprocess.run(f'cp -r {kit}/browsers /tmp && chmod -R +x /tmp/browsers', shell=True, check=True)
    subprocess.run(f'dpkg -i {kit}/debs/*.deb > /dev/null 2>&1', shell=True)
    subprocess.run(f'{sys.executable} -m pip install -q --no-index --find-links {kit}/wheels playwright',
                   shell=True)
    print(f'[bench] setup {time.time() - t0:.0f} s', flush=True)
    return work


DIAG = {'dir': None, 'n': 0, 'every': 10}


def _diag_record(obs, action):
    d = DIAG['dir']
    if d is None:
        return
    DIAG['n'] += 1
    n = DIAG['n']
    if n == 1:
        (d / 'info.txt').write_text(repr(getattr(obs, 'info', {}))[:6000])
    if n % DIAG['every'] == 1 and getattr(obs, 'frames', None):
        (d / f'{n:05d}.jpg').write_bytes(obs.frames[-1][1])
    rem = (getattr(obs, 'info', {}) or {}).get('remaining_s')
    with open(d / 'actions.txt', 'a') as f:
        f.write(f'{n}\t{rem}\t{repr(action)[:400]}\n')


class _BenchHandler(http.server.BaseHTTPRequestHandler):
    agent = None

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers['Content-Length']))
        try:
            if self.path == '/reset':
                if _BenchHandler.agent is None or pickle.loads(body):
                    _BenchHandler.agent = _G['Agent']()
                out = ('ok', None)
            else:
                obs, tools, kw = pickle.loads(body)
                act = _BenchHandler.agent.step(obs, tools)
                try:
                    _diag_record(obs, act)
                except Exception as exc:
                    print('[diag] record failed', exc, flush=True)
                out = ('ok', act)
        except Exception as exc:
            out = ('err', f'{type(exc).__name__}: {exc}\n{traceback.format_exc()[-1500:]}')
        data = pickle.dumps(out)
        self.send_response(200)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


PROXY = '''
import os, pickle, urllib.request
URL = "http://127.0.0.1:%d"
def _call(path, obj):
    req = urllib.request.Request(URL + path, data=pickle.dumps(obj), method="POST")
    status, val = pickle.loads(urllib.request.urlopen(req, timeout=600).read())
    if status != "ok":
        raise RuntimeError(val)
    return val
class Agent:
    def __init__(self):
        _call("/reset", os.environ.get("BENCH_FRESH") == "1")
    def step(self, obs, tools, **kw):
        return _call("/step", (obs, tools, {}))
''' % BENCH_PORT


# Bench 1 (B played twice) gave these 10 games the same score both times: they carry no signal.
BENCH_SKIP = {'cat_out', 'dive_and_pick', 'gauntlet_13c', 'hyperspace', 'off_line', 'radius_raid',
              'rainbow_dash', 'roads', 'sopwith_back', 'stay_off_the_line'}


def bench_games(work):
    meta = json.loads((work / 'data/extra_games/games_extra.json').read_text())['games']
    games = sorted(g for g, v in meta.items() if v.get('scoring') and not v.get('trivial'))
    return [g for g in games if g not in BENCH_SKIP], meta


def bench_pass(work, tag, games, meta):
    out_dir = Path('/kaggle/working/bench')
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH='/tmp/browsers', GGA_HEADLESS='1', BENCH_FRESH='1')
    cmd = [sys.executable, '-u', 'tools/extra_games_score.py', '--agent', '/tmp/bench_proxy_agent.py',
           '--jobs', '1', '--games', ','.join(games), '--tag', tag, '--minutes', str(BENCH_MINUTES)]
    r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, env=env)
    if r.returncode:
        print(r.stderr[-3000:], flush=True)
    res = {}
    for g in games:
        p = work / 'logs/extra_games/runs' / tag / f'{g}.json'
        row = json.loads(p.read_text()) if p.exists() else {}
        rd = row.get('reading') or {}
        raw = rd.get('best_value', rd.get('value'))
        sc = meta[g]['scoring']
        norm = None if raw is None else min(1.0, max(0.0, (float(raw) - sc['idle']) / (sc['reference'] - sc['idle'])))
        res[g] = dict(raw=raw, norm=norm, status=row.get('status'))
    vals = [v['norm'] or 0.0 for v in res.values()]
    summary = dict(tag=tag, mean=round(statistics.mean(vals), 4), games=len(vals),
                   minutes=BENCH_MINUTES, wall_s=round(time.time() - t0), per_game=res)
    (out_dir / f'{tag}.json').write_text(json.dumps(summary, indent=1))
    print(f'[bench] {tag}: mean {summary["mean"]:.4f} over {len(vals)} games, {summary["wall_s"]} s', flush=True)
    return summary


def run_bench(variants):
    work = _bench_setup()
    Path('/tmp/bench_proxy_agent.py').write_text(PROXY)
    srv = http.server.HTTPServer(('127.0.0.1', BENCH_PORT), _BenchHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    games, meta = bench_games(work)
    print(f'[bench] {len(games)} games: {", ".join(games)}', flush=True)
    results = []
    for tag, setup in variants:
        if setup:
            setup()
        _BenchHandler.agent = None
        results.append(bench_pass(work, tag, games, meta))
    print('\n[bench] per game (normalised):')
    print('game'.ljust(26) + ''.join(r['tag'][:12].rjust(13) for r in results))
    for g in games:
        print(g.ljust(26) + ''.join(
            ('-' if r['per_game'][g]['norm'] is None else f"{r['per_game'][g]['norm']:.3f}").rjust(13)
            for r in results))
    print('MEAN'.ljust(26) + ''.join(f"{r['mean']:.4f}".rjust(13) for r in results), flush=True)
    srv.shutdown()
    return results


def run_ab(setup_a, setup_b, order='ABBAABBA'):
    """Paired comparison: interleave A and B passes (ABBA against drift), then per-game means and
    the mean B-A difference with its standard error over (game, round) pairs."""
    setups = {'A': setup_a, 'B': setup_b}
    count = {'A': 0, 'B': 0}
    variants = []
    for v in order:
        count[v] += 1
        variants.append((f'{v}{count[v]}', setups[v]))
    results = run_bench(variants)
    games = list(results[0]['per_game'])
    by = {'A': [r for r in results if r['tag'][0] == 'A'], 'B': [r for r in results if r['tag'][0] == 'B']}
    n = min(len(by['A']), len(by['B']))
    diffs = []
    print('\n[bench] A/B per game (mean over passes):')
    for g in games:
        a = [r['per_game'][g]['norm'] or 0.0 for r in by['A']]
        b = [r['per_game'][g]['norm'] or 0.0 for r in by['B']]
        diffs += [y - x for x, y in zip(a[:n], b[:n])]
        print(g.ljust(26) + f'{statistics.mean(a):.3f}'.rjust(8) + f'{statistics.mean(b):.3f}'.rjust(8))
    ma = statistics.mean(r['mean'] for r in by['A'])
    mb = statistics.mean(r['mean'] for r in by['B'])
    pass_d = [rb['mean'] - ra['mean'] for ra, rb in zip(by['A'], by['B'])]
    se = statistics.stdev(pass_d) / len(pass_d) ** 0.5 if len(pass_d) > 1 else float('nan')
    print(f'[bench] A mean {ma:.4f}  B mean {mb:.4f}  B-A {mb - ma:+.4f}  (se over passes {se:.4f}, '
          f'{n} pairs, pass diffs {[round(d, 3) for d in pass_d]})', flush=True)
    return results


def _contact_sheet(d, cols=6, side=320):
    from PIL import Image
    shots = sorted(d.glob('*.jpg'))
    if not shots:
        return
    step = max(1, len(shots) // 36)
    shots = shots[::step][:36]
    ims = []
    for p in shots:
        im = Image.open(p).convert('RGB')
        im.thumbnail((side, side))
        ims.append((p.stem, im))
    h = max(im.height for _, im in ims) + 18
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * side, rows * h), 'white')
    from PIL import ImageDraw
    dr = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(ims):
        x, y = (i % cols) * side, (i // cols) * h
        sheet.paste(im, (x, y + 18))
        dr.text((x + 4, y + 2), f'step {int(name)}', fill='black')
    sheet.save(d.parent / f'{d.name}.png')


def run_diag(games):
    """Play each game once and keep, per game, a frame every DIAG['every'] steps, every action
    and the game brief in /kaggle/working/diag/<game>/, plus a contact sheet <game>.png."""
    work = _bench_setup()
    Path('/tmp/bench_proxy_agent.py').write_text(PROXY)
    srv = http.server.HTTPServer(('127.0.0.1', BENCH_PORT), _BenchHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _, meta = bench_games(work)
    root = Path('/kaggle/working/diag')
    out = []
    for g in games:
        d = root / g
        d.mkdir(parents=True, exist_ok=True)
        DIAG.update(dir=d, n=0)
        _BenchHandler.agent = None
        out.append(bench_pass(work, f'D_{g}', [g], meta))
        DIAG['dir'] = None
        try:
            _contact_sheet(d)
        except Exception as exc:
            print('[diag] sheet failed', g, exc, flush=True)
        print(f'[diag] {g}: {DIAG["n"]} steps, score {out[-1]["mean"]:.3f}', flush=True)
    srv.shutdown()
    return out
