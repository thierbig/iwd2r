"""0x848F48 CMessageStoreRemoveItem::GetCommType(this) -- BROADCAST_FORCED_OTHERS (5).

Row address is the class's VTABLE SLOT (0x848F48 holds 0x4536E0; the
0x84xxxx page is vtables -- the sibling GetMsgSubType rows' callers are
0x84Dxxx 'not in a function' slots).  The slot target is the VC6-folded
BROADCAST_FORCED_OTHERS body shared by every such message class
(`mov ax, ds:0x848210; ret`; .rdata SHORT there reads 5), already cased as
c4536e0 (CMessageStoreMarkup::GetCommType).  This case runs the same exe
body at 0x4536E0 against OUR CMessageStoreRemoveItem copy (which returns
BROADCAST_FORCED_OTHERS, CMessage.cpp 25065); 'exe': 0x4536E0 drives the
run while the c848f48 filename pins the evidence row.  returns 'u16'
pins the SHORT; one set.
"""

CASE = {
    'name': 'CMessageStoreRemoveItem::GetCommType',
    'short': 'CMessageStoreRemoveItem::GetCommType',
    'exe': 0x4536E0,
    'ours': '?GetCommType@CMessageStoreRemoveItem@@UAEFXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}
