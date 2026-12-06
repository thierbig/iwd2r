"""0x532000 CProjectileDagger::CProjectileDagger(this) -- the
palette-range BAM ctor family, Dagger leaf (vtable 0x84E47C, evidence
docs/evidence/532000.md; c5319a0.py is the fixture and carries the full
stubbing rationale -- base ctor + SequenceSet stubbed both sides,
SetRange/SetPalette/CString op= inline_ok, master-bitmap chain through
real GetObjectGame/GetMasterBitmap with the fake game seeded so ours'
GetMasterBitmap returns the pointer the exe's inline add pushes).

Vanilla (exe disasm, evidence + listing /tmp/task-89-t3b3/x532000.txt):
temp CResRef("DAGGER" 0x8ACFEC) through 0x78A9D0 (0x532025) forwarded by
value to the CProjectileBAM base ctor 0x52AD60 (0x53203f); leaf vtable
0x84E47C (0x532044); m_animation->SequenceSet(0) 0x7AE290 (0x53204a);
master chain #1 `mov eax,[0x8cf6dc]; mov ecx,[eax+0x1c54]; add
ecx,0x3672; push ecx` -> m_palette(+0x19A).SetRange(5, 0x1b, master)
0x7BF7D0 (0x532068-0x532083); master chain #2 (same inlined loads) ->
SetRange(4, 0x1e, master) (0x532088-0x532092); SetPalette 0x7AE300;
flags +0x1BE=1 +0x1C2=0 +0x1C6=0 +0x1D4=0 WORD +0x1D8=0x10
(0x5320af-0x5320cb); m_speed WORD +0x70 <<= 1 (`shl $1,%dx`,
0x5320d9-0x5320e3); m_callBackProjectile +0x7A = [0x851878]
(0x5320e4); m_fireSoundRef/op= "" and m_sVisualEffect/op= "" (parity
waiver i061); +0x182 = [0x851878] (0x5320fc); eax = this.  Ours
(src/CProjectileBAM.cpp Dagger leaf, listing
/tmp/task-89-t3b3/o532000.txt): same shape -- TWO SetRange calls each
through its own REAL GetObjectGame (ILT 0x40ca22) +
GetMasterBitmap (ILT 0x412aa8) pair (0x6dabe1/0x6dabe8 and
0x6dabff/0x6dac06), SetRange ILT 0x417099 (0x6dabf4/0x6dac12),
SetPalette ILT 0x40cfef (0x6dac1e), flags at the mapped offsets
(+0x1D4/+0x1D8/+0x1DC/+0x1EC/WORD+0x1F0), m_speed WORD +0x7A shl 1
(0x6dac6b-0x6dac72), tails +0x84 / +0x198, CResRef ctor 0x40171c, base
ctor 0x408d82, SequenceSet 0x419e07, CResRef op= 0x407405, CString op=
0x420248.

SETS seed m_speed with the four shl-1 edges (0, small, 0x8000 loses
bit 15 -> 0, 0xFFFF -> 0xFFFE).  Both SetRange call records are dropped
inline_ok on both sides identically (same fixture limit as
c531be0/c5319a0/c532260); the master pointer each push carries is
identical by construction, so the two dropped records still fired on
the same preseeded chain.  The SetRange constants (5,27)/(4,30) are
part of the dropped record pair on both sides.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x532068/0x53206d): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileDagger::CProjectileDagger',
    'short': 'CProjectileDagger::ctor',
    'exe': 0x532000,
    'ours': 'CProjectileDagger::CProjectileDagger',
    'convention': 'thiscall',
    'this_class': 'CProjectileDagger',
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
    'set2-speed-pos': dict(speed=3),               # 3 -> 6
    'set3-speed-neg': dict(speed=-32768),          # WORD 0x8000: shl loses bit 15 -> 0
    'set4-speed-max': dict(speed=0xFFFF),          # -1 as SHORT: 0xFFFE (-2) after shl
}
