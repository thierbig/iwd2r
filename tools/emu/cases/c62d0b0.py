"""0x62D0B0 CUIControlButtonInventorySlot::UpdateHighlight, in a made-up world (tools/emu/world.py).

6 sets: the 5 search draws plus no-item-frame-not0; they reach 26 of the 30
basic blocks of the original.
no-item-frame-not0 plants m_pEngineInventory.m_pTempItem 0 with
m_cVidCell.m_nCurrentFrame 1, taking the reset-to-frame-0 tail
(0x62D119-0x62D138: FrameSet + InvalidateRect vcall). Still missed:
0x62D0C7/0x62D0F9 (assert blocks entered past `jne`) with their dead tails
0x62D0DC/0x62D10E.
"""
import world

CASE = world.case(0x62D0B0, 315, 'CUIControlButtonInventorySlot', 'CUIControlButtonInventorySlot::UpdateHighlight')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 5},
    'no-item-frame-not0': {'seed': 0, 'set': {
        'chitin.m_pEngineInventory.m_pTempItem': 0,
        'this.m_cVidCell.m_nCurrentFrame': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
