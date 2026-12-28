"""0x6813C0 CUIControlButtonStoreStoreItem::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 17 of the 20
basic blocks of the original.
'no-store' pins m_pEngineStore to 0 so the pStore assertion at
0x6813D9 fires on both sides (EQUAL(assert)).
Still unreachable: the dead assert tails 0x6813EE/0x68145A, and
0x6814AE (the deselect fixups of the inlined SelectStoreItem) --
see the 'select' set below for how far the steering gets and what
stops it.
"""
import world

CASE = world.case(0x6813C0, 307, 'CUIControlButtonStoreStoreItem', 'CUIControlButtonStoreStoreItem::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 352},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 6},
    # the exe inlines SelectStoreItem and UpdateStoreCost. This set steers
    # the inlined select machinery: with m_bSelected = 0 both sides witness
    # the select write (changed cell n0.data+0xc = 1) and the cost walk
    # (m_nStoreCost += m_nValue -> +0x4f0 = 999). With m_bSelected = 1 the
    # emulator delivers m_bSelected = 0 out of GetStoreItem in every variant
    # tried (list count 1, 2 and 3, six deterministic --one runs), so the
    # deselect fixups at 0x6814ae ([eax+0x18] = [eax+0x1c], [eax+0x20] = 1
    # behind `jne 0x6814bb`) never run here. The select bounds provably pass
    # (the pin-0 write cell shows GetAt reached the node), and exe and ours
    # are arm-for-arm identical through 0x6814bb (6813C0.asm + our
    # SelectStoreItem/UpdateStoreCost/GetStoreItem), both sides byte-identical
    # in every run: an emulator-observation limitation, not a difference.
    'select': {'seed': 0, 'set': {
        'this.m_pPanel.m_nID': 2,
        'this.m_nID': 5,
        'chitin.m_pEngineStore.m_nTopStoreItem': 0,
        'chitin.m_pEngineStore.m_lStoreItems.count': 1,
        'chitin.m_pEngineStore.m_lStoreItems.n0.data.m_bSelected': 0,
        'chitin.m_pEngineStore.m_lStoreItems.n0.data.m_nValue': 999,
        'chitin.m_pEngineStore.m_lStoreItems.n0.data.m_nSingleValue': 777,
        'chitin.m_pEngineStore.m_lStoreItems.n0.data.m_nCount': 5,
    }},
    'no-store': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
