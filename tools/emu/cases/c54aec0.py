"""0x54AEC0 CSpell::GetCastingEffectNo().

exe: CResRef(this+8)=="" compare through 0x78abb0; equal -> 0x54aed6
`pop edi / xor ax,ax` (returns 0).  pRes==NULL -> 0x54af25
`mov edi,[esp+8] / mov ax,di`: the prologue `push ecx` slot is never
stored, so the return is the caller's entry ECX == `this` -- VC6
uninitialized local (deterministic equivalent fixed in commit
10be220be).  Demand 0x401A30 / Release 0x401BA0 are stubbed plain, so
the post-Demand pRes re-check assert arm (0x3ac) is UNDRIVEN (the
stub cannot null [this+4]; exe asserts and returns 0 there, ours 0
too).  Success arm 0x54aee9 `mov ecx,[esi+4] / call 0x4016d0` --
CResSpell::GetCastingEffectNo(pRes), thiscall with no stack args on
both sides -- stubbed per side, default ret = the planted count;
result narrowed through AX.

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
    'name': 'CSpell::GetCastingEffectNo',
    'short': 'CSpell::GetCastingEffectNo',
    'exe': 0x54AEC0,
    'ours': 'CSpell::GetCastingEffectNo',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'extra': {'demand_orig': 0x401A30,
              'demand_ours': ('map', '?Demand@CResSpell@@QAEPAXXZ'),
              'release_orig': 0x401BA0,
              'release_ours': ('map', '?Release@CResSpell@@QAEHXZ'),
              'resgce_orig': 0x4016D0,
              'resgce_ours': ('map', '?GetCastingEffectNo@CResSpell@@QAEHXZ')},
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

    for nm, key in (('CResSpell::Demand', 'demand'),
                    ('CResSpell::Release', 'release')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # The success arm delegates the read; stub returns the planted count.
    m.add_stub({'name': 'CResSpell::GetCastingEffectNo', 'kind': 'code',
                'addr': addrs['resgce_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['val']}})
    return m


SETS = {
    # empty cResRef: early arm returns 0, header never read
    'empty-resref': dict(resref=bytes(8), pres=1, val=0x1234),
    # pRes NULL: (u16)this artifact, header stays unread
    'pnull-this': dict(resref=b'SPWI101\0', pres=0, val=0x1234),
    # Demand + delegated read + Release arms; zero and max edges
    'read': dict(resref=b'SPWI101\0', pres=1, val=0xBEEF),
    'read-zero': dict(resref=b'SPWI101\0', pres=1, val=0),
    'read-max': dict(resref=b'SPWI1019', pres=1, val=0xFFFF),
}
