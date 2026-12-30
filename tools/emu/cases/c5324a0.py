"""0x5324A0 CProjectileArrow::CProjectileArrow(this) -- the
palette-range BAM ctor family, Arrow leaf (vtable 0x84E58C, evidence
docs/evidence/5324A0.md; c5319a0.py is the fixture and carries the full
stubbing rationale -- base ctor + SequenceSet stubbed both sides,
SetRange/SetPalette/CString op= compared by content (bam_ctor.py),
master-bitmap chain through
real GetObjectGame/GetMasterBitmap with ours' fake-game seed chosen live
from the build PDB so the real lea pushes the exe's game+0x3672).

Vanilla (exe disasm, evidence docs/evidence/5324A0.md): temp
CResRef("ARARROW") through 0x78A9D0 forwarded by value to the
CProjectileBAM base ctor 0x52AD60; leaf vtable 0x84E58C;
m_animation->SequenceSet(0) 0x7AE290; then THREE master chains (each
`mov eax,[0x8cf6dc]; mov ecx,[eax+0x1c54]; add ecx,0x3672; push ecx`)
feeding m_palette(+0x19A).SetRange(5, 0x1b, master), SetRange(4, 0x17,
master), SetRange(2, 0x2e, master) through 0x7BF7D0;
m_animation->SetPalette(&m_palette) 0x7AE300; flags +0x1BE=1
+0x1C2=0 +0x1C6=0 +0x1D4=0 WORD +0x1D8=0x10; m_fireSoundRef(+0x152)=""
0x78AD40; m_speed WORD +0x70 *5 (`imul ax,ax,5`);
m_callBackProjectile +0x7A = [0x851878]; m_sVisualEffect(+0x17E)=""
0x7FCD57; +0x182 = [0x851878]; eax = this.  Ours (src/CProjectile.cpp
Arrow leaf, listing /tmp/task-89-t3b3/o5324a0.txt, body
0x6B9C20-0x6B9D8F): the same callee set -- CResRef ctor ILT 0x40171c,
base ctor ILT 0x408d82, SequenceSet ILT 0x419e07, THREE REAL
GetObjectGame (ILT 0x40ca22) + GetMasterBitmap (ILT 0x412aa8) pairs
(0x6b9c91/0x6b9c98, 0x6b9caf/0x6b9cb6, 0x6b9ccd/0x6b9cd4) feeding
SetRange ILT 0x417099 (0x6b9ca4/0x6b9cc2/0x6b9ce0), SetPalette ILT
0x40cfef (0x6b9cec), flags at the mapped offsets, m_speed WORD +0x7A
shl 2 + add cx (0x6b9d40/0x6b9d44 = *5), tails +0x84 / +0x198.

SETS seed m_speed with the *5 edges (identical to c5319a0's SlingStone
multiply).

Second read (listing 0x5324A0-0x5325DA against src/CProjectile.cpp:3897-3916:
same, store for store).  What the four sets could not see until now: the
three SetRange calls were inline_ok, which drops the whole call record --
their constant pairs, their order and the member they are called on were
never compared.  tools/emu/bam_ctor.py replaces SetRange, SetPalette and
the CString assignment with stubs that record the receiver as a member of
this (by the side's own offset), the WORDs at their width and the planted
master bitmap: SetRange ['this+m_palette', 5, 0x1b, 'master'] (0x532511),
[..., 4, 0x17, ...] (0x53252e), [..., 2, 0x2e, ...] (0x53254c), SetPalette
['sent:vidcell', 'this+m_palette'] (0x532558), operator=
['this+m_sVisualEffect', ''] (0x5325b7); 4 sets EQUAL, 10/10 blocks.
Controls (a scratch runner, not committed): the last WORD of SetRange off
by one on either side -- DIFF in all four sets.  Not tested here: the base
ctor's body (stubbed), the bodies of SetRange 0x7BF7D0 and SetPalette
0x7AE300.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (the three inlined
# `mov eax,[0x8cf6dc]; mov ecx,[eax+0x1c54]; add ecx,0x3672` chains):
# the chitin member holding CInfGame* and the GetMasterBitmap lea
# displacement (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen
# header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileArrow::CProjectileArrow',
    'short': 'CProjectileArrow::ctor',
    'exe': 0x5324A0,
    'ours': 'CProjectileArrow::CProjectileArrow',
    'convention': 'thiscall',
    'this_class': 'CProjectileArrow',
    'this_size': 0x2A0,
    'members': ('m_speed', 'm_callBackProjectile', 'm_fireSoundRef',
                'm_sVisualEffect', 'm_animation'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: exe VC6 CString m_sVisualEffect (+0x17E, frozen listing)
    # vs ours compat CString -- ours offset resolved live in build() from the
    # build PDB (the +0x194 landing literal drifted with the layout move)
    'strings': [{'orig': 0x17E, 'ours': 0x194}],
    'extra': {'base_orig': 0x52AD60,
              'base_ours': ('map', '??0CProjectileBAM@@QAE@VCResRef@@@Z'),
              'seqset_orig': 0x7AE290,
              'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              'setrange_orig': 0x7BF7D0,
              'setrange_ours': ('map',
                                '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
              'setpalette_orig': 0x7AE300,
              'setpalette_ours': ('map',
                                  '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z'),
              'cstr_assign_orig': 0x7FCD57,
              'cstr_assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    off = ctx['off'][side]
    m.set_this(off['m_speed'], struct.pack('<H', inp['speed'] & 0xFFFF))
    m.set_this(off['m_animation'],
               struct.pack('<I', ctx['sent']['vidcell']))
    # master-bitmap chain (c5319a0): task-76b layout rule -- no ours-side
    # member offset hard-coded.  The exe inline is `mov eax,[g_chitin];
    # mov ecx,[eax+0x1C54]; add ecx,0x3672; push ecx`; ours runs the real
    # GetObjectGame/GetMasterBitmap pair, so the fixture seeds ours'
    # [chitin + m_pObjectGame] with a fake game chosen so the real
    # GetMasterBitmap's `lea eax,[ecx+m_rgbMasterBitmap]` returns the SAME
    # pointer the exe's inline pushes (fake = game + EXE_MASTER - ours
    # m_rgbMasterBitmap, both resolved live; the landing literal game+0x9A
    # was that delta frozen at m_rgbMasterBitmap=0x35D8 and drifted with the
    # layout move).  All three SetRange calls read the same chain.
    game = blk_alloc(0x4000 + 0x9A)        # covers the +0x3672 member either way
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER,
                       struct.pack('<I', game))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        master = layout.our_offsets(pdb, 'CInfGame')['m_rgbMasterBitmap'][0]
        # string lane ours offset lives too: machine.py validates the lane
        # ints before build() and consumes it after both builds, so patching
        # CASE here is seen by the comparison (c4f8fa0 precedent)
        CASE['strings'][0]['ours'] = layout.our_offsets(
            pdb, CASE['this_class'])['m_sVisualEffect'][0]
        m.uc.mem_write(chitin + gog,
                       struct.pack('<I', game + (EXE_MASTER - master)))
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # SetRange / SetPalette / CString op= compared by content (bam_ctor.py):
    # the receiver as a member of this, the WORDs, the planted master bitmap
    import bam_ctor
    bam_ctor.stubs(m, side, addrs, ctx, game + EXE_MASTER)
    return m


SETS = {
    'set1-speed0': dict(speed=0),
    'set2-speed-pos': dict(speed=3),               # 3 -> 15
    'set3-speed-neg': dict(speed=-32768),          # WORD 0x8000: *5 wraps to 0x8000
    'set4-speed-max': dict(speed=0xFFFF),          # -1 as SHORT: 0xFFFB (-5) after *5
}
