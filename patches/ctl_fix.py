# Fix C (2026-12-12): protections around the coach's controller (idea from discussion 766900, "APC").
#  1. Flash auto-resume: a scene change (explosion, hit flash, screen shake) stopped the controller until the
#     coach's next reply (~15 s). Now it resumes by itself as soon as the screen looks like the playfield again
#     (within CF_RESUME_S), at most CF_MAX_RESUMES times per 30 s.
#  2. Controller ledger: every controller the coach replaces is kept with how it did (time played, scene
#     changes, errors). The coach sees the ledger and can bring one back with "CODE: restore N".
#  3. Statistics per game (CTL_STATS, ctl_report()): steps played by the controller, starts, stops, resumes.
# ctl_fix(False) gives back the original behaviour (the bench flips it between passes).
import re as _re
import time as _cf_time
import numpy as _cf_np

CTL_FIX = True
CF_RESUME_S = 10.0       # a controller stopped by a scene change resumes by itself within this long ...
CF_SIMILAR = 0.15        # ... once the game area differs from the playfield before the change by less than this
CF_MAX_RESUMES = 3       # at most this many automatic resumes per 30 s (more = the scene really changed)
CF_LEDGER_N = 4          # controllers kept in the ledger
_CF_SENT = ("\nCODE: restore N brings back controller #N from LEDGER (fresh memory) when it played better than "
            "the current one (higher score, longer survival).")
_CF_ANCHOR = 'CODE: keep keeps the running controller (and resumes it after a pause), CODE: none stops it.'
_CF_RESTORE = _re.compile(r'(?im)^[ \t*#]*CODE[ \t*]*:[ \t*]*restore[ \t#]*(\d+)')
CTL_STATS = {}           # game key -> counters


def ctl_fix(on=True):
    """Flip the fix; also adds / removes the restore sentence in the coach's prompt."""
    global CTL_FIX, SYSTEM_PLAN
    CTL_FIX = bool(on)
    base = SYSTEM_PLAN.replace(_CF_ANCHOR + _CF_SENT, _CF_ANCHOR)
    SYSTEM_PLAN = base.replace(_CF_ANCHOR, _CF_ANCHOR + _CF_SENT) if on else base


def _cf_diff(a, b):
    if a is None or b is None or a.shape != b.shape:
        return 1.0
    return float((_cf_np.abs(a - b).max(-1) > CTL_TOL).mean())


def _cf_stats(self):
    key = getattr(self, '_cf_key', None)
    if key is None:
        key = self._cf_key = f'{len(CTL_STATS) + 1:02d} {(self.desc or "")[:50]}'
    return CTL_STATS.setdefault(key, dict(steps=0, ctl_steps=0, starts=0, rejects=0, stops={}, resumes=0,
                                          restores=0, fix=CTL_FIX))


def _cf_entry(c, el):
    on_s = getattr(c, '_cf_on_s', 0.0)
    return dict(id=getattr(c, '_cf_id', 0), src=c.src, fn=c.fn, on_s=on_s, calls=c.n,
                flashes=getattr(c, '_cf_flashes', 0), errors=getattr(c, '_cf_errors', 0), born=c.t0, ended=el)


