"""0x4DB070 CUIControlEditMultiLine::OnLButtonUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4DB070, 75, 'CUIControlEditMultiLine', 'CUIControlEditMultiLine::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
