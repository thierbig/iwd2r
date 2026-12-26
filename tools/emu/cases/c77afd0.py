"""0x77AFD0 CUIControlPortraitWorld::OnMouseMove, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 20 of the 20
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77AFD0, 397, 'CUIControlPortraitWorld', 'CUIControlPortraitWorld::OnMouseMove')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
