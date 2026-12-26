"""0x4E3E50 CUIControlTextDisplay::GetString, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 3
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E3E50, 32, 'CUIControlTextDisplay', 'CUIControlTextDisplay::GetString')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
