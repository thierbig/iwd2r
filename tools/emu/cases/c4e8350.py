"""0x4E8350 CItem::SetResRef, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 19 of the 19
basic blocks of the original.
"""
import world

CASE = world.case(0x4E8350, 227, 'CItem', 'CItem::SetResRef')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'GetResObject#0.ret': 0}},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 6},
    'draw-6': {'seed': 23},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
