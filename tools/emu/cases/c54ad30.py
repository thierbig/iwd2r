"""0x54AD30 CSpell::GetDescription().

exe: CResRef(this+8)=="" compare through 0x78abb0; equal ->
the epilogue mov esi,[esp+4] / mov eax,esi returns the prologue `push ecx` local slot, which is never stored -- VC6 uninitialized local reading the caller's entry ECX == `this` (deterministic equivalent fixed in commit 3825d1030).  pRes==NULL -> the epilogue mov esi,[esp+4] / mov eax,esi returns the prologue `push ecx` local slot, which is never stored -- VC6 uninitialized local reading the caller's entry ECX == `this` (deterministic equivalent fixed in commit 3825d1030).  Demand 0x401A30 / Release 0x401BA0 are
stubbed plain, so the post-Demand pRes re-check assert arm is UNDRIVEN
(the stub cannot null [this+4]; exe asserts and returns 0 there, ours 0 too).
Success arm reads genericDescription at [m_pHeader+0x50] (DWORD).

this_class None: CSpell.h has no /* 0xNN */ offset comments and a
CResHelper<CResSpell> template base, so the exe PDB has no CSpell
layout; this is planted by hand and ours-side offsets are asserted
live from the build PDB (LIVE OURS OFFSETS).  Exe-side offsets are
pinned from the exe (bLoading 0x0 / pRes 0x4 / cResRef 0x8;
m_pHeader 0x58 / m_bParsed 0x5C -- equal to src/CResSpell.h
comments).
"""

import struct

CASE = {
    'name': 'CSpell::GetDescription',
    'short': 'CSpell::GetDescription',
    'exe': 0x54AD30,
    'ours': 'CSpell::GetDescription',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {'demand_orig': 0x401A30,
              'demand_ours': ('map', '?Demand@CResSpell@@QAEPAXXZ'),
              'release_orig': 0x401BA0,
              'release_ours': ('map', '?Release@CResSpell@@QAEHXZ')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        import layout
        co = layout.our_offsets(ctx['pdb'], 'CSpell')
        ro = layout.our_offsets(ctx['pdb'], 'CResSpell')
        assert co['bLoading'] == (0x0, 4) and co['pRes'] == (0x4, 4) \
            and co['cResRef'] == (0x8, 8)
        assert (ro['m_pAbilities'], ro['m_pEffects'], ro['m_pHeader'],
                ro['m_bParsed']) == ((0x50, 4), (0x54, 4), (0x58, 4),
                                     (0x5C, 4))

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    res = blk_alloc(0x60)
    hdr = blk_alloc(0x74)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])

    # CSpell: bLoading 0x0, pRes 0x4, cResRef[8] 0x8
    m.set_this(0, struct.pack('<II8s', 0, res if inp['pres'] else 0,
                              inp['resref']))
    # CResSpell: m_pHeader 0x58 -> hdr block, m_bParsed 0x5C = 1
    m.set_this(res - this + 0x58, struct.pack('<I', hdr))
    m.set_this(res - this + 0x5C, struct.pack('<I', 1))
    # SPELL_HEADER: genericDescription at 0x50
    m.set_this(hdr - this + 0x50, struct.pack('<I', inp['val']))

    for nm, key in (('CResSpell::Demand', 'demand'),
                    ('CResSpell::Release', 'release')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    # empty cResRef: early arm, header never read
    'empty-resref': dict(resref=bytes(8), pres=1, val=0x12345678),
    # pRes NULL with nonempty resref: same early arm, header stays unread
    'pnull-this': dict(resref=b'SPWI101\0', pres=0, val=0x12345678),
    # Demand + read + Release arms; zero and max edges
    'read': dict(resref=b'SPWI101\0', pres=1, val=0xBEEFCAFE),
    'read-zero': dict(resref=b'SPWI101\0', pres=1, val=0),
    'read-max': dict(resref=b'SPWI1019', pres=1, val=0xFFFFFFFF),
}
