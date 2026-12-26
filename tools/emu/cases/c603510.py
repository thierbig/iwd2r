"""0x603510 CUIControlButtonConnectionJoinGame::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original.
No set reaches the assertion at 0x60353B.
"""
import world

CASE = world.case(0x603510, 296, 'CUIControlButtonConnectionJoinGame', 'CUIControlButtonConnectionJoinGame::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
