"""0x532260 CProjectileAcidBlob::CProjectileAcidBlob(this) -- the
palette-range BAM ctor family, AcidBlob leaf (vtable 0x84E504, evidence
docs/evidence/532260.md; c5319a0.py is the fixture and carries the full
stubbing rationale -- base ctor + SequenceSet stubbed both sides,
SetRange/SetPalette/CString op= inline_ok, master-bitmap chain through
real GetObjectGame/GetMasterBitmap with the fake game seeded so ours'
GetMasterBitmap returns the pointer the exe's inline add pushes).

Vanilla (exe disasm, evidence + listing /tmp/task-89-t3b3/x532260.txt):
temp CResRef("ACIDBLOB" 0x8AD0D4) through 0x78A9D0 (0x53228f) forwarded
by value to the CProjectileBAM base ctor 0x52AD60 (0x532294); leaf
vtable 0x84E504 (0x5322a8); m_animation->SequenceSet(0) 0x7AE290
(0x5322ae, this = [esi+0x192]); master chain `mov eax,[0x8cf6dc]; mov
ecx,[eax+0x1c54]; add ecx,0x3672; push ecx` (0x5322b3-0x5322bd);
m_palette(+0x19A).SetRange(0, 0x49=73, master) 0x7BF7D0 (0x5322d0);
m_animation->SetPalette(&m_palette) 0x7AE300 (0x5322df); flags
+0x1BE=1 +0x1C2=0 +0x1C6=0 +0x1D4=0 WORD +0x1D8=0x10 (0x5322f1-0x53230d);
**no m_speed write** (the +0x70 word is never touched -- evidence line
"absent, no instruction touches +0x70"); m_fireSoundRef(+0x152)=""
0x78AD40 (0x532316); m_callBackProjectile +0x7A = [0x851878]
(0x53231b/0x53232b); m_sVisualEffect(+0x17E)="" 0x7FCD57 (0x53232E);
+0x182 = [0x851878] (0x532333/0x532339); eax = this.  Ours
(src/CProjectileBAM.cpp AcidBlob leaf, listing
/tmp/task-89-t3b3/o532260.txt): the same callee set through the same ILT
targets as c5319a0's SlingStone (CResRef ctor 0x40171c, base ctor
0x408d82, SequenceSet 0x419e07, GetObjectGame 0x40ca22 +
GetMasterBitmap 0x412aa8, SetRange 0x417099, SetPalette 0x40cfef, CResRef
op= 0x407405, CString op= 0x420248) with NO speed multiply anywhere --
store list otherwise identical at the mapped offsets.

The single SET drives the whole straight-line body; there is no input
the ctor reads (no speed arm), matching 'set1-ctor' precedent c530790.
The exe-vs-ours SetRange constant pair (0, 0x49) is part of the dropped
inline_ok call record on both sides identically (same fixture limit as
c531be0/c5319a0 -- the arg pointers are per-side &m_palette offsets).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x5322b3-0x5322bd): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileAcidBlob::CProjectileAcidBlob',
    'short': 'CProjectileAcidBlob::ctor',
    'exe': 0x532260,
    'ours': 'CProjectileAcidBlob::CProjectileAcidBlob',
    'convention': 'thiscall',
    'this_class': 'CProjectileAcidBlob',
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
    'set1-ctor': dict(),
}
