"""0x4F65C0 CMessageStoreAddItem::ctor(store, item, caller, target).

Row-10 shape (c4f6540: real CResRef plumbing, no stubs) plus an inline
20-byte struct copy.  Exe 0x4F65C0 (SEH frame): base-vptr 0x847B40,
caller -> +8, target -> +4, REAL CResRef::CResRef 0x78A960 into the
member (ecx = this+0xC), derived vptr 0x84D2F0, REAL by-value
CResRef::operator= 0x78AC30 (hidden retslot arg0, source arg1, `ret 8`
-- same ABI as ours, src/CResRef.h:24), then a 5-iteration dword copy
of `item` into this+0x14..+0x24 (VC6's inline of
`memcpy(&m_item, &item, sizeof(CCreatureFileItem))`, zero dwords first
then copy -- the zeroing is fully overwritten by the copy, so final
state matches ours' plain memcpy).  Ours (src/CMessage.cpp:24845):
`m_store = store; memcpy(&m_item, &item, sizeof(CCreatureFileItem));`.

sizeof(CCreatureFileItem) = RESREF 8 + WORD m_wear 2 + WORD
m_usageCount[3] 6 + DWORD m_dynamicFlags 4 = 0x14 (src/FileFormat.h:647)
-- exactly the exe's 5 dwords, so the copies are width-identical.
Class: base 0xC + m_store@0xC (8) + m_item@0x14 -> this_size 0x28,
identity field map (m_targetId 0x4 / m_sourceId 0x8 / m_store 0xC /
m_item 0x14, offsets from src/CMessage.h:2166).

Both images run their own real CResRef code -- final_state compares the
m_store bytes they produce; a divergent copy surfaces as a state DIFF.
The store ref (8 bytes) and item struct (0x14 bytes) are registered
'ref' args planted per set (same fixture addresses both sides); caller
and target are 'val' cells.  Arg order is the declaration order
(src/CMessage.h:2157): (store, item, caller, target).  vptr_norm on,
returns 'ptr' (both hand back `this`).  Write-order drift (exe derived
vptr after the operator= call, ours before the body) is codegen drift
only: c4f6b60/c4f6bc0 precedent expects 'EQUAL(state,layout)'.

Sets: named store + typical item, all-zero, extreme bytes.
"""

import struct

CASE = {
    'name': 'CMessageStoreAddItem::CMessageStoreAddItem',
    'short': 'CMsgStoreAddItem::ctor',
    'exe': 0x4F65C0,
    'ours': 'CMessageStoreAddItem::CMessageStoreAddItem',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreAddItem',
    'this_size': 0x28,
    # m_store / m_item absent from `members` for the same reason as row 10
    # (c4f6540): layout.exe_offsets_dir only flattens POD leaf members; the
    # whole 0x28-byte this block is compared bytewise in final_state, so
    # the operator= copy AND the 20-byte item copy are fully under test.
    'members': ('m_targetId', 'm_sourceId'),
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
    item = blk_alloc(0x14)
    caller = blk_alloc(4)
    target = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28,
                [('store', store, 8, 'ref'), ('item', item, 0x14, 'ref'),
                 ('caller', caller, 4, 'val'), ('target', target, 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    m.uc.mem_write(store, inp['ref'])
    m.uc.mem_write(item, inp['item'])
    return m


def _ref(name):
    return name.encode('latin-1')[:8].ljust(8, b'\0')


_ITEM_TYPICAL = (b'BOW02'.ljust(8, b'\0')
                 + struct.pack('<HHHHI', 12, 1, 2, 3, 0x80000007))

SETS = {
    'set1-typical': dict(ref=_ref('AR1000'), item=_ITEM_TYPICAL,
                         caller=0x222, target=0x333),
    'set2-zero': dict(ref=b'\0' * 8, item=b'\0' * 0x14,
                      caller=0, target=0),
    'set3-extremes': dict(ref=bytes([0xFF] * 8), item=b'\xff' * 0x14,
                          caller=-1, target=-2147483648),
}
