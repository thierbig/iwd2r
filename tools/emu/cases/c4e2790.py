"""0x4E2790 CUIControlTextDisplay::OnScroll, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E2790, 148, 'CUIControlTextDisplay', 'CUIControlTextDisplay::OnScroll')

SETS = {
    'draw-0': {'seed': 1, 'set': {'arg1': 5, 'this.m_plstStrings.count': 3}},
    'draw-1': {'seed': 0, 'set': {'arg1': 2, 'this.m_plstStrings.count': 1}},
    'draw-2': {'seed': 2, 'set': {'arg1': 5, 'this.m_plstStrings.count': 2}},
    'draw-3': {'seed': 3, 'set': {'arg1': 2, 'this.m_plstStrings.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
