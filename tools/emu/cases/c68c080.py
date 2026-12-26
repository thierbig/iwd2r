"""0x68C080 CScreenWorld::OnLButtonDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.

Left out: the mouse message is handed on as a pointer or as a number.
"""
import world

CASE = world.case(0x68C080, 113, 'CScreenWorld', 'CScreenWorld::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
