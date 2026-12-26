"""0x4f5ca0 CMessageRemoveReplies::CMessageRemoveReplies(entryIndex, marker,
nameColor, name, caller, target) -- ctor.

Evidence docs/evidence/4F5CA0.md + exe disasm: thiscall ret 0x18 (SEH
frame); 0x4f5cc5 base vptr 0x847b40, caller [esp+0x14 post-prologue]
-> [esi+8] (0x4f5ccb), target -> [esi+4] (0x4f5cce) -- the CMessage
base ctor fully inlined; 0x4f5cd1/0x4f5ce2 the CString default ctor
inlined as one own-image pointer store into m_name (this+0xC);
0x4f5cec marker -> [esi+0x14], 0x4f5cf3 entryIndex -> [esi+0x10],
0x4f5d06 derived vptr 0x849040, 0x4f5d06 nameColor -> [esi+0x18];
0x4f5cf6/0x4f5cfa/0x4f5d09 CString::operator=(const CString&) thunk
0x7fcd07, receiver esi+0xC (lea 0x4f5cd7), source = the byval CString
stack slot.  Ours (src/CMessage.cpp:16340,
??0CMessageRemoveReplies@@QAE@JJJABVCString@@JJ@Z) declares the same
param order; the member copy is the REAL ??4CString@@QAEAAV0@ABV0@@Z.

Fixture doctrine (c4f4f90 clone): CString op= is out of scope (MFC
compat) -- stubbed under a shared name on BOTH sides (exe import
thunk 0x7fcd07, ours map), so the source CString sentinel is never
dereferenced and string CONTENT is not compared; what is compared is
that both sides call op= on receiver this+0xC with the same source
pointer, plus the full scalar field state.  vptr_norm zaps the
vtable stores and the exe's own-image empty-CString pointer store
(ours' empty-CString init ends 0 the same way).  Ours' CMessage base
ctor runs REAL (writes target/caller); the exe inlines it -- same
final stores, compiler traffic.  `name` is byval CString on the exe
and const CString& on ours: one 4-byte stack slot each holding a
pointer to the same 4-byte scratch CString image ('ref' arg).
Sets: plain, zero, extreme.
"""

import struct

CASE = {
    'name': 'CMessageRemoveReplies::CMessageRemoveReplies',
    'short': 'RemoveReplies ctor: base + 3 dwords + CString op= (stubbed, vptr_norm)',
    'exe': 0x4f5ca0,
    'ours': 'CMessageRemoveReplies::CMessageRemoveReplies',
    'convention': 'thiscall',
    'this_class': 'CMessageRemoveReplies',
    'this_size': 0x1C,           # CMessage 0xC + CString 4 + 3 dwords
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # vtables + exe own-image empty-CString store
    'returns': 'void',
    'extra': {
        'opcs_orig': 0x7FCD07,   # exe MFC operator=(const CString&) thunk
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cells = {}
    args = []
    for nm in ('entryIndex', 'marker', 'nameColor', 'name', 'caller', 'target'):
        b = blk_alloc(4)
        cells[nm] = b
        args.append((nm, b, 4, 'ref' if nm == 'name' else 'val'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)
    for nm in ('entryIndex', 'marker', 'nameColor', 'caller', 'target'):
        m.uc.mem_write(cells[nm], struct.pack('<I', inp[nm] & 0xFFFFFFFF))
    # source CString image: 4-byte object whose data pointer is a
    # sentinel -- op= is stubbed on both sides and never dereferences.
    m.uc.mem_write(cells['name'], struct.pack('<I', inp['name'] & 0xFFFFFFFF))
    m.add_stub({'name': 'CString::op=CString',
                'addr': addrs['opcs_orig'] if side == 'orig' else addrs['opcs_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m


SETS = {
    # nameColor's numeric value must stay below 0x400000 (below both image
    # bases): vptr_norm zaps any dword that lands inside either image
    # ([0x400000, base+span), ours' span is the larger), so an RGB value like
    # 0x00FF8040/0x00C0FFEE reads as a VA on the ours side and gets
    # normalized to 0 there only -- a fixture artifact, not a difference.
    'set1-plain': dict(entryIndex=5, marker=0x42, nameColor=0x00123456,
                       name=0x11111111, caller=0x13579BDF, target=0x2468ACE0),
    'set2-zero': dict(entryIndex=0, marker=0, nameColor=0,
                      name=0, caller=0, target=0),
    'set3-extreme': dict(entryIndex=-1, marker=0x7FFFFFFF, nameColor=0xFFFFFFFF,
                         name=0x22222222, caller=0xFFFFFFFF, target=0x80000000),
}
