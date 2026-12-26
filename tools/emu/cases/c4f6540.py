"""0x4F6540 CMessageStoreRelease::ctor(const CResRef& store, caller, target).

Field-store ctor whose CResRef plumbing runs FOR REAL on both sides --
no stubs at all.  Exe 0x4F6540 (SEH frame): base-vptr 0x847B40, caller
-> +8, target -> +4, then `lea edi,[esi+0xC]` and a REAL call to
CResRef::CResRef 0x78A960 (two zero dwords into the member), derived
vptr 0x848F28, and a REAL call to CResRef::operator= 0x78AC30 with
ecx=&m_store.  That operator= returns CResRef BY VALUE (hidden retslot
at [esp+4] -- a dead stack local -- plus the source ref at [esp+8],
`ret 8`); it copies the 8 source bytes into ecx (this) and into the
retslot.  Ours (src/CMessage.cpp:26056) runs the real CMessage base
ctor and then `m_store = store;` -- and our CResRef::operator= is the
same by-value ABI (src/CResRef.h:24: `CResRef operator=(const
CResRef&)`), so both images run their own real CResRef code and
final_state compares the m_store bytes they produce.  If ours' copy
diverges (extra/missing bytes, wrong source), that surfaces as a state
DIFF -- the comparison covers the actual copy, not a stubbed
imitation of it.

The source CResRef is a registered 8-byte 'ref' arg (same fixture
address both sides, planted with the set's resref bytes); caller and
target are 4-byte 'val' cells.  Class layout: CMessage base 0xC +
CResRef m_store at +0xC (exe's lea confirms the offset) -> this_size
0x14, identity field map (m_targetId 0x4 / m_sourceId 0x8 / m_store
0xC).  The two write-order drifts (exe writes the derived vptr AFTER
the operator= call, ours before the body; exe base-vptr store is
overwritten by 0x848F28) are codegen drift, not behavioral: the
c4f6b60/c4f6bc0 precedent expects 'EQUAL(state,layout)'.  vptr_norm on,
returns 'ptr' (both hand back `this`).

Arg order is the declaration order (src/CMessage.h:2295): (store,
caller, target) so [esp+4]=&store as vanilla expects.  The SEH frame's
fs:[0] writes land in the TIB region, outside the comparison regions.

Sets: named resref, zero ref, extreme bytes.
"""

import struct

CASE = {
    'name': 'CMessageStoreRelease::CMessageStoreRelease',
    'short': 'CMsgStoreRelease::ctor',
    'exe': 0x4F6540,
    'ours': 'CMessageStoreRelease::CMessageStoreRelease',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreRelease',
    'this_size': 0x14,
    # m_store (CResRef@0xC) is intentionally absent: the exe-side header
    # parser (layout.exe_offsets_dir) only flattens POD leaf members, so a
    # struct-typed member can't join the layout map -- but final_state
    # compares the WHOLE this block bytewise (machine.final_state replays
    # writes over the full this_size snapshot), so the operator= copy is
    # still fully under test.  That copy is the point of this case.
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    store = blk_alloc(8)
    caller = blk_alloc(4)
    target = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('store', store, 8, 'ref'), ('caller', caller, 4, 'val'),
                 ('target', target, 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    m.uc.mem_write(store, inp['ref'])
    return m


def _ref(name):
    return name.encode('latin-1')[:8].ljust(8, b'\0')


SETS = {
    'set1-named': dict(ref=_ref('AR1000'), caller=0x222, target=0x333),
    'set2-zero': dict(ref=b'\0' * 8, caller=0, target=0),
    'set3-extremes': dict(ref=bytes([0xFF] * 8), caller=-1,
                          target=-2147483648),
}
