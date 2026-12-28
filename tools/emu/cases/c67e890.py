"""0x67E890 CScreenStore::UpdateRequesterPanel, in a made-up world (tools/emu/world.py).

10 sets; they reach 26 of the 29 basic blocks of the original.
The three pinned-NULL sets reach the panel/button/edit assertions at 0x67E924,
0x67E94A, 0x67E971 (their fall-throughs 0x67E939/0x67E95F/0x67E986 are dead
tails after the noreturn assert). 'group-icon' reaches the CItem::GetItemIcon
trio at 0x67E9D8/0x67E9E2/0x67EA04: it pins field_14E6=0 so the real
GetGroupItem runs, field_14E2=0 so index 0 hits the planted m_lGroupItems
entry, and gives gi.m_pItem a real planted CItem (default-constructed, so
cResRef == "" and GetItemIcon takes its early-out). 'neg-min' decides the
min at 0x67E98F: the exe compares with jb (unsigned) and ours keeps both
sides DWORD in the min macro, so field_14DE=0x80000000 with m_nMaxCount=1
must yield "1" on BOTH sides (a signed ours would keep 0x80000000 and
sprintf would smash szCount[4] with "-2147483648").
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
    'group-icon': {'seed': 0, 'set': {
        'this.field_14E6': 0,
        'this.field_14E2': 0,
        'this.m_lGroupItems.count': 1,
        'this.m_lGroupItems.n0.data': '&gi:CScreenStoreItem',
        'gi.m_pItem': '&ci:CItem',
    }},
    'neg-min': {'seed': 0, 'set': {
        'this.field_14E6': 0,
        'this.field_14E2': 0,
        'this.m_lGroupItems.count': 1,
        'this.m_lGroupItems.n0.data': '&gi:CScreenStoreItem',
        'gi.m_nMaxCount': 1,
        'this.field_14DE': 0x80000000,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
