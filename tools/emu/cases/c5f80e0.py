"""0x5F80E0 CUIControlScrollBarCharacterSkills::OnPageUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 11
basic blocks of the original.
No set reaches the assertions at 0x5F80F3, 0x5F8153.
"""
import world

CASE = world.case(0x5F80E0, 172, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
