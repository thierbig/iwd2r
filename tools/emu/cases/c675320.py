"""0x675320 CItem::operator==, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x675320, 81, 'CItem', 'CItem::operator==', ours=('map', '??8CItem@@QAE_NABV0@@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 65},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
