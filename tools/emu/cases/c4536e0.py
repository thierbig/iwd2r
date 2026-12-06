"""0x4536E0 CMessageStoreMarkup::GetCommType(this) -- BROADCAST_FORCED_OTHERS.

Evidence docs/evidence/4536E0.md: the exe folds every BROADCAST_FORCED_
OTHERS GetCommType into one body (`mov ax,ds:0x848210; ret`, objdump
0x4536e0: 66 a1 10 82 84 00 / c3); the SHORT table at 0x848208 reads
[1, 2, 3, 4, 5, 0xFFFF], so 0x848210 holds 5 = CMessage::
BROADCAST_FORCED_OTHERS.  CMessageStoreMarkup (Task 83f's broadcast,
0x5C9C90) points its vtable slot there like the other 15 // 0x4536E0
copies in src/CMessage.cpp.  Fixed this batch: the StoreMarkup copy
returned BROADCAST_FORCED (4) -- every sibling returned 5 and the exe
byte at 0x848210 is 5.  returns 'u16' pins the SHORT; one set.
"""

CASE = {
    'name': 'CMessageStoreMarkup::GetCommType',
    'short': 'CMessageStoreMarkup::GetCommType',
    'exe': 0x4536E0,
    'ours': '?GetCommType@CMessageStoreMarkup@@UAEFXZ',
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
