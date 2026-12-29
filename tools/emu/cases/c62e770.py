"""0x62E770 CUIControlButtonInventoryAppearance::OnLButtonDown, in a made-up world (tools/emu/world.py).

7 sets; the first six were found by the search in that module, the last is
written by hand. They reach all 10 basic blocks of the original: 'draw-6'
has the inventory not multiplayer viewable (m_bMultiPlayerViewable 0), so
the button answers FALSE before BeginSwap (the je 0x62E7A7).
"""
import world

CASE = world.case(0x62E770, 91, 'CUIControlButtonInventoryAppearance', 'CUIControlButtonInventoryAppearance::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 5, 'set': {'BeginSwap#0.ret': 4}},
    'draw-6': {'seed': 5, 'set': {'chitin.m_pEngineInventory.m_bMultiPlayerViewable': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
