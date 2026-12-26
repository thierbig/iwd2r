"""0x4E8180 CItem::~CItem, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x4E8180, 180, 'CItem', 'CItem::~CItem', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
