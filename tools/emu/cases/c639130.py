"""0x639130 CScreenKeymaps::OnKeyDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x639130, 46, 'CScreenKeymaps', 'CScreenKeymaps::OnKeyDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 121},
    'draw-3': {'seed': 818},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
