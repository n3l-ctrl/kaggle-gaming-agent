# Diag 2 (2026-12-12): replay the same games several times and keep, per play, frames, actions, the
# coach's notes, its journal and the controller events, to compare good and bad plays of one game.
def run_diag2(games, setup=None):
    if setup:
        setup()
    work = _bench_setup()
    Path('/tmp/bench_proxy_agent.py').write_text(PROXY)
    srv = http.server.HTTPServer(('127.0.0.1', BENCH_PORT), _BenchHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _, meta = bench_games(work)
    root = Path('/kaggle/working/diag2')
    seen, out = {}, []
    for g in games:
        seen[g] = seen.get(g, 0) + 1
        d = root / f'{g}_{seen[g]}'
        d.mkdir(parents=True, exist_ok=True)
        DIAG.update(dir=d, n=0)
        _BenchHandler.agent = None
        r = bench_pass(work, f'D_{g}_{seen[g]}', [g], meta)
        out.append(r)
        DIAG['dir'] = None
        try:
            a = _BenchHandler.agent
            q, todo, seen_ids = None, [a], set()
            while todo and q is None:
                o = todo.pop(0)
                if id(o) in seen_ids or o is None:
                    continue
                seen_ids.add(id(o))
                if hasattr(o, 'ctl_events'):
                    q = o
                else:
                    todo += [v for v in vars(o).values() if hasattr(v, '__dict__') and not isinstance(v, type)][:50] if hasattr(o, '__dict__') else []
            q = q or a
            parts = ['NOTES:\n' + str(getattr(q, 'notes', '')),
                     'JOURNAL:\n' + '\n---\n'.join(str(j) for j in getattr(q, 'journal', [])),
                     'CTL EVENTS:\n' + '\n'.join(str(e) for e in getattr(q, 'ctl_events', []))]
            (d / 'coach.txt').write_text('\n\n'.join(parts)[:60000])
        except Exception as exc:
            print('[diag2] coach dump failed', exc, flush=True)
        try:
            _contact_sheet(d)
        except Exception as exc:
            print('[diag2] sheet failed', g, exc, flush=True)
        print(f'[diag2] {g} #{seen[g]}: {DIAG["n"]} steps, score {r["mean"]:.3f}', flush=True)
    srv.shutdown()
    return out


DIAG2 = None if RERUN else run_diag2(['captain_katamov'] * 4 + ['terraform'] * 4,
                                     lambda: (globals().update(RULES_FIX=False), turns_fix(False), ctl_fix(False)))