if 'QwenAgent' in globals() and not hasattr(QwenAgent, '_cf_orig_step'):
    QwenAgent._cf_orig_new_game = QwenAgent._new_game
    QwenAgent._cf_orig_step = QwenAgent._step
    QwenAgent._cf_orig_ctl_stop = QwenAgent._ctl_stop
    QwenAgent._cf_orig_ctl_advice = QwenAgent._ctl_advice
    QwenAgent._cf_orig_ctl_brief = QwenAgent._ctl_brief

    def _cf_new_game(self):
        QwenAgent._cf_orig_new_game(self)
        self._cf_key = None
        self._cf_ledger = []         # entries of _cf_entry, newest last
        self._cf_next_id = 1
        self._cf_ref = None          # playfield view before the last scene change stop
        self._cf_resumes = []        # times of automatic resumes
        self._cf_last_el = None

    def _cf_step(self, obs, tools):
        if not hasattr(self, '_cf_ledger'):
            self._cf_ledger, self._cf_next_id, self._cf_ref, self._cf_resumes, self._cf_last_el = [], 1, None, [], None
        res = QwenAgent._cf_orig_step(self, obs, tools)
        el = self.last_elapsed
        st = _cf_stats(self)
        st['steps'] += 1
        c = self.ctl
        if c is not None and c.on:
            st['ctl_steps'] += 1
            if self._cf_last_el is not None:
                c._cf_on_s = getattr(c, '_cf_on_s', 0.0) + max(0.0, min(1.0, el - self._cf_last_el))
        self._cf_last_el = el
        # 1. flash auto-resume, checked on the view of this observation
        if (CTL_FIX and c is not None and not c.on and c.stopped == 'scene change' and self._cf_ref is not None
                and el - getattr(c, 'stop_t', -1e9) <= CF_RESUME_S and self.ctl_vnow is not None):
            self._cf_resumes = [t for t in self._cf_resumes if el - t < 30.0]
            if len(self._cf_resumes) < CF_MAX_RESUMES and _cf_diff(self.ctl_vnow, self._cf_ref) < CF_SIMILAR:
                c.on, c.still, c.errors = True, 0, 0
                self.ctl_cur = self.ctl_prev = None
                self._cf_resumes.append(el)
                self._cf_ref = None
                st['resumes'] += 1
                self.ctl_events.append(f'auto-resume {el:.1f}s')
        return res

    def _cf_ctl_stop(self, why, el, drop=False):
        c = self.ctl
        if c is not None and c.on:
            st = _cf_stats(self)
            k = why.split(':')[0][:30]
            st['stops'][k] = st['stops'].get(k, 0) + 1
            if why == 'scene change':
                c._cf_flashes = getattr(c, '_cf_flashes', 0) + 1
                self._cf_ref = self.ctl_cur          # the last view the controller played on
            if why.startswith('error'):
                c._cf_errors = getattr(c, '_cf_errors', 0) + 1
        if drop and c is not None and CTL_FIX:
            self._cf_keep(c, el)
        QwenAgent._cf_orig_ctl_stop(self, why, el, drop)

    def _cf_keep(self, c, el):
        if getattr(c, '_cf_id', 0) and all(e['id'] != c._cf_id for e in self._cf_ledger):
            self._cf_ledger.append(_cf_entry(c, el))
            del self._cf_ledger[:-CF_LEDGER_N]

    def _cf_ctl_advice(self, out):
        el = self.last_elapsed
        m = _CF_RESTORE.search(out or '') if CTL_FIX else None
        if m:
            want = int(m.group(1))
            e = next((e for e in self._cf_ledger if e['id'] == want), None)
            if e is None:
                self.ctl_note = f'there is no controller #{want} in LEDGER'
                return
            if self.ctl is not None:
                self._cf_keep(self.ctl, el)
            self._cf_ledger = [x for x in self._cf_ledger if x['id'] != want]
            c = Controller(e['fn'], e['src'], el)
            c._cf_id = want
            self.ctl, self.ctl_note, self.ctl_cur, self.ctl_prev = c, '', None, None
            self._cf_ref = None
            st = _cf_stats(self)
            st['restores'] += 1
            self.ctl_events.append(f'restore #{want} {el:.1f}s')
            return
        before = self.ctl
        nrej = len(self.ctl_events)
        QwenAgent._cf_orig_ctl_advice(self, out)
        st = _cf_stats(self)
        if any(ev.startswith('reject') for ev in self.ctl_events[nrej:]):
            st['rejects'] += 1
        if self.ctl is not None and self.ctl is not before:
            self.ctl._cf_id = self._cf_next_id
            self._cf_next_id += 1
            st['starts'] += 1
            self._cf_ref = None
            if before is not None and CTL_FIX:
                self._cf_keep(before, el)
        elif self.ctl is None and before is not None and CTL_FIX:
            self._cf_keep(before, el)

    def _cf_ctl_brief(self, el):
        text = QwenAgent._cf_orig_ctl_brief(self, el)
        if not CTL_FIX:
            return text
        if self.ctl is not None and getattr(self.ctl, '_cf_id', 0):
            text = text.replace('CONTROLLER: ', f'CONTROLLER #{self.ctl._cf_id}: ', 1)
        if getattr(self, '_cf_ledger', None):
            lines = []
            for e in self._cf_ledger[::-1]:
                first = next((l.strip() for l in e['src'].splitlines() if l.strip() and not l.strip().startswith('def ')), '')
                lines.append(f"  #{e['id']}: played {e['on_s']:.0f} s ({e['calls']} calls), {e['flashes']} scene changes,"
                             f" {e['errors']} errors, replaced {el - e['ended']:.0f} s ago; starts: {first[:70]}")
            text += '\nLEDGER (earlier controllers; CODE: restore N brings one back):\n' + '\n'.join(lines)
        return text

    QwenAgent._new_game = _cf_new_game
    QwenAgent._step = _cf_step
    QwenAgent._ctl_stop = _cf_ctl_stop
    QwenAgent._cf_keep = _cf_keep
    QwenAgent._ctl_advice = _cf_ctl_advice
    QwenAgent._ctl_brief = _cf_ctl_brief


def ctl_report(clear=False):
    """One line per game: share of steps played by the controller, starts, stops by reason, resumes, restores."""
    rows = []
    for k, s in CTL_STATS.items():
        share = s['ctl_steps'] / max(1, s['steps'])
        stops = ', '.join(f'{r} x{n}' for r, n in sorted(s['stops'].items(), key=lambda x: -x[1]))
        rows.append(f"[ctl] {'on ' if s['fix'] else 'off'} {k[:44]:44s} ctl {share:4.0%} starts {s['starts']} "
                    f"rejects {s['rejects']} resumes {s['resumes']} restores {s['restores']} | {stops}")
    print('\n'.join(rows))
    try:
        with open('/kaggle/working/ctl_stats.txt', 'a') as f:
            f.write('\n'.join(rows) + '\n')
    except Exception:
        pass
    if clear:
        CTL_STATS.clear()
    return rows


ctl_fix(True)
print('ctl fix installed:', hasattr(QwenAgent, '_cf_orig_step') if 'QwenAgent' in globals() else False,
      '| restore sentence in prompt:', _CF_SENT[:30] in SYSTEM_PLAN)
