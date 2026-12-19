"""0x54AE00 CSpell::GetCastingEffect(int nEffect).

exe 0x54AE00-0x54AEB4: operator==("") via 0x78abb0 (real, not stubbed);
empty or pRes==NULL -> 0x54AEB0 `mov eax,edi` with edi=xor'ed up front
(returns NULL).  Demand 0x401A30 stubbed plain, so the post-Demand
pRes re-check assert arm (0x54AE35 block, __LINE__ 0x37a=890, then
0x54AE4E returns NULL) is UNDRIVEN -- fixed in commit 3aabeb63e.
Bounds check 0x54AE57 `call 0x4016d0` = CResSpell::GetCastingEffectNo
(thiscall, no stack args) vs nEffect, `jl` -> decode path; else
Release 0x401BA0 and return NULL.

Decode path stack solve (getter dump): exe over-pushes before
0x401B60 (edx=&source, -1, lea &target, nEffect) but 0x401B60 pops 4
-- thiscall 1 stack arg, same shape as ours `pRes->GetCastingEffect(
nEffect)`; then `push eax / call 0x48C800` with 0x48C800 popping 0
(cdecl, 1 stack arg = the Item_effect_st*), and one `add esp,0x10`
cleans the leftovers.  Ours' CGameEffect::DecodeEffect static takes
3 stack args (mangled SAPAV1@PAUItem_effect_st@@ABVCPoint@@H1@Z), so
the DecodeEffect stub is per-side (exe cdecl 1 arg pop 0 / ours cdecl
3 args pop 12); records match by name so the signature asymmetry is
hidden, and both stubs return planted block addresses so the compare
stays on call ORDER + return + Release.

this_class None: same hand-planted CSpell layout as c54aec0.py
(bLoading 0x0 / pRes 0x4 / cResRef 0x8 exe-side pinned; ours asserted
live from the build PDB -- LIVE OURS OFFSETS).
"""

import struct

CASE = {
    'name': 'CSpell::GetCastingEffect',
    'short': 'CSpell::GetCastingEffect',
    'exe': 0x54AE00,
    'ours': 'CSpell::GetCastingEffect',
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
              'resgce_orig': 0x4016D0,
              'resgce_ours': ('map', '?GetCastingEffectNo@CResSpell@@QAEHXZ'),
              'resgceff_orig': 0x401B60,
              'resgceff_ours': ('map',
                                '?GetCastingEffect@CResSpell@@QAEPAUItem_'
                                'effect_st@@H@Z'),
              'decode_orig': 0x48C800,
              'decode_ours': ('map', '?DecodeEffect@CGameEffect@@SAPAV1@'
                                    'PAUItem_effect_st@@ABVCPoint@@H1@Z')},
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
    eff = blk_alloc(0x110)   # Item_effect_st* returned by the GetCastingEffect stub
    gef = blk_alloc(0x30)    # CGameEffect* returned by the DecodeEffect stub
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    # int nEffect by value: 'val' mode reads the dword FROM the block.
    nblk = blk_alloc(4)
    m.set_this(nblk - this, struct.pack('<I', inp['n']))
    m.arg_blocks = [('nEffect', nblk, 4, 'val')]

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
    # Bounds-check count; default ret = the planted count.
    m.add_stub({'name': 'CResSpell::GetCastingEffectNo', 'kind': 'code',
                'addr': addrs['resgce_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['val']}})
    m.add_stub({'name': 'CResSpell::GetCastingEffect', 'kind': 'code',
                'addr': addrs['resgceff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': eff}})
    # DecodeEffect: exe 0x48C800 is cdecl (ret, pop 0) reading FOUR stack
    # args -- [esp+4]=eff plus the caller's leftover pushes (&local1, -1,
    # &local2) that sit directly above it (the over-push exists to feed
    # them); ours is the 3-stack-arg static (eff, &source, -1, &target),
    # caller-cleans.  All four args recorded per side: eff = the same
    # blk token, the CPoint refs normalize to 'STACK*', -1 matches.
    m.add_stub({'name': 'CGameEffect::DecodeEffect', 'kind': 'code',
                'addr': addrs['decode_' + side],
                'conv': 'cdecl',
                'nargs': 4,
                'pop': 0 if side == 'orig' else 12,
                'default': {'ret': gef}})
    return m


SETS = {
    # empty cResRef: early arm returns NULL, header never read
    'empty-resref': dict(resref=bytes(8), pres=1, val=2, n=1),
    # pRes NULL: returns NULL, header stays unread
    'pnull-this': dict(resref=b'SPWI101\0', pres=0, val=2, n=1),
    # bounds pass -> GetCastingEffect + DecodeEffect + Release chain
    'read': dict(resref=b'SPWI101\0', pres=1, val=2, n=1),
    'read-first': dict(resref=b'SPWI101\0', pres=1, val=1, n=0),
    # nEffect == count: `jl` fails -> Release + NULL, DecodeEffect NOT called
    'oob-exact': dict(resref=b'SPWI101\0', pres=1, val=2, n=2),
}
