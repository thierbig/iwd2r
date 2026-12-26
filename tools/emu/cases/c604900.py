"""0x604900 CUIControlEditConnectionWithDefault::OnEditReturn, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 20 of the 21
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x604900, 310, 'CUIControlEditConnectionWithDefault', 'CUIControlEditConnectionWithDefault::OnEditReturn')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 14},
    'draw-5': {'seed': 6},
    'draw-6': {'seed': 2},
    'draw-7': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
