"""0x684CD0 CScreenStore::CloseBag, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 18 of the 19
basic blocks of the original.
No set reaches 0x684D83.
"""
import world

CASE = world.case(0x684CD0, 302, 'CScreenStore', 'CScreenStore::CloseBag')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 1, 'set': {'this.m_pBag': 0}},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
