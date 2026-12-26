"""0x4F6670 CMessageStoreRemoveItem::ctor(store, itemId, a3, a4, a5, caller, target).

Row-10 shape (c4f6540: real CResRef plumbing, no stubs) with a second CResRef
and three trailing scalars.  Exe 0x4F6670 (SEH frame): base-vptr 0x847B40,
caller (param_6) -> +8, target (param_7) -> +4, TWO REAL CResRef::CResRef
0x78A960 default-ctor calls (m_store@0xC, m_itemId@0x14), derived vptr
0x848F44, two REAL by-value CResRef::operator= 0x78AC30 calls (param_1 into
m_store, param_2 into m_itemId -- Ghidra's `local_14` label is the shared
hidden return slot, not the receiver; the receivers are ecx on each call),
then param_3/4/5 -> +0x1C/+0x20/+0x24.  Ours (src/CMessage.cpp:25005) is the
identical memberwise copy; declaration src/CMessage.h:2171 (7 args, same
order), members m_store@0xC / m_itemId@0x14 / field_1C/20/24 -> this_size
0x28, identity map (m_targetId 0x4 / m_sourceId 0x8).

Both images run their own real CResRef code for both copies -- final_state
compares the whole 0x28-byte this block bytewise, so both operator= copies
are fully under test.  m_store/m_itemId stay out of `members` for the row-10
reason (layout.exe_offsets_dir flattens POD leaves only; the byte compare
covers them).  The store and itemId refs are registered 8-byte 'ref' args
planted per set; a3/a4/a5/caller/target are 'val' cells in declaration order
([esp+4]=&store, [esp+8]=&itemId, then five dwords).  vptr_norm on, returns
'ptr' (both hand back `this`).  Expected 'EQUAL(state,layout)'.

Sets: named refs + scalars, all-zero, extreme bytes/ints.
"""

import struct

CASE = {
    'name': 'CMessageStoreRemoveItem::CMessageStoreRemoveItem',
    'short': 'CMsgStoreRemoveItem::ctor',
    'exe': 0x4F6670,
    'ours': 'CMessageStoreRemoveItem::CMessageStoreRemoveItem',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreRemoveItem',
    'this_size': 0x28,
    'members': ('m_targetId', 'm_sourceId', 'field_1C', 'field_20', 'field_24'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x28)
    store = blk_alloc(8)
    item = blk_alloc(8)
    a3 = blk_alloc(4)
    a4 = blk_alloc(4)
    a5 = blk_alloc(4)
    caller = blk_alloc(4)
    target = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28,
                [('store', store, 8, 'ref'), ('itemId', item, 8, 'ref'),
                 ('a3', a3, 4, 'val'), ('a4', a4, 4, 'val'),
                 ('a5', a5, 4, 'val'), ('caller', caller, 4, 'val'),
                 ('target', target, 4, 'val')])
    m.set_arg('a3', 0, struct.pack('<i', inp['a3']))
    m.set_arg('a4', 0, struct.pack('<i', inp['a4']))
    m.set_arg('a5', 0, struct.pack('<i', inp['a5']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    m.uc.mem_write(store, inp['store'])
    m.uc.mem_write(item, inp['item'])
    return m


def _ref(name):
    return name.encode('latin-1')[:8].ljust(8, b'\0')


SETS = {
    'set1-named': dict(store=_ref('AR1000'), item=_ref('ITSW01'),
                       a3=1, a4=2, a5=3, caller=0x222, target=0x333),
    'set2-zero': dict(store=b'\0' * 8, item=b'\0' * 8,
                      a3=0, a4=0, a5=0, caller=0, target=0),
    'set3-extremes': dict(store=bytes([0xFF] * 8), item=bytes([0xEE] * 8),
                          a3=-2147483648, a4=2147483647, a5=-1,
                          caller=-1, target=-2147483648),
}
