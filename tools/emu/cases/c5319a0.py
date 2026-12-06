"""0x5319A0 CProjectileSlingStone::CProjectileSlingStone(this) -- the
palette-range BAM ctor family (vtable 0x84E2E4, evidence
docs/evidence/5319A0.md; AcidBlob 0x532260 / Dagger 0x532000 / Arrow
0x5324A0 / SPFLMARR 0x532720 / 84DE0C 0x52FC20 share this fixture).

Vanilla (exe disasm, verified 2026-12-03 against listing
/tmp/task-89-t3b3/x5319a0.txt): temp CResRef("MAGICSTN" 0x8AD06C) through
0x78A9D0 (0x5319cf, real on both sides), forwarded by value to the
CProjectileBAM base ctor 0x52AD60 (0x5319d6, stubbed both sides: 2 dword
args, pop 8, ret ecx); vtable 0x84E2E4 at 0x5319e8;
m_animation->SequenceSet(0) 0x7AE290 (0x5319ee, this = [esi+0x192]);
then the MASTER-BITMAP PALETTE CHAIN -- `mov eax,[0x8cf6dc]` (g_pBaldurChitin)
`mov ecx,[eax+0x1c54]` (inlined GetObjectGame) `add ecx,0x3672` (inlined
GetMasterBitmap -- the bitmap is an EMBEDDED member, the chain pushes its
address, 0x5319f3-0x531a04) `push 0x1b; push 0` ->
CVidPalette::SetRange(0, 0x1b, master) 0x7BF7D0 with this = [esi+0x19a]
(the embedded CVidPalette member, 0x531a10); then
m_animation->SetPalette(m_palette) 0x7AE300 (0x531a1c, this =
[esi+0x192], arg = &m_palette); flags +0x1BE=1 +0x1C2=0 +0x1C6=0
+0x1D4=0 WORD +0x1D8=1 (0x531a36-0x531a4e); m_fireSoundRef(+0x152)="" via
CResRef::operator= 0x78AD40 (0x531a55, real on both sides); m_speed WORD
+0x70 = m_speed*5 (`imul ax,ax,5`, 0x531a5e); m_callBackProjectile +0x7A =
[0x851878] (INVALID_INDEX, 0x531a66); m_sVisualEffect(+0x17E)="" via
CString::operator= 0x7FCD57 (0x531a7a); +0x182 = [0x851878] (0x531a8a);
eax = this.  Ours (src/CProjectile.cpp:3608, listing
/tmp/task-89-t3b3/o5319a0.txt): identical store list at the mapped offsets
(m_animation +0x1A8, m_palette +0x1B0, flags +0x1D4/+0x1D8/+0x1DC/+0x1EC,
WORD +0x1F0, m_fireSoundRef +0x164, m_speed +0x7A, m_callBackProjectile
+0x84 = [0xc54834], m_sVisualEffect +0x194, +0x198) -- and the palette
chain through the REAL out-of-line accessors ours declares
(src/CBaldurChitin.h:86, src/CInfGame.h:378): `mov ecx,[0xec715c]`
(g_pBaldurChitin) -> GetObjectGame 0x48ebd0 = `mov eax,[ecx+0x17ec]` ->
GetMasterBitmap 0x63c1f0 = `lea eax,[ecx+0x35d8]` (also an embedded
member address) -> CVidPalette::SetRange 0x8453a0 through ILT 0x417099 ->
CVidCell::SetPalette(const CVidPalette&) 0x821e30 through ILT 0x40cfef.

Driving the chain: both accessors run REAL on ours (pure reads, no
writes) and the exe's inlined loads read preseeded memory, so neither
side contributes a call record.  Both sides must hand SetRange the SAME
master pointer (it is blk-region -- _norm prints it raw): the fake chitin
and fake game are blk chunks; exe preseed [0x8CF6DC]=chitin,
[chitin+0x1C54]=game (exe pushes game+0x3672, frozen listing literals);
ours preseed [g_pBaldurChitin]=chitin, [chitin+m_pObjectGame]=game+delta
with delta = exe 0x3672 - ours m_rgbMasterBitmap, both live from the
build PDB (task-76b layout rule, c509730 precedent -- the landing
literals 0x17EC/0x35D8/+0x9A drifted with the layout move), so ours' lea
lands on game+0x3672 -- same push value.  The ours string lane
(m_sVisualEffect) resolves live too (machine.py validates the lane ints
before build() and consumes it after both builds, so patching CASE here
is seen by the comparison -- c4f8fa0 precedent).  Setup-time mem_write
does not enter the write log (machine.py).

Stubbing (c531BE0 fixture): base ctor NOT inline_ok (the by-value CResRef
dwords must agree); SequenceSet NOT inline_ok (pins m_animation through
the recorded this = sentinel vidcell, preseeded both sides); SetRange and
SetPalette inline_ok on both sides -- their this/arg pointers are
&m_palette / &m_animation at per-side offsets (_norm has no field_map for
call args, so blk+0x19a vs blk+0x1b0 would false-DIFF); CString
operator=(const char*) 'assign_ecx' deref=False inline_ok (the exe reads
the refcount header at m_pchData-4, machine.py documents the shape);
CResRef ctor/operator= real, un-stubbed.  vptr stamps are image-span,
zapped by vptr_norm.  field_mapped through CProjectileSlingStone (empty
class, full inherited layout).  SETS preseed m_speed with the edges of
the *5 multiply (0, small, -32768, 0xFFFF).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x5319f3-0x531a04): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileSlingStone::CProjectileSlingStone',
    'short': 'CProjectileSlingStone::ctor',
    'exe': 0x5319A0,
    'ours': 'CProjectileSlingStone::CProjectileSlingStone',
    'convention': 'thiscall',
    'this_class': 'CProjectileSlingStone',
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
    # master-bitmap chain: fake chitin/game in blk scratch; task-76b layout
    # rule -- no ours-side member offset hard-coded.  The exe inline is
    # `mov eax,[g_chitin]; mov ecx,[eax+0x1C54]; add ecx,0x3672; push ecx`;
    # ours runs the real GetObjectGame/GetMasterBitmap pair, so the fixture
    # seeds ours' [chitin + m_pObjectGame] with a fake game chosen so the
    # real GetMasterBitmap's `lea eax,[ecx+m_rgbMasterBitmap]` returns the
    # SAME pointer the exe's inline pushes (fake = game + EXE_MASTER - ours
    # m_rgbMasterBitmap, both resolved live; the landing literal game+0x9A
    # was that delta frozen at m_rgbMasterBitmap=0x35D8 and drifted with the
    # layout move).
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
    # args are &m_palette / master& at per-side offsets -> inline_ok
    m.add_stub({'name': 'CVidPalette::SetRange', 'kind': 'code',
                'addr': addrs['setrange_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'inline_ok': True})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpalette_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True})
    # the zeroed CString member would fault the real operator= on both
    # sides (exe reads the m_pchData-4 header; machine.py docstring):
    # primitive store; deref=False = operator=(const char*) shape
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    return m


SETS = {
    'set1-speed0': dict(speed=0),
    'set2-speed-pos': dict(speed=3),
    'set3-speed-neg': dict(speed=-32768),          # WORD 0x8000: *5 wraps
    'set4-speed-max': dict(speed=0xFFFF),          # -1 as SHORT: 0xFFFB (-5) after *5
}
