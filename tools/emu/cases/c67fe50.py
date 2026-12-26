"""0x67FE50 CUIControlScrollBarStoreStore::OnPageUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 19
basic blocks of the original.
No set reaches the assertions at 0x67FE64, 0x67FEEA, 0x67FF12.
"""
import world

CASE = world.case(0x67FE50, 248, 'CUIControlScrollBarStoreStore', 'CUIControlScrollBarStoreStore::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
