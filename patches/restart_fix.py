# Fix E (2026-12-13): restart quickly after a game over, never throw progress away with Restart.
# From Diag 2: captain_katamov lost ~50 s looking for the restart key (the game ignores keys for a second after
# GAME OVER, so the coach decided Space / Enter did not work); terraform lost its progress to a Restart click.
#  1. Prompt: games ignore input for a moment after a game over -> press the key again before giving up on it;
#     never Restart / Reset / New game / Menu while the game still runs.
#  2. Restart probes: once the coach has read a game-over / menu screen for RS_WAIT_S, the actor's input is
#     replaced every RS_GAP_S by a restart probe (keys the controls name, Space, Enter, a click, ...), animated
#     screen or not (the old unstick probes need a frozen screen). Probing stops after a scene change until the
#     coach's next reply, and after RS_MAX probes per reading.
#  3. While the coach does not read a game-over / menu screen, the actor never sees its sentences about
#     restart / reset / new game (it clicked them from the PLAN).
# restart_fix(False) gives back the original behaviour (the bench flips it between passes).
import re as _re

RS_FIX = True
RS_WAIT_S = 2.5          # the coach's game-over / menu reading stood this long -> probes start
RS_GAP_S = 1.2           # one probe per this long
RS_MAX = 10              # probes per coach reading
RS_SCENE = 0.08          # screen change after a probe that counts as the restart having worked
RS_PROBES = ['tap Space', 'tap Enter', 'click 500 500', 'tap Space', 'tap r', 'click 500 620', 'tap Enter',
             'click 500 380', 'tap ArrowUp', 'tap z']
_RS_OLD = '- Title / menu / game-over screens: click Play/Start/Retry or press the key shown (Enter, Space).'
_RS_NEW = ('- Title / menu / game-over screens: click Play/Start/Retry or press the key shown (Enter, Space) at once. '
           'Many games ignore input for a second or two after a game over: if a key did nothing, press it again '
           'before deciding it does not work ("press any key" means any key or a click). '
           'Never click Restart, Reset, New game, Menu or Quit while a game is still running: it throws away the '
           'progress (score, level, upgrades); use them only on a game-over screen.')
_RS_DANGER = _re.compile(r'restart|reset|new game|start over|main menu|quit', _re.I)


def restart_fix(on=True):
    """Flip the fix; also swaps the menu / game-over tactic line in the coach's prompt."""
    global RS_FIX, SYSTEM_PLAN
    RS_FIX = bool(on)
    base = SYSTEM_PLAN.replace(_RS_NEW, _RS_OLD)
    SYSTEM_PLAN = base.replace(_RS_OLD, _RS_NEW) if on else base


def _rs_controls_keys(info):
    """Restart keys the controls name (rules_fix reader when installed), as probe commands."""
    try:
        restart = rf_read_controls((info or {}).get('controls', ''))[2]
    except Exception:
        return []
    if restart == 'click':
        return ['click 500 500']
    return [f'tap {k}' for k in (restart or [])][:2]


def _rs_safe_notes(notes):
    """Drop sentences about restart / reset / new game from PLAN and LEARNED (the actor reads them)."""
    out = []
    for line in (notes or '').splitlines():
        if line.upper().startswith(('PLAN', 'LEARNED')):
            head, _, body = line.partition(':')
            parts = [p for p in _re.split(r'(?<=[.;!])\s+', body.strip()) if not _RS_DANGER.search(p)]
            line = f'{head}: ' + ' '.join(parts)
        out.append(line)
    return '\n'.join(out)


if 'QwenAgent' in globals() and not hasattr(QwenAgent, '_rs_orig_step'):
    QwenAgent._rs_orig_step = QwenAgent._step
    QwenAgent._rs_orig_new_game = QwenAgent._new_game
    QwenAgent._rs_orig_act_prompt = QwenAgent._act_prompt

    def _rs_new_game(self):
        QwenAgent._rs_orig_new_game(self)
        self._rs = dict(since=None, notes=None, last=-99.0, n=0, done_notes=None, probes=None)
        RS_STATS['games'] += 1

    def _rs_act_prompt(self, info, el, refused, skey):
        if not RS_FIX or coach_reads_menu(self.notes):
            return QwenAgent._rs_orig_act_prompt(self, info, el, refused, skey)
        notes = self.notes
        self.notes = _rs_safe_notes(notes)
        try:
            return QwenAgent._rs_orig_act_prompt(self, info, el, refused, skey)
        finally:
            self.notes = notes

    def _rs_step(self, obs, tools):
        before = getattr(self, 'prev_small', None)
        res = QwenAgent._rs_orig_step(self, obs, tools)
        if not RS_FIX:
            return res
        rs = getattr(self, '_rs', None)
        if rs is None:
            rs = self._rs = dict(since=None, notes=None, last=-99.0, n=0, done_notes=None, probes=None)
        el = self.last_elapsed
        info = getattr(obs, 'info', None) or {}
        if rs['probes'] is None:
            rs['probes'] = _rs_controls_keys(info) + RS_PROBES
        menu = coach_reads_menu(self.notes) and self.notes != rs['done_notes']
        if not menu:
            rs.update(since=None, notes=None, n=0)
            return res
        if self.notes != rs['notes']:                 # a new reading: start its clock again
            rs.update(since=el, notes=self.notes, n=0)
        # a probe changed the scene: wait for the coach to read the new screen
        after = getattr(self, 'prev_small', None)
        delta = (float(abs(after - before).mean()) if before is not None and after is not None
                 and before.shape == after.shape else 0.0)
        if rs['n'] > 0 and el - rs['last'] <= 2.0 and delta > RS_SCENE:
            rs['done_notes'] = self.notes
            RS_STATS['restarts'] += 1
            return res
        if (self.mode not in ('act', 'repeat', 'unstick') or el - rs['since'] < RS_WAIT_S
                or el - rs['last'] < RS_GAP_S or rs['n'] >= RS_MAX):
            return res
        # replace the actor's input of this step by a restart probe
        if self.log and self.log[-1] is self.next_entry:
            self.log.pop()
        self.next_entry = None
        probe = rs['probes'][rs['n'] % len(rs['probes'])]
        rs['n'] += 1
        rs['last'] = el
        self.mode = 'restart'
        info_w = int(info.get('width') or 640)
        info_h = int(info.get('height') or 640)
        action = self._send(parse_program(probe), info_w, info_h, el, None)
        RS_STATS['probes'] += 1
        return action, 0.0

    QwenAgent._new_game = _rs_new_game
    QwenAgent._step = _rs_step
    QwenAgent._act_prompt = _rs_act_prompt

RS_STATS = globals().get('RS_STATS') or dict(games=0, probes=0, restarts=0)
restart_fix(RS_FIX)
print('restart fix installed, RS_FIX =', RS_FIX)
