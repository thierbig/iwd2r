"""0x680410 CUIControlScrollBarStoreIdentify::OnPageUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 19
basic blocks of the original.
No set reaches the assertions at 0x680424, 0x6804AA, 0x6804D2.
"""
import world

CASE = world.case(0x680410, 248, 'CUIControlScrollBarStoreIdentify', 'CUIControlScrollBarStoreIdentify::OnPageUp')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
