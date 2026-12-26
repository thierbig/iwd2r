"""0x4E3FD0 CUIControlTextDisplay::GetItemBossPosition, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 6
basic blocks of the original.
No set reaches 0x4E3FE9.
"""
import world

CASE = world.case(0x4E3FD0, 40, 'CUIControlTextDisplay', 'CUIControlTextDisplay::GetItemBossPosition')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
