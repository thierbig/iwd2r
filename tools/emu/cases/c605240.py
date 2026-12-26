"""0x605240 CUIControlButtonConnectionLobbyMenu::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 12
basic blocks of the original.
No set reaches the assertion at 0x605253.
"""
import world

CASE = world.case(0x605240, 91, 'CUIControlButtonConnectionLobbyMenu', 'CUIControlButtonConnectionLobbyMenu::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 3}},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 0, 'set': {'this.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
