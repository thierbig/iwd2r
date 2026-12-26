"""0x698410 CUIControlButtonWorldDeathQuit::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 16
basic blocks of the original.
"""
import world

CASE = world.case(0x698410, 220, 'CUIControlButtonWorldDeathQuit', 'CUIControlButtonWorldDeathQuit::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
