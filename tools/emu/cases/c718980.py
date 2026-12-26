"""0x718980 CGameSprite::CheckLauncherType, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 44
basic blocks of the original.
"""
import world

CASE = world.case(0x718980, 388, 'CGameSprite', 'CGameSprite::CheckLauncherType', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 18},
    'draw-2': {'seed': 0, 'set': {'arg0.0x10': 2}},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
