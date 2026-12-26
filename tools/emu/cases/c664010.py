"""0x664010 CScreenSinglePlayer::UpdatePartySelectionPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 41 of the 48
basic blocks of the original.
No set reaches the assertions at 0x66415B, 0x664183, 0x6641D3. No set reaches
0x6642A0 (CUIPanel::InvalidateRect).
"""
import world

CASE = world.case(0x664010, 686, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdatePartySelectionPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 109},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
