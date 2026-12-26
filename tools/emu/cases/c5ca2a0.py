"""0x5CA2A0 CGroupedSpellList::Load, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 39 of the 59
basic blocks of the original.
"""
import world

CASE = world.case(0x5CA2A0, 771, 'CGroupedSpellList', 'CGroupedSpellList::Load', clean=True)

SETS = {
    'draw-0': {'seed': 29, 'set': {'arg1.0x0': 0, 'arg2.0x0': 0}},
    'draw-1': {'seed': 0, 'set': {'arg1.0x0': 0, 'arg2.0x0': 1}},
    'draw-2': {'seed': 2, 'set': {'arg1.0x0': 2, 'arg2.0x0': 0}},
    'draw-3': {'seed': 3, 'set': {'arg1.0x0': 1, 'arg2.0x0': 0}},
    'draw-4': {'seed': 6, 'set': {'arg1.0x0': 300, 'arg2.0x0': 0}},
    'draw-5': {'seed': 13, 'set': {'arg1.0x0': 2, 'arg2.0x0': 300}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
