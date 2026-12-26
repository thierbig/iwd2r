"""0x5FC6F0 CScreenConnection::SummonPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 25 of the 34
basic blocks of the original.
No set reaches the assertions at 0x5FC731, 0x5FC75B, 0x5FC791, 0x5FC80E. No set
reaches 0x5FC70F.
"""
import world

CASE = world.case(0x5FC6F0, 337, 'CScreenConnection', 'CScreenConnection::SummonPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
