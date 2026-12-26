"""0x4D5000 CUIControlButton::OnRButtonUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original.
No set reaches 0x4D5061.
"""
import world

CASE = world.case(0x4D5000, 111, 'CUIControlButton', 'CUIControlButton::OnRButtonUp')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
