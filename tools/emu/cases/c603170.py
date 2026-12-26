"""0x603170 CUIControlButtonConnectionLoadGame::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 32
basic blocks of the original.
No set reaches the assertions at 0x60319C, 0x60324F, 0x603276.
"""
import world

CASE = world.case(0x603170, 517, 'CUIControlButtonConnectionLoadGame', 'CUIControlButtonConnectionLoadGame::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
