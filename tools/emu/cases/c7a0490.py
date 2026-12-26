"""0x7A0490 CVidFont::Load, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original.
"""
import world

CASE = world.case(0x7A0490, 263, 'CVidFont', 'CVidFont::Load')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 6, 'set': {'LoadToTexture#0.ret': 2}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
