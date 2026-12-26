"""0x5864F0 IcewindMisc_GetResRefName5864F0, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 38 of the 39
basic blocks of the original.
"""
import world

CASE = world.case(0x5864F0, 731, None, 'IcewindMisc_GetResRefName5864F0', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'FindKey#0.ret': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 0, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 0}},
    'draw-4': {'seed': 0, 'set': {'FindKey#0.ret': 0, 'CSound#0.ret': 3, '~CItem#0.ret': 3}},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
