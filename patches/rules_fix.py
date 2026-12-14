# Fix A (2026-12-11): read the game's controls text.
#  - a game that "starts at once": no blind start probes in the opening seconds;
#  - keys the controls tie to reset / help / pause / menu are never start candidates;
#  - controls that say how to restart (after GAME OVER ...): do it once the screen has stood still a while.
# RULES_FIX = False gives back the original behaviour (the bench flips it between passes).
import re as _re

RULES_FIX = True
RF_STILL_S = 2.0          # the coach reads a game-over / menu screen and it stood still this long -> restart input
RF_STILL_CLICK_S = 6.0    # a click restart is also played after this long still, coach or not
RF_GAP_S = 4.0            # at most one restart input per this long
_RF_AT_ONCE = _re.compile(r'(starts?|begins?)( playing)? (at once|immediately|right away|automatically|on load)'
                          r'|no (start|title) (screen|menu)', _re.I)
_RF_RESTART = _re.compile(r'restart|play again|try again|new game|start over|again after (dying|death|a crash|losing)'
                          r'|after (dying|death|game over|losing)', _re.I)
_RF_BAD = _re.compile(r'\b(reset|resets|restart|restarts|help|pause|pauses|quit|quits|menu|mute|mutes|sound|music|'
                      r'fullscreen|full screen)\b', _re.I)
_RF_NAMED = {'space': 'Space', 'spacebar': 'Space', 'enter': 'Enter', 'return': 'Enter', 'escape': 'Escape',
             'esc': 'Escape', 'tab': 'Tab', 'backspace': 'Backspace', 'shift': 'Shift'}


def _rf_keys_in(clause):
    keys = {_RF_NAMED[m.lower()] for m in _re.findall(r'\b(space(?:bar)?|enter|return|escape|esc|tab|backspace|shift)\b',
                                                       clause, _re.I)}
    keys |= {m.lower() for m in _re.findall(r'(?<![\w-])([A-Z])(?![\w-])', clause)}   # "R", "P"
    return keys


def rf_read_controls(controls):
    """(starts_at_once, banned keys, restart input: 'click' | [keys] | None) from a controls text."""
    controls = controls or ''
    bad, restart = set(), None
    for clause in _re.split(r'[.;]', controls):
        if _RF_BAD.search(clause):
            bad |= _rf_keys_in(clause)
        if restart is None and _RF_RESTART.search(clause):
            if _re.search(r'\b(click|tap)\b', clause, _re.I):
                restart = 'click'
            else:
                restart = sorted(_rf_keys_in(clause)) or None
    return bool(_RF_AT_ONCE.search(controls)), bad, restart


if 'StartStepAgent' in globals():
    _rf_orig_new_game = StartStepAgent._new_game
    _rf_orig_menu_state = StartStepAgent._menu_state
    _rf_orig_step = StartStepAgent.step

    def _rf_new_game(self, info):
        _rf_orig_new_game(self, info)
        at_once, bad, restart = rf_read_controls((info or {}).get('controls', '') if info else '')
        self._rf = dict(at_once=at_once, bad=bad, restart=restart, last_restart=-99.0)
        if RULES_FIX and bad:
            self.candidates = [o for o in self.candidates if not (set(getattr(o, 'keys', ()) or ()) & bad)]

    def _rf_menu_state(self, obs, scene):
        _rf_orig_menu_state(self, obs, scene)
        rf = getattr(self, '_rf', None)
        if RULES_FIX and rf and rf['at_once'] and obs.elapsed_s <= PROBE_OPEN_S:
            self.on_menu = False

    def _rf_step(self, obs, tools):
        action = _rf_orig_step(self, obs, tools)
        rf = getattr(self, '_rf', None)
        if not (RULES_FIX and rf and rf['restart']):
            return action
        still_s = getattr(self, 'static_steps', 0) * 0.2
        gemma = getattr(self, 'gemma', None)
        over = coach_reads_menu(getattr(gemma, 'notes', '')) and still_s >= RF_STILL_S
        if rf['restart'] == 'click' and still_s >= RF_STILL_CLICK_S:
            over = True
        if over and obs.elapsed_s - rf['last_restart'] >= RF_GAP_S:
            rf['last_restart'] = obs.elapsed_s
            w = int((obs.info or {}).get('width') or 640)
            h = int((obs.info or {}).get('height') or 640)
            self.previous = 'restart (controls)'
            if rf['restart'] == 'click':
                return Action('click', {'x': w // 2, 'y': h // 2})
            return Action('sequence', {'steps': [{'keys': list(rf['restart']), 'buttons': [], 'duration_ms': 100},
                                                 {'keys': [], 'buttons': [], 'duration_ms': 0}]})
        return action

    StartStepAgent._new_game = _rf_new_game
    StartStepAgent._menu_state = _rf_menu_state
    StartStepAgent.step = _rf_step
    print('rules fix installed, RULES_FIX =', RULES_FIX)
