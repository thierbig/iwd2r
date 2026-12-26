"""0x63AF80 CScreenLoad::CScreenLoad, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 31 of the 31
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x63AF80, 912, 'CScreenLoad', 'CScreenLoad::CScreenLoad', real=('CKeyInfo::CKeyInfo',), skip=('this+0x1d2', 'this+0x1d4'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
