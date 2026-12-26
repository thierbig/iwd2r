"""0x680EC0 CUIControlScrollBarStoreSpell::OnPageUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 19
basic blocks of the original.
No set reaches the assertions at 0x680ED4, 0x680F5A, 0x680F82.
"""
import world

CASE = world.case(0x680EC0, 248, 'CUIControlScrollBarStoreSpell', 'CUIControlScrollBarStoreSpell::OnPageUp')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
