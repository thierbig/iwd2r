"""0x4C0E00 CGameEffectList::Unmarshal, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 8 of the 32
basic blocks of the original.
"""
import world

CASE = world.case(0x4C0E00, 407, 'CGameEffectList', 'CGameEffectList::Unmarshal', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 9},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
