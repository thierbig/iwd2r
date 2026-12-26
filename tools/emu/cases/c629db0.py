"""0x629DB0 CScreenInventory::OnAbilitiesButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 25
basic blocks of the original.
No set reaches the assertion at 0x629DFA. No set reaches 0x629E54, 0x629E5F
(CScreenInventory::DismissPopup), 0x629E66 (CScreenInventory::SetErrorString),
0x629E77.
"""
import world

CASE = world.case(0x629DB0, 353, 'CScreenInventory', 'CScreenInventory::OnAbilitiesButtonClick')

SETS = {
    'draw-0': {'seed': 16},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 19},
    'draw-3': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
