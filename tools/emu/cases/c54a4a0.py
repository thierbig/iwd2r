"""0x54A4A0 CSpell::GetAbility(LONG abilityNum).

exe: CResRef(this+8)=="" compare through 0x78abb0; on entry `xor
edi,edi` so the result register starts NULL.  Empty cResRef or
pRes==NULL fall straight to `mov eax,edi` -> NULL.  Demand 0x401A30 /
Release 0x401BA0 are stubbed plain, so the post-Demand pRes re-check
assert arm (__LINE__ 265) is UNDRIVEN (the stub cannot null
[this+4]; exe asserts and returns NULL there, ours asserts NULL
too).  Success arm delegates to CResSpell::GetAbility 0x401A70
(thiscall, one stack arg) -- stubbed per side, default ret = a
planted ability block address; result returned in EAX.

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
    'name': 'CSpell::GetAbility',
    'short': 'CSpell::GetAbility',
    'exe': 0x54A4A0,
    'ours': 'CSpell::GetAbility',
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
              'ability_orig': 0x401A70,
              'ability_ours': ('map',
                               '?GetAbility@CResSpell@@QAEPAUSpell_ability_st@@H@Z')},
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
    ability = blk_alloc(0x98)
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
    # Success arm delegates; the stub returns the planted ability block.
    m.add_stub({'name': 'CResSpell::GetAbility', 'kind': 'code',
                'addr': addrs['ability_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': ability}})
    return m


SETS = {
    # empty cResRef: NULL, header never read
    'empty-resref': dict(resref=bytes(8), pres=1, num=0),
    # pRes NULL: NULL, header stays unread
    'pnull-this': dict(resref=b'SPWI101\0', pres=0, num=0),
    # Demand + delegated read + Release arms
    'read': dict(resref=b'SPWI101\0', pres=1, num=0),
    'read-neg': dict(resref=b'SPWI101\0', pres=1, num=-1),
    'read-big': dict(resref=b'SPWI1019', pres=1, num=5),
}
