"""0x698140 CUIControlButtonWorldDeathLoad::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 20 of the 30
basic blocks of the original.
No set reaches the assertions at 0x698153, 0x698182, 0x6981BF. No set reaches
0x698226, 0x698234, 0x69823E, 0x69824C (CBaldurMessage::ObjectControlRequest).
"""
import world

CASE = world.case(0x698140, 379, 'CUIControlButtonWorldDeathLoad', 'CUIControlButtonWorldDeathLoad::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
