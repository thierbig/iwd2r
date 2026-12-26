"""0x65F140 CUIControlScrollBarSaveGames::OnPageDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 20
basic blocks of the original.
No set reaches the assertions at 0x65F153, 0x65F1C2, 0x65F1F1, 0x65F218.
"""
import world

CASE = world.case(0x65F140, 269, 'CUIControlScrollBarSaveGames', 'CUIControlScrollBarSaveGames::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2, 'set': {'chitin.m_pEngineSave.m_nTopGameSlot': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
