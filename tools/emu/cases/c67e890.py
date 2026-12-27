"""0x67E890 CScreenStore::UpdateRequesterPanel, in a made-up world (tools/emu/world.py).

8 sets; they reach 23 of the 29 basic blocks of the original.
The three pinned-NULL sets reach the panel/button/edit assertions at 0x67E924,
0x67E94A, 0x67E971 (their fall-throughs 0x67E939/0x67E95F/0x67E986 are dead
tails after the noreturn assert). 'group-item-real' runs CScreenStore::
GetGroupItem for real on a planted m_lGroupItems entry (all-EQUAL) but does
not reach the CItem::GetItemIcon trio at 0x67E9D8/0x67E9E2/0x67EA04: those
need cItem.m_pItem non-NULL, and a stubbed callee's class-typed out-param
(CScreenStoreItem&) gets no fill from the fixture.
"""
import world

CASE = world.case(0x67E890, 388, 'CScreenStore', 'CScreenStore::UpdateRequesterPanel',
                  field_mapped=True, real=['CScreenStore::GetGroupItem'])

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x14)': 0}},
    'button-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x14).GetControl(0x0)': 0}},
    'edit-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x14).GetControl(0x6)': 0}},
    'group-item-real': {'seed': 0, 'set': {
        'this.m_lGroupItems.count': 1,
        'this.m_lGroupItems.n0.data': '&gi:CScreenStoreItem',
        'gi.m_pItem': 0x2000000,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
