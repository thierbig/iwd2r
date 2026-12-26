"""0x65E200 CUIControlEditSaveName::OnKeyDown, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 15
basic blocks of the original.
No set reaches the assertions at 0x65E21C, 0x65E244, 0x65E26B.
"""
import world

CASE = world.case(0x65E200, 151, 'CUIControlEditSaveName', 'CUIControlEditSaveName::OnKeyDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
