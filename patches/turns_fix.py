# Fix B (2026-12-11): turn-based games. The coach played one move per reply (~15 s of game time each):
# the diagnostic saw glitched_15 idle 86 s of 120. Ask it to chain several sure moves in one ACT.
# turns_fix(False) gives back the original prompt (the bench flips it between passes).
_TF_OLD = 'chain several moves with ; only when you are sure of them'
_TF_NEW = ('chain 3 to 8 moves with ; in one ACT (each reply costs about 15 s of game time, so one move per reply '
           'wastes the clock), and end the chain at the first move you are not sure of')
if '_TF_BASE' not in globals():
    _TF_BASE = SYSTEM_PLAN


def turns_fix(on=True):
    global SYSTEM_PLAN
    SYSTEM_PLAN = _TF_BASE.replace(_TF_OLD, _TF_NEW) if on else _TF_BASE


turns_fix(True)
print('turns fix installed:', _TF_NEW[:40] in SYSTEM_PLAN)
