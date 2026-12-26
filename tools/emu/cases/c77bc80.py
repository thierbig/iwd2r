"""0x77BC80 CUIControlTextDisplayDialog::OnItemSelected, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.
No set reaches 0x77BCCA, 0x77BCEA.
"""
import world

CASE = world.case(0x77BC80, 118, 'CUIControlTextDisplayDialog', 'CUIControlTextDisplayDialog::OnItemSelected')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 367},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
