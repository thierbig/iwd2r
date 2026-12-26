"""0x604BE0 CUIControlButtonConnectionCreateGameNewGame::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.
No set reaches the assertion at 0x604BF0.
"""
import world

CASE = world.case(0x604BE0, 74, 'CUIControlButtonConnectionCreateGameNewGame', 'CUIControlButtonConnectionCreateGameNewGame::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
