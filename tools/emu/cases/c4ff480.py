"""0x4FF480 CMessageEnterStoreMode::Run -- m_pEngineWorld->StartStore.

exe (disasm): `mov eax,[ecx+0x88] / mov edx,[ecx+0x84]` load the 8-byte
CResRef member (0x84..0x8B) as two dwords, push FALSE (arg4), push the
resref high dword (0x4ff48e) then low dword (0x4ff492) -- CResRef
passed BY VALUE in two stack slots -- then `lea eax,[ecx+0x48]`
(&m_cAICustomer) and `add ecx,0xc` (&m_cAIProprietor) pushed last:
StartStore(&m_cAIProprietor, &m_cAICustomer, resref_lo, resref_hi,
FALSE) as a thiscall on `[[0x8CF6DC]+0x1C88]` (g_pBaldurChitin ->
m_pEngineWorld) at 0x6913C0, ret (cdecl-clean).

ours' Run body is the same four-arg call; ours' StartStore signature
`?StartStore@CScreenWorld@@QAEXABVCAIObjectType@@0VCResRef@@E@Z`
(matches the exe ABI: CAIObjectType by reference, CResRef BY VALUE,
BOOLEAN).  Ours' source carries `// FIXME: cResStore should be
reference.` (src/CMessage.cpp:14678, src/CScreenWorld.cpp:4106) -- a
source-level API-design note only; the exe's own binary ABI pushes the
resref by value in two dwords (0x4ff48e/0x4ff492), identical to ours.
DELIBERATE NOTE kept; nothing is shaped around it -- the ABI compare
below is exact (arg2/arg3 are the raw resref dwords, so a by-reference
pass on either side would show as pointer-vs-immediate DIFF).

Fixture: StartStore stubbed (exe image 0x6913C0 vs ours' map symbol)
with raw arg compare; members preseeded with distinct patterns so an
arg-order or lo/hi-word swap would be visible in the recorded args
(m_cAIProprietor at +0xC vs m_cAICustomer at +0x48, resref halves
0x55667788 / 0x11223344); the receiver is the engine pointer planted
identically on both sides ([chitin + m_pEngineWorld] = engine -- exe
0x1C88, ours live from the PDB, c4f9590 seam precedent).  Args are
never dereferenced by the stub, so pattern contents are cosmetic.
CAIObjectType is 0x3C bytes (static_assert CAIObjectType.h:485),
CResRef 8 (RESREF_SIZE, ChDataTypes.h:6), this_size 0x8C.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageEnterStoreMode::Run',
    'short': 'm_pEngineWorld->StartStore(&proprietor, &customer, '
             'cResStore by value, FALSE)',
    'exe': 0x4FF480,
    'ours': 'CMessageEnterStoreMode::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageEnterStoreMode',
    'this_size': 0x8C,
    'members': ('m_cAIProprietor', 'm_cAICustomer', 'm_cResStore'),
    'field_mapped': True,
    'extra': {
        'ss_orig': 0x6913C0,
        'ss_ours': ('map', '?StartStore@CScreenWorld@@QAEXABVCAIObject'
                    'Type@@0VCResRef@@E@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'returns': 'void',
    'sets': ['plain', 'extreme-members', 'zero-members'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x8C)
    pobj = blk_alloc(0x1D00)            # chitin block (covers 0x1C88 + 4)
    engine = blk_alloc(0x10)            # fictive CScreenWorld (receiver)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    off = ctx['off'][side]

    EXE_EW_IN_CHITIN = 0x1C88           # CBaldurChitin m_pEngineWorld
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ew_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                        ['m_pEngineWorld'][0])
    else:
        ew_in_chitin = EXE_EW_IN_CHITIN

    # Message blob: m_cAIProprietor (+0xC, 0x3C bytes) and m_cAICustomer
    # (+0x48, 0x3C bytes) get distinct nonzero fills so a swapped
    # reference would be visible; m_cResStore (+0x84, 8 bytes) gets
    # distinct halves so a lo/hi dword swap would be visible.
    m.set_this(off['m_cAIProprietor'], bytes([inp['prop']] * 0x3C))
    m.set_this(off['m_cAICustomer'], bytes([inp['cust']] * 0x3C))
    m.set_this(off['m_cResStore'], struct.pack('<Q', inp['resref']))

    # Chitin seam: [chitin cell] = pobj; m_pEngineWorld -> the same
    # engine pointer on both sides (plain pointer receiver -- no pad
    # needed, unlike c4fe2e0's embedded CScreenWorld member).
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', pobj))
    m.uc.mem_write(pobj + ew_in_chitin, struct.pack('<I', engine))

    # CScreenWorld::StartStore(const CAIObjectType&, const
    # CAIObjectType&, CResRef, BOOLEAN) -- 5 stack args (the two
    # refs, the resref as two dwords, the flag); all raw compare.
    # Call count 1x is the reach observable; ret unused (void).
    m.add_stub({'name': 'CScreenWorld::StartStore', 'kind': 'code',
                'addr': addrs['ss_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 20, 'default': {'ret': 0}})

    return m


W = dict(prop=0x11, cust=0x22, resref=0x1122334455667788)

SETS = {
    # Plain call: StartStore(this+0xC, this+0x48, 0x55667788,
    # 0x11223344, FALSE) exactly once, receiver engine.
    'plain': dict(W),
    # Extreme widths: resref 0xFFFFFFFFFFFFFFFF, member fills 0xFF /
    # 0xEE -- raw dword compare across both resref slots.
    'extreme-members': dict(W, prop=0xFF, cust=0xEE,
                            resref=0xFFFFFFFFFFFFFFFF),
    # Degenerate all-zero members: pointers still distinguish the two
    # reference args (this+0xC vs this+0x48).
    'zero-members': dict(W, prop=0x00, cust=0x00, resref=0),
}
