"""0x6848D0 CUIControlEditStoreRequesterAmount::KillFocus, in a made-up world (tools/emu/world.py).

5 sets; they reach 14 of the 16 basic blocks of the original.
No set reaches the assertion at 0x6848E9 (pStore NULL) nor the dead
add-esp tail 0x6848FE behind the noreturn assert.

The 'amount-1' set drives the real write arm: it forces the GetGroupItem
route (field_14E6 = 0) with an empty group list (count = 0), so GetGroupItem
takes its default arm and fills cItem from a fresh CScreenStoreItem whose
ctor sets m_nMaxCount = 1; the sentinel pin on field_14DE (0xDEADBEEF) makes
the store visible in the changed-cells readout. atol is a semantic import
(it parses the actual m_sText buffer; `#k.ret` does not apply to it), and
m_sText = b'1' makes it return 1, so the unsigned range check at 0x684989
(jbe) and 0x68498D (ja against m_nMaxCount, cItem base +0x24 = m_nMaxCount
-- the ctor writes confirm the slot) both pass on both sides and 0x684993
stores field_14DE = 1, witnessed identically on both sides as
`changed ['chitin.m_pEngineStore+0x14de=00000001']`.

Probe with an in-range planted group node (count = 1, n0.data.m_nMaxCount
= 10, m_sText = b'3') did not store -- same delivery-through-list membrane
as 0x6813C0; the default-arm route above avoids it entirely.
"""
import world

CASE = world.case(0x6848D0, 222, 'CUIControlEditStoreRequesterAmount', 'CUIControlEditStoreRequesterAmount::KillFocus')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    # Write arm: atol("1") = 1 passes the unsigned > 0 check at 0x684989 and
    # the <= m_nMaxCount check at 0x68498D (default-arm m_nMaxCount = 1), so
    # 0x684993 stores field_14DE = 1 over the sentinel pin on both sides.
    'amount-1': {'seed': 0,
                 'set': {
                     'this.m_sText': b'1',
                     'chitin.m_pEngineStore.field_14E6': 0,
                     'chitin.m_pEngineStore.field_14E2': 0,
                     'chitin.m_pEngineStore.field_14DE': 3735928559,  # 0xDEADBEEF sentinel
                     'chitin.m_pEngineStore.m_lGroupItems.count': 0,
                 }, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
