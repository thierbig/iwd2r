"""0x65F040 CUIControlScrollBarSaveGames::OnPageUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 18
basic blocks of the original.
No set reaches the assertions at 0x65F053, 0x65F0AB, 0x65F0DA, 0x65F102.
"""
import world

CASE = world.case(0x65F040, 247, 'CUIControlScrollBarSaveGames', 'CUIControlScrollBarSaveGames::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
