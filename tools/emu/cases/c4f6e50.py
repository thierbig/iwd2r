"""0x4F6E50 CMessageStoreMarkup::CMessageStoreMarkup(store, buy, sell, add, caller, target).

Field-store ctor (exe 0x4F6E50): [esi+8] = arg6 (caller), [esi+4] = arg7
(target), CResRef default-ctor 0x78A960 on m_store [+0xC] then operator=
0x78AC30, +0x14 = nBuyMarkUp, +0x18 = nSellMarkDown, +0x1C =
nAdditionalMarkDown, final vtable 0x84D440, ret 0x1C.

ABI note: ret 0x1C = 7 stack dwords, so the exe passes the store CResRef
BY VALUE (its 8 name bytes occupy arg slots 1-2), while ours declares
`const CResRef& store` (6 stack dwords). The bodies are identical 8-byte
copies; only the caller-side plumbing differs.

Arg-state note: state_diff requires IDENTICAL arg-name sets on both
sides, and the two ABIs put the parameters at different slot positions
(exe: slot1=name_lo slot2=name_hi slot3=buy...; ours: slot1=&blob
slot2=buy...). So the shared names are laid out per side around the
shift: exe pushes store(8B val, reads first dword = name_lo),
storeHi(4B val = name_hi), buy, sell, add, caller, target -- 7 slots.
Ours pushes store(8B ref, slot1 = the blob address, blob = the full
name), buy, sell, add, caller, target, storeHi -- the trailing storeHi
sits in slot 7, which ours never reads (`ret 0x18` pops 6), leaving esp
+4 at stop; nothing after the run reads esp, so the drift is benign.
Both sides end with identical block content: store = 8 name bytes,
storeHi = name[4:8], and the five ints.

The CResRef helper chain runs REAL on both sides (the c5140d0 idiom),
no stubs; comparison surface is the this region (ids + 8 name bytes at
+0xC + the three markups) plus the vptr_norm'd double vtable store.
"""

import struct

CASE = {
    'name': 'CMessageStoreMarkup::CMessageStoreMarkup',
    'short': 'CMessageStoreMarkup-ctor',
    'exe': 0x4F6E50,
    'ours': 'CMessageStoreMarkup::CMessageStoreMarkup',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreMarkup',
    'this_size': 0x20,
    'members': ('m_store', 'm_nBuyMarkUp', 'm_nSellMarkDown',
                'm_nAdditionalMarkDown'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x20)
    name8 = inp['name'].encode('ascii').ljust(8, b'\0')[:8]
    if side == 'orig':
        # exe ABI: CResRef by value -- name bytes occupy slots 1-2
        sblk = blk_alloc(8)
        hiblk = blk_alloc(4)
        rest = [blk_alloc(4) for _ in range(5)]
        m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                    [('store', sblk, 8, 'val'), ('storeHi', hiblk, 4, 'val')]
                    + [(n, b, 4, 'val') for n, b in
                       zip(('buy', 'sell', 'add', 'caller', 'target'), rest)])
    else:
        # ours ABI: const CResRef& -- slot 1 carries the blob address;
        # the unused storeHi dword parks in slot 7 (see docstring)
        sblk = blk_alloc(8)
        hiblk = blk_alloc(4)
        rest = [blk_alloc(4) for _ in range(5)]
        m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                    [('store', sblk, 8, 'ref')]
                    + [(n, b, 4, 'val') for n, b in
                       zip(('buy', 'sell', 'add', 'caller', 'target'), rest)]
                    + [('storeHi', hiblk, 4, 'val')])
    m.set_arg('store', 0, name8)
    m.set_arg('storeHi', 0, name8[4:])
    for n in ('buy', 'sell', 'add', 'caller', 'target'):
        m.set_arg(n, 0, struct.pack('<i', inp[n]))
    return m


SETS = {
    # ordinary 8-char resref, positive markups
    'set1-normal': dict(name='AR1000', buy=110, sell=50, add=5,
                        caller=1001, target=1002),
    # empty name, zero markups
    'set2-empty': dict(name='', buy=0, sell=0, add=0, caller=0, target=0),
    # full-width name, negative markups
    'set3-negative': dict(name='MWITEMS', buy=-1, sell=-2, add=-3,
                          caller=-1, target=-4),
    # 1-char name, extreme markups
    'set4-extremes': dict(name='X', buy=0x7FFFFFFF, sell=-0x80000000,
                          add=0x7FFFFFFF, caller=-0x80000000,
                          target=0x7FFFFFFF),
}
