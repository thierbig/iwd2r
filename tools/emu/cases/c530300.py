"""0x530300 CProjectile84DFA4::CProjectile84DFA4() -- the SPBOOM
explosion-cell BAM ctor (vtable 0x84DFA4, evidence docs/evidence/530300.md;
DecodeProjectile types 141-2 via 0x4BBCB0 and the area-projectile decode
0x51EAF0; c52fc20.py is the same-shape family fixture -- CResRef temp
folded into the base call, base ctor stubbed both sides nargs 2 / pop 8 so
its two recorded arg dwords witness the forwarded resref, c5306f0.py is
this class's AIUpdate case).

Vanilla (exe disasm 0x530300-0x5303CA): SEH frame; temp CResRef through
0x78A9D0 on the stack temp at [esp] from the "SPBOOM" global 0x8AD0B8
(0x53032f) forwarded IMPLICITLY (temp already sits at [esp] where the
by-value arg belongs -- no pushes before `call 0x52ad60`, 0x530336);
leaf vtable 0x84DFA4 (0x530348); m_animation(+0x192)->SequenceSet(0)
0x7AE290 (0x53034e); master chain `mov eax,[0x8cf6dc]; mov ecx,
[eax+0x1c54]; add ecx,0x3672; push ecx` (0x530353-0x530364) ->
m_palette(+0x19A).SetRange(0, 0x43, master) 0x7BF7D0 (0x530370);
SetPalette(&m_palette) 0x7AE300 (0x53037c); flag dwords +0x1BE=0
+0x1C2=0 +0x1C6=0 +0x1D4=0 (0x530391-0x5303a3) with the fireSoundRef op=
pushes interleaved (push 0x8c5cf8, lea edx,[esp+0x18] 0x530381-0x53038a)
but the call 0x78AD40 executing at 0x5303a9 after the stores; WORD
+0x1D8=1 (0x5303b3); eax = this (0x5303bc).  Straight-line body -- no jcc
anywhere in 0x530300-0x5303CA.  Ours (src/CProjectile84DFA4.cpp): same
callee set -- CResRef("SPBOOM") temp folded into the base ctor, base
CProjectileBAM(CResRef), m_animation->SequenceSet(0), the real
GetObjectGame/GetMasterBitmap pair feeding m_palette.SetRange(0, 67,
master), m_animation->SetPalette(m_palette), the same four clears,
m_fireSoundRef = "" and field_1D8 = 1.  Both CResRef temp ctor/op= calls
run REAL unstubbed on each side (pure 8-byte copies, c57aeb0/c52fc20
policy).

Adds NO members of its own (allocated 0x2A0 = sizeof CProjectileBAM) so
this_size 0x2A0 over max(our_end); field_mapped carries the five
cleared/stored fields through the BAM header's exe comments (the
standing family drift).  No strings lane (the "" literal appears only
as a push).  SETS prove the clears with garbage preseeds (field_1BE/
field_1C6/field_1D4 = 0xA5A5A5A5, WORD field_1D8 = 0xFFFF -> final 0/1),
vary the preseeded m_fireSoundRef bytes the op= overwrites with "", and
include a null-m_animation set (both sides call SequenceSet/SetPalette
on receiver 0 -- stubbed, records still compared).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x530353-0x530364): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectile84DFA4::CProjectile84DFA4',
    'short': 'CProjectile84DFA4::ctor',
    'exe': 0x530300,
    'ours': 'CProjectile84DFA4::CProjectile84DFA4',
    'convention': 'thiscall',
    'this_class': 'CProjectile84DFA4',
    'this_size': 0x2A0,
    'members': ('m_fireSoundRef', 'm_animation',
                'field_1BE', 'field_1C2', 'field_1C6', 'field_1D4',
                'field_1D8'),
    'field_mapped': True,
    'vptr_norm': True,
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
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vidcell = blk_alloc(0x40) if inp['anim'] else 0
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]

    # garbage preseeds so the four clears and the WORD store are proven by
    # the final state, and the op=-overwritten m_fireSoundRef bytes
    garb = 0xA5A5A5A5 if inp['garb'] else 0
    if inp['anim']:
        m.set_this(off['m_animation'], p('<I', vidcell))
    m.set_this(off['m_fireSoundRef'], p('<8B', *([inp['res0']] * 8)))
    m.set_this(off['field_1BE'], p('<I', garb))
    m.set_this(off['field_1C6'], p('<I', garb))
    m.set_this(off['field_1D4'], p('<I', garb))
    m.set_this(off['field_1D8'], p('<H', 0xFFFF if inp['garb'] else 0))

    # master-bitmap chain (c52fc20 / c5319a0): task-76b layout rule -- no
    # ours-side member offset hard-coded.  The exe inline is `mov
    # eax,[g_chitin]; mov ecx,[eax+0x1C54]; add ecx,0x3672; push ecx`;
    # ours runs the real GetObjectGame/GetMasterBitmap pair, so the fixture
    # seeds ours' [chitin + m_pObjectGame] with a fake game chosen so the
    # real GetMasterBitmap's lea lands on the SAME pointer the exe pushes.
    game = blk_alloc(0x4000)               # covers the +0x3672 member either way
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['chitin_' + side], p('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, p('<I', game))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        master = layout.our_offsets(pdb, 'CInfGame')['m_rgbMasterBitmap'][0]
        m.uc.mem_write(chitin + gog,
                       p('<I', game + (EXE_MASTER - master)))

    # base ctor records the two forwarded CResRef temp dwords (nargs 2,
    # pop 8) -- the resref-bytes witness, c52fc20's waiver
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # args are &m_palette / master& at per-side offsets -> inline_ok
    m.add_stub({'name': 'CVidPalette::SetRange', 'kind': 'code',
                'addr': addrs['setrange_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'inline_ok': True})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpalette_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True})
    return m


SETS = {
    'set1-clears-garbage': dict(anim=True, garb=1, res0=0xEE),
    'set2-preclear-zero': dict(anim=True, garb=0, res0=0x11),
    'set3-null-anim': dict(anim=False, garb=1, res0=0xA5),
}
