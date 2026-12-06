"""0x532720 CProjectileSPFLMARR::CProjectileSPFLMARR(this) -- the
palette-range BAM ctor family, SPFLMARR leaf (vtable 0x84E614, evidence
docs/evidence/532720.md; c5319a0.py is the fixture and carries the full
stubbing rationale -- base ctor + SequenceSet stubbed both sides,
SetRange/SetPalette/CString op= inline_ok, master-bitmap chain through
real GetObjectGame/GetMasterBitmap with the fake game seeded so ours'
GetMasterBitmap returns the pointer the exe's inline add pushes).

Vanilla (exe disasm, listing /tmp/task-89-t3b3/x532720.txt): temp
CResRef("SPFLMARR") through 0x78A9D0 (0x53274f) forwarded by value to
the CProjectileBAM base ctor 0x52AD60 (0x532756); leaf vtable 0x84E614;
m_animation->SequenceSet(0) 0x7AE290 (0x53276e); TWO master chains
(mov eax/edx,[0x8cf6dc] at 0x532773/0x532795, each `add ecx,0x3672`)
-> m_palette(+0x19A).SetRange(0, 0x43, master) 0x7BF7D0 (0x532790) and
SetRange(1, 0x2e, master) (0x5327ad); SetPalette 0x7AE300 (0x5327b9);
flags +0x1BE=0 +0x1C2=0 +0x1C6=0 +0x1D4=0, WORD +0x1D8=0x10 (0x5327e6);
m_fireSoundRef(+0x152)="" 0x78AD40 (0x5327ef); m_speed WORD +0x70
`imul dx,dx,5` (0x5327f8); m_trailTick BYTE +0x2A7=0 (0x532800) and
m_trailColorRanges +0x2A0..+0x2A6 stamped 'A' (dword 0x41414141
0x53280b, word 0x4141 0x532811, byte 0x532818); m_callBackProjectile
+0x7A = INVALID; m_sVisualEffect(+0x17E)="" 0x7FCD57 (0x532832);
+0x182 = INVALID; eax = this.  Ours (src/CProjectile.cpp SPFLMARR leaf,
listing /tmp/task-89-t3b3/o532720.txt, body 0x6BBB00-0x6BBC66): same
callee set through the family ILTs -- CResRef ctor 0x40171c (0x6bbb3a),
base ctor 0x408d82 (0x6bbb46), SequenceSet 0x419e07 (0x6bbb60), TWO
REAL GetObjectGame (0x40ca22) + GetMasterBitmap (0x412aa8) pairs
(0x6bbb71/0x6bbb78, 0x6bbb8f/0x6bbb96) feeding SetRange ILT 0x417099
(0x6bbb84/0x6bbba2), SetPalette ILT 0x40cfef (0x6bbbae), flags at the
mapped offsets (+0x1D4/+0x1D8/+0x1DC/+0x1EC, WORD +0x1F0=0x10),
CResRef op= 0x407405 (0x6bbbf6), speed WORD +0x7A shl 2 + add
(0x6bbbfb-0x6bbc09 = *5), trail fill 0x41414141 / 0x414141
(0x6bbc0d-0x6bbc1c: MSVC fuses the seventh 'A' and m_trailTick=0 into
the dword 0x00414141 at +0x2C0 -- exe stores word+byte+tick-byte
separately), tails +0x84 / +0x198, CString op= 0x420248 (0x6bbc39).

this_size 0x2C4 covers ours' trail tail (m_trailColorRanges +0x2BC,
m_trailTick +0x2C3, PDB max end 0x2C4); field_mapped carries both leaf
members exe 0x2A0/0x2A7 -> ours 0x2BC/0x2C3, and vptr_keep_members
keeps the same pair: ours' second trail store is the fused dword
0x00414141, which lands INSIDE our own image span (0x400000..) so
machine.py's vptr_norm would zero it as if it were a pointer -- the
exe's shapes (0x41414141 above the span, 0x4141 below the base) never
hit that.  SETS seed m_speed with the *5 edges.  The SetRange constants (0,0x43)/(1,0x2e) are part of the
dropped inline_ok call records on both sides identically (same fixture
limit as c531be0/c5319a0 family); each fired on the same preseeded
master chain.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x532773-0x532795): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileSPFLMARR::CProjectileSPFLMARR',
    'short': 'CProjectileSPFLMARR::ctor',
    'exe': 0x532720,
    'ours': 'CProjectileSPFLMARR::CProjectileSPFLMARR',
    'convention': 'thiscall',
    'this_class': 'CProjectileSPFLMARR',
    'this_size': 0x2C4,
    'members': ('m_speed', 'm_callBackProjectile', 'm_fireSoundRef',
                'm_sVisualEffect', 'm_animation',
                'm_trailColorRanges', 'm_trailTick'),
    'field_mapped': True,
    'vptr_norm': True,
    # ours' fused dword 0x00414141 at +0x2C0 sits inside our own image span
    # and vptr_norm would zap it; the trail 'A' stamp is plain data
    'vptr_keep_members': ('m_trailColorRanges', 'm_trailTick'),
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
    # member offset hard-coded.  The exe inline is `mov eax/edx,[g_chitin];
    # mov ecx,[eax+0x1C54]; add ecx,0x3672; push ecx` (twice); ours runs
    # the real GetObjectGame/GetMasterBitmap pair, so the fixture seeds
    # ours' [chitin + m_pObjectGame] with a fake game chosen so the real
    # GetMasterBitmap's `lea eax,[ecx+m_rgbMasterBitmap]` returns the SAME
    # pointer the exe's inline pushes (fake = game + EXE_MASTER - ours
    # m_rgbMasterBitmap, both resolved live; the +0x9A landing literal was
    # that delta frozen at 0x35D8 and drifted with the layout move).
    game = blk_alloc(0x4000)               # covers the +0x3672 member either way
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
    # args are &m_palette / master& at per-side offsets -> inline_ok
    m.add_stub({'name': 'CVidPalette::SetRange', 'kind': 'code',
                'addr': addrs['setrange_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'inline_ok': True})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpalette_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    return m


SETS = {
    'set1-speed0': dict(speed=0),
    'set2-speed-pos': dict(speed=3),               # 3 -> 15
    'set3-speed-neg': dict(speed=-32768),          # WORD 0x8000: *5 wraps to 0x8000
    'set4-speed-max': dict(speed=0xFFFF),          # -1 as SHORT: 0xFFFB (-5) after *5
}
