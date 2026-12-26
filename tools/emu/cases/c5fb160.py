"""0x5FB160 CScreenConnection::OnKeyDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 27 of the 32
basic blocks of the original.
No set reaches 0x5FB23E, 0x5FB24D, 0x5FB258, 0x5FB25A, 0x5FB264.
"""
import world

CASE = world.case(0x5FB160, 284, 'CScreenConnection', 'CScreenConnection::OnKeyDown')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 531},
    'draw-2': {'seed': 414},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1, 'set': {'arg0': 14}},
    'draw-5': {'seed': 1, 'set': {'arg0': 12}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
