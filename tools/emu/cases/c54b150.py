"""0x54B150 CStore::CStore, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
"""
import world

CASE = world.case(0x54B150, 144, 'CStore', 'CStore::CStore', ours=('map', '??0CStore@@QAE@ABVCResRef@@@Z'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
