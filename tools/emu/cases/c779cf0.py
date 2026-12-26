"""0x779CF0 CUIControlPortraitGeneral::OnLButtonDoubleClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x779CF0, 49, 'CUIControlPortraitGeneral', 'CUIControlPortraitGeneral::OnLButtonDoubleClick')

SETS = {
    'draw-0': {'seed': 3, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineMap'}},
    'draw-1': {'seed': 0, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineWorld'}},
    'draw-2': {'seed': 5, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineMap'}},
    'draw-3': {'seed': 7, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineMap'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
