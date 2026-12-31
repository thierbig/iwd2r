"""0x52FC20 CProjectile84DE0C::CProjectile84DE0C(char*) -- the plain
SPFIREBL flame-jet BAM ctor (vtable 0x84DE0C, evidence
docs/evidence/52FC20.md; DecodeProjectile types 80/105; c5319a0.py is
the family fixture and carries the full stubbing rationale, c5806c0.py
is the same ret-0x4 char*-arg signature precedent -- CResRef temp
folded into the base call, base ctor stubbed both sides with nargs 2 /
pop 8 so its two recorded arg dwords witness the forwarded resref).

Vanilla (exe disasm, listing /tmp/task-89-t3b3/x52fc20.txt): SEH frame;
temp CResRef(szBam) through 0x78A9D0 on the stack temp at [esp]
(0x52fc4f) forwarded IMPLICITLY (temp already sits at [esp] where the
by-value arg belongs -- no pushes before `call 0x52ad60`, 0x52fc56);
leaf vtable 0x84DE0C (0x52fc68); m_animation->SequenceSet(0) 0x7AE290
(0x52fc6e); master chain `mov ecx,[0x8cf6dc]; mov edx,[ecx+0x1c54]; add
edx,0x3672; push edx` (0x52fc73-0x52fc85) -> m_palette(+0x19A).SetRange
(0, 0x43, master) 0x7BF7D0 (0x52fc91); SetPalette 0x7AE300 (0x52fc9d);
leaf fields +0x1CA=0xf via eax (0x52fca2/0x52fca7) and +0x1CE=0xb via
ecx (0x52fcad/0x52fcbb); family flags +0x1BE=0 +0x1C2=0 +0x1C6=1
WORD +0x1D2=0x80 +0x1D4=0 WORD +0x1D8=0x10 (0x52fcc8-0x52fced) -- the
fireSoundRef op= pushes (0x8c5cf8, lea eax,[esp+0x18]) interleave at
0x52fcb2/0x52fcb7 but the call executes at 0x52fcf6 (0x78AD40) after
all flag stores; m_speed WORD +0x70 `imul cx,cx,3` (0x52fcfb-0x52fd03);
m_callBackProjectile +0x7A = [0x851878] (0x52fd07/0x52fd18);
m_sVisualEffect(+0x17E)="" 0x7FCD57 (0x52fd1b); +0x182 = [0x851878]
(0x52fd29); eax = this (0x52fd30).  Ours (src/CProjectile.cpp 84DE0C
leaf, listing /tmp/task-89-t3b3/o52fc20-trim.txt, body
0x6B8D00-0x6B8E51): same callee set through the family ILTs -- CResRef
ctor 0x40171c (0x6b8d39, temp at ebp-0x18), base ctor 0x408d82
(0x6b8d45, pushes the temp's two content dwords explicitly at
0x6b8d40/0x6b8d43), SequenceSet 0x419e07 (0x6b8d5f), ONE REAL
GetObjectGame (ILT 0x40ca22) + GetMasterBitmap (ILT 0x412aa8) pair
(0x6b8d70/0x6b8d77) feeding SetRange ILT 0x417099 (0x6b8d83, 0/0x43),
SetPalette ILT 0x40cfef (0x6b8d8f); leaf fields at the mapped offsets
(+0x1E0=0xf 0x6b8d99, WORD +0x1E8=0x80 0x6b8da3, +0x1E4=0xb 0x6b8db5,
WORD +0x1F0=0x10 0x6b8dbf -- ours interleaves the two WORD stores
before the four flag dwords +0x1D4/+0x1D8/+0x1DC/+0x1EC
0x6b8dcf-0x6b8ded; order-only, multiset-equal as in the family), CResRef
op= 0x407405 (0x6b8df7), speed WORD +0x7A add ax,ax + add cx,ax
(0x6b8dfc-0x6b8e09 = *3), +0x84 = [0xc54834] (0x6b8e0d/0x6b8e13),
CString op= 0x420248 (0x6b8e24), +0x198 (0x6b8e31), ret 4 (0x6b8e51).

Adds NO members of its own (decoder news 0x2A0 = exe sizeof
CProjectileBAM) so this_size 0x2A0 like the plain leaves; field_mapped
carries the three leaf-tail stores through the BAM header's exe comments
(field_1CA/field_1CE/field_1D2; the +0x16 drift of the earlier layout is
gone, both sides are at 0x1CA/0x1CE/0x1D2 now).  No vptr_keep_members: all ours flag immediates
(0xf/0xb/0x80/0x10/1/0) are below the image base, the empty-string
literal 0xc454cb appears only as stack pushes, and both vtable stamps
(exe 0x84DE0C, ours 0xC6030C) land in the zap and compare as equal kept
(this,0,4,0) writes -- c5806c0's "not needed in this shape".  SETS seed
m_speed with the *3 edges (0; 3->9; WORD 0x8000 self-wraps under *3;
0xFFFF -> 0xFFFD); sets 5/6 repeat 3 and 0xFFFF over an object started
as 0xA5.  The SetRange / SetPalette / CString op= calls are compared by
content (bam_ctor.py).

Second read (listing 0x52FC20-0x52FD33 against src/CProjectile.cpp:3715-3735):
same, store for store and call for call, no branch -- the resref temp
(0x52fc4f), the base ctor (0x52fc56), vtable (0x52fc68), SequenceSet(0)
(0x52fc6e), SetRange(0, 0x43, master) on m_palette (0x52fc91),
SetPalette(m_palette) (0x52fc9d), +0x1CA=0xF (0x52fca7), +0x1CE=0xB
(0x52fcbb), +0x1BE=0 (0x52fcc8), +0x1C2=0 (0x52fcce), +0x1C6=1
(0x52fcd4), WORD +0x1D2=0x80 (0x52fcde), +0x1D4=0 (0x52fce7), WORD
+0x1D8=0x10 (0x52fced), m_fireSoundRef = "" through the real CResRef op=
0x78AD40 (0x52fcf6: two zero dwords, ours' real callee one qword),
m_speed*3 (0x52fcfb-0x52fd03), m_callBackProjectile = [0x851878]
(0x52fd18), m_sVisualEffect = "" (0x52fd1b), field_182 = [0x851878]
(0x52fd29), eax = this.  What the case could not see before: (1) the
inline_ok stubs dropped the SetRange / SetPalette / CString op= records
with their constants; bam_ctor.py records them by content, and a flipped
SetRange bound or member on either side is a DIFF (controls).  (2) The
string lane's default reaches held field_182 (+0x182) on both sides, so
its INVALID_INDEX store was never compared; the spans narrow the lane to
the pointer slot and the store is in both kept lists.  (3) The object
starts as zeros and the verdict is by state, so a store of 0 made by one
side alone was invisible: +0x1BE, +0x1C2, +0x1D4 and the empty resref.
Sets 5 and 6 start it as 0xA5: every store of either side has its
counterpart (the 622 bytes neither side stores stay 0xA5 on both), and
with the exe's store 0x52fcc8 NOPed the filled set shows +0x1BE a5/00
while set1 shows nothing.  Ours stores the two WORD fields (0x1D2,
0x1D8) right after the two DWORDs (0x1CA, 0x1CE) and the four flags
after them (order only).  Not tested here: the stubbed base ctor, and
the bodies of SequenceSet / SetRange / SetPalette.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x52fc73-0x52fc85): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectile84DE0C::CProjectile84DE0C',
    'short': 'CProjectile84DE0C::ctor',
    'exe': 0x52FC20,
    'ours': 'CProjectile84DE0C::CProjectile84DE0C',
    'convention': 'thiscall',
    'this_class': 'CProjectile84DE0C',
    'this_size': 0x2A0,
    'members': ('m_speed', 'm_callBackProjectile', 'm_fireSoundRef',
                'm_sVisualEffect', 'm_animation',
                'field_1CA', 'field_1CE', 'field_1D2'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: exe VC6 CString m_sVisualEffect (+0x17E, frozen listing)
    # vs ours compat CString -- ours offset resolved live in build() from the
    # build PDB (the +0x194 landing literal drifted with the layout move).
    # The spans narrow the lane to the one pointer slot: the default
    # reaches ((0x17A,0x18A) exe, [0x17E,0x196) ours) also held field_182
    # (+0x182) and dropped its store on both sides before anything compared
    # it (second read).
    'strings': [{'orig': 0x17E, 'ours': 0x194, 'ours_shape': 'tstring',
                 'orig_span': (0x17E, 0x182), 'ours_span': (0x17E, 0x182)}],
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
    cellname = blk_alloc(16)               # szBam char* block, setup-written
    szarg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sz', szarg, 4, 'val')])
    m.uc.mem_write(cellname, inp['cell'].encode() + b'\0')
    m.set_arg('sz', 0, struct.pack('<I', cellname))
    off = ctx['off'][side]
    m.set_this(off['m_speed'], struct.pack('<H', inp['speed'] & 0xFFFF))
    m.set_this(off['m_animation'],
               struct.pack('<I', ctx['sent']['vidcell']))
    # master-bitmap chain (c5319a0): task-76b layout rule -- no ours-side
    # member offset hard-coded.  The exe inline is `mov ecx,[g_chitin];
    # mov edx,[ecx+0x1C54]; add edx,0x3672; push edx`; ours runs the real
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
    # base ctor records the two forwarded CResRef temp dwords (nargs 2,
    # pop 8) -- the resref-bytes witness, c5806c0's waiver
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # SetRange / SetPalette / CString op= compared by content (bam_ctor.py):
    # the receiver as a member of this, the WORDs, the planted master bitmap,
    # the text
    import bam_ctor
    bam_ctor.stubs(m, side, addrs, ctx, game + EXE_MASTER)
    if 'fill' in inp:
        # a set with 'fill' starts the object as that byte instead of zeros
        # (c530790): a store of 0 then changes what it touches, so a member
        # one side leaves alone and the other clears is seen.  The plants
        # made above are made again on top of it.
        m.uc.mem_write(this, bytes([inp['fill'] & 0xFF]) * CASE['this_size'])
        m.set_this(off['m_speed'], struct.pack('<H', inp['speed'] & 0xFFFF))
        m.set_this(off['m_animation'],
                   struct.pack('<I', ctx['sent']['vidcell']))
        m.this_init = bytes(m.uc.mem_read(this, CASE['this_size']))
    return m


SETS = {
    'set1-speed0': dict(speed=0, cell='SPFIREB'),
    'set2-speed-pos': dict(speed=3, cell='SPFIREB'),    # 3 -> 9
    'set3-speed-neg': dict(speed=-32768, cell='SPFIREB'),  # WORD 0x8000: *3 wraps to 0x8000
    'set4-speed-max': dict(speed=0xFFFF, cell='SPFIREB'),  # -1 as SHORT: 0xFFFD (-3) after *3
    # the three FALSE flags (+0x1BE, +0x1C2, +0x1D4) and the empty resref
    # are stores of 0: invisible over a zeroed object
    'set5-filled': dict(speed=3, cell='SPFIREB', fill=0xA5),
    'set6-filled-neg': dict(speed=0xFFFF, cell='SPFIREB', fill=0xA5),
}
