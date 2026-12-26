"""0x4C1050 CGameEffectList::CheckEffects, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x4C1050, 39, 'CGameEffectList', 'CGameEffectList::CheckEffects', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 27},
    'draw-3': {'seed': 0, 'set': {'CheckExpiration#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
