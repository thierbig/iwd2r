"""0x54A430 CSpell::GetIcon(BYTE* resRef).

exe: CResRef(this+8)=="" compare through 0x78abb0; equal -> 0x54a447
`xor eax,eax` (FALSE).  pRes==NULL -> 0x54a455 `je 0x54a490`, the
shared epilogue `mov eax,1` (TRUE).  Demand 0x401A30 / Release
0x401BA0 are stubbed plain, so the post-Demand pRes re-check arm
(0x54a463, FALSE) is UNDRIVEN (the stub cannot null [this+4]).
Success arm 0x54a46a-0x54a483: eax = m_pHeader + 0x3a (itemIcon
RESREF[8]); CResRef ctor 0x78a9d0 into the sub-esp,8 local, then
CResRef::GetResRef 0x78aeb0 with the caller's out pointer -- both run
REAL on both sides (no code stubs), so the icon copy into the out
block is a genuine differential; finally Release, `mov eax,1` (TRUE).
One ours-only IAT stub: an all-zero icon makes MakeUpper 0x78AD90's
empty-tail arm call CRT memset through __imp_memset (the exe's VC6
memset is in-image), so ours' slot is stubbed 'fill' to mirror the
bytes (same shape as c42e1b0).

The out pointer arrives as one stack arg via a 12-byte 'ref'
arg_block (12 > RESREF 8+1 so trailing bytes must stay zero -- an
OOB write on either side shows as a write-sequence DIFF).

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
    'name': 'CSpell::GetIcon',
    'short': 'CSpell::GetIcon',
    'exe': 0x54A430,
    'ours': 'CSpell::GetIcon',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {'demand_orig': 0x401A30,
              'demand_ours': ('map', '?Demand@CResSpell@@QAEPAXXZ'),
              'release_orig': 0x401BA0,
              'release_ours': ('map', '?Release@CResSpell@@QAEHXZ'),
              'msetiat_ours': ('import', 'memset')},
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
    out = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.arg_blocks = [('resRef', out, 12, 'ref')]

    # CSpell: bLoading 0x0, pRes 0x4, cResRef[8] 0x8
    m.set_this(0, struct.pack('<II8s', 0, res if inp['pres'] else 0,
                              inp['resref']))
    # CResSpell: m_pHeader 0x58 -> hdr block, m_bParsed 0x5C = 1
    m.set_this(res - this + 0x58, struct.pack('<I', hdr))
    m.set_this(res - this + 0x5C, struct.pack('<I', 1))
    # SPELL_HEADER: itemIcon RESREF[8] at 0x3a
    m.set_this(hdr - this + 0x3A, inp['icon'])

    for nm, key in (('CResSpell::Demand', 'demand'),
                    ('CResSpell::Release', 'release')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        # exe 0x78AD90 MakeUpper's empty-tail arm is a real CRT memset call
        # on ours (VC6's own memset is in-image), reached only when the
        # icon's first NUL sits before offset 7 -- stub the slot 'fill' so
        # the mirrored bytes land in the write sequence like the exe's.
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['msetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


SETS = {
    # empty cResRef: FALSE, out block must stay zeroed
    'empty-resref': dict(resref=bytes(8), pres=1, icon=b'SPWI101\0'),
    # pRes NULL: TRUE, out block must stay zeroed
    'pnull-this': dict(resref=b'SPWI101\0', pres=0, icon=b'SPWI101\0'),
    # success arm copies the icon through the real CResRef pair
    'read': dict(resref=b'SPWI101\0', pres=1, icon=b'CBSWORD1'),
    # all-zero icon: empty CResRef copy (both sides must write the same)
    'read-empty-icon': dict(resref=b'SPWI101\0', pres=1, icon=bytes(8)),
    # 8 chars with no NUL terminator exercises the full RESREF width
    'read-max': dict(resref=b'SPWI1019', pres=1, icon=b'ICBAMULE'),
}
