"""0x4C4330 CGameEffect::FeedBackImmuneToResource, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 41 of the 50
basic blocks of the original.
"""
import world

CASE = world.case(0x4C4330, 617, None, 'CGameEffect::FeedBackImmuneToResource', clean=True)

SETS = {
    'draw-0': {'seed': 3, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1}},
    'draw-1': {'seed': 1, 'set': {'FindKey#0.ret': 1, 'FindKey#1.ret': 0}},
    'draw-2': {'seed': 3, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1, 'GetResObject#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 0}},
    'draw-4': {'seed': 605, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1}},
    'draw-5': {'seed': 8, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1}},
    'draw-6': {'seed': 12, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
