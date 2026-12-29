"""0x77ACF0 CUIControlButtonAI::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77ACF0, 343, 'CUIControlButtonAI', 'CUIControlButtonAI::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 3, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineWorld'}},
    'draw-1': {'seed': 6, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineOptions'}},
    'draw-2': {'seed': 7, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineInventory'}},
    'draw-3': {'seed': 5, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineWorld'}},
    'draw-4': {'seed': 9, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineWorld'}},
    # The Map (+0x1c74) compare had no positive: only Inventory was exercised
    # among the 2nd/3rd gate compares, so a dropped 3rd compare was masked.
    'draw-5': {'seed': 11, 'set': {'chitin.pActiveEngine': '&chitin.m_pEngineMap'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
