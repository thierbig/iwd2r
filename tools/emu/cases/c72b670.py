"""0x72B670 CGameSprite::ResolvePausedAction, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 20 of the 31
basic blocks of the original.
"""
import world

CASE = world.case(0x72B670, 501, 'CGameSprite', 'CGameSprite::ResolvePausedAction', clean=True)

SETS = {
    'draw-0': {'seed': 36, 'set': {'Orderable#0.ret': 1}},
    'draw-1': {'seed': 39},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 36},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
