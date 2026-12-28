"""0x62D7B0 CUIControlButtonInventorySlot::OnLButtonDown, in a made-up world (tools/emu/world.py).

8 sets: the first 6 were found by the search in that module, the other 2
were written by hand. They reach 14 of the 15 basic blocks of the original.

The original: an inactive control (byte +0x1E) or one without LBUTTON in
m_nMouseButtons (byte +0x138 against 0x84C920) returns FALSE at once
(0x62D7BB, 0x62D7CF); otherwise m_bPressed = 1 (+0x134),
m_pPanel->m_pManager->SetCapture(this, MOUSELBUTTON) (0x4D4030), the
virtual InvalidateRect (vtable +0x50), then the manager's bytes
field_2D = 0, field_32 = m_nID and field_1C = 0 (0x62D803..0x62D80A);
pInventory = g_pBaldurChitin->m_pEngineInventory asserted not NULL
(line 6524, 0x62D821); m_bMultiPlayerViewable (+0x518) zero returns FALSE
(0x62D843); else BeginSwap (0x62F100), SwapWithSlot(m_nID, TRUE, -1, TRUE)
(0x62F360, arguments pushed 1, -1, 1, m_nID), EndSwap (0x62F230),
field_666 = TRUE, field_66A = FALSE, return TRUE. Ours does the same in
the same order.

The hand sets (the control must be made active and given the left button,
the world plants neither):
  no-inventory  m_pEngineInventory = NULL -> the assert (0x62D821)
  not-viewable  m_bMultiPlayerViewable = 0 -> returns FALSE (0x62D843)

Not tested: 0x62D836, the dead 'add esp, 0x10' behind the assertion
(UtilAssert does not return).
"""
import world

CASE = world.case(0x62D7B0, 218, 'CUIControlButtonInventorySlot', 'CUIControlButtonInventorySlot::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 5, 'set': {'this.m_nID': 1}},
    'no-inventory': {'seed': 0, 'set': {
        'this.m_bActive': 1,
        'this.m_nMouseButtons': 1,
        'chitin.m_pEngineInventory': 0,
    }},
    'not-viewable': {'seed': 0, 'set': {
        'this.m_bActive': 1,
        'this.m_nMouseButtons': 1,
        'chitin.m_pEngineInventory.m_bMultiPlayerViewable': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
