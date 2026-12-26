"""0x566080 IcewindCGameEffectTurnUndead::ApplyEffect, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 39 of the 52
basic blocks of the original.
"""
import world

CASE = world.case(0x566080, 864, 'IcewindCGameEffectTurnUndead', 'IcewindCGameEffectTurnUndead::ApplyEffect', real=('CalculateTurnUndeadFinalSourceRoll',), clean=True)

SETS = {
    'draw-0': {'seed': 24},
    'draw-1': {'seed': 24, 'set': {'this.m_dwFlags': 2}},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 15, 'set': {'this.m_dwFlags': 3, 'this.m_secondaryType': 2}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
