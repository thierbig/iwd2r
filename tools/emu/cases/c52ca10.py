"""0x52CA10 CProjectileSparkle::CProjectileSparkle(short) -- the SPMAGMIS
sparkle BAM ctor (vtable 0x84DB54, evidence docs/evidence/52CA10.md;
13 DecodeProjectile call sites; c5319a0.py is the family fixture and
carries the full stubbing rationale, c52c8c0.py is the UtilAssert
precedent this case leans on).  First family ctor with a BRANCH: the
nPaletteType argument three-way dispatches -- 0 -> straight to the tail
skipping SetRange/SetPalette; 1 (CVidPalette::TYPE_RANGE) ->
SetRange(0, 0x21, master) + SetPalette; anything else -> UtilAssert.

Vanilla (exe disasm, listing /tmp/task-89-t3b3/x52ca10.txt): temp
CResRef "SPMAGMIS" 0x8AD094 via 0x78A9D0 (0x52ca36/0x52ca3f) forwarded
implicitly to the base ctor 0x52AD60 (0x52ca46); leaf vtable 0x84DB54
(0x52ca58); m_shadow +0x196 = 0 (0x52ca5e); the clear block WORD
+0x1D8 / +0x1DA / +0x1DC = 0, dword +0x1DE = 0 (0x52ca64-0x52ca7f);
byte +0x29C / byte +0x29D, WORD +0x29E = 0 (0x52ca7f-0x52ca8b) --
ours fuses those into ONE dword at the mapped offsets (exe byte+byte+
word == ours dword, same final bytes as the family); SequenceSet(0)
0x7AE290 (0x52ca92); m_speed WORD +0x70 shl 1 (0x52ca97-0x52ca9e);
+0x1CA=0xf / +0x1CE=0xb (0x52caac/0x52cab2); flags +0x1BE=0 +0x1C2=0
+0x1C6=1 WORD +0x1D2=0x80 +0x1D4=0 (0x52cac8-0x52cae7) with the
fireSoundRef op= pushes interleaved and the call at 0x52caed (0x78AD40);
renderFlags `mov edi,[esi+0xe6]; or edi,8; mov [esi+0xe6],edi`
(0x52caf2-0x52cb06) -- unconditional, BEFORE the dispatch, so the
assert sets still record it; arg `mov eax,[esp+0x2c]; and eax,0xffff;
sub eax,ebx(=0)` then je-tail / dec,je / else UtilAssert(0x13a8, file,
"FALSE", 0) 0x780C00 (0x52cb21) -- the EXE's UtilAssert returns and the
`add esp,0x10; jmp 0x52cb59` rejoins the tail (0x52cb26/0x52cb29); ==1
branch: master chain [0x8cf6dc]->+0x1c54->+0x3672 inlined
(0x52cb2b-0x52cb3c), SetRange 0x7BF7D0 (0x52cb48, 0/0x21), SetPalette
0x7AE300 (0x52cb54); tail: +0x7A=[0x851878] (0x52cb59/0x52cb5f),
m_sVisualEffect(+0x17E)="" 0x7FCD57 (0x52cb6d), +0x182=[0x851878]
(0x52cb7d), eax=this, ret 4.  Ours (src/CProjectile.cpp, listing
/tmp/task-89-t3b3/o52ca10-trim.txt, body 0x6BC1F0-0x6BC37D): same
callee set through the family ILTs; the clear-block fusion and the
store-order interleaving (ours WORD +0x1E8=0x80 before +0x1E4=0xb)
are the accepted family EQUAL(state,layout) shape; the dispatch
zero-extends differently -- exe `and eax,0xffff` vs ours `mov ax,
[ebp+8]; test ax,ax; movzx ecx,word [TYPE_RANGE]; cwde` -- but both
reach the same arms for every SHORT input (0 -> tail, TYPE_RANGE -> \
range, all other 16-bit patterns -> assert); ours' UtilAssert is
__declspec(noreturn): the assert arm ends `call 0x406aa5` + int3
(0x6bc37d), so the run terminates at the call on both sides -- the
c52c8c0 precedent: UtilAssert stubbed noreturn BOTH sides (the
termination record IS the comparison for those sets; the exe-side
post-assert `add esp,0x10; jmp` is stack bookkeeping covered by the
non-assert sets), arg_masks all 0 because the exe passes its own line
id 0x13a8 plus string pointers ours cannot share (ours passes its own
line id 0xce3 and its own file-path pointer, which also must never
appear as a case constant).  Master-bitmap chain fixture identical to
the family (c5319a0): exe inlines `mov eax,[0x8cf6dc]; mov
ecx,[eax+0x1c54]; add ecx,0x3672` while ours calls REAL un-stubbed
GetObjectGame + GetMasterBitmap with the fake game seeded so ours'
GetMasterBitmap returns the pointer the exe's inline add pushes.

this_size 0x2BA = ours' max end (exe decoder news 0x2AE); field_mapped
carries the clear blocks + flags through the BAM header's exe comments
(field_1BE/field_1C2/field_1C6/field_1D2/field_1D4, field_1D8/field_1DA
/m_nDirection/field_1DE, field_29C/m_bLimitedLifetime/m_nLifetime,
field_E6).  No vptr_keep_members: all ours immediates
(0xf/0xb/0x80/8/0x21/1/0) are below the image base, the empty-string
literal 0xc454cb appears only as stack pushes, and both vtable stamps
(exe 0x84DB54, ours 0xC5FE60) land in the zap and compare as equal kept
(this,0,4,0) writes.  SETS cover all three dispatch arms plus the
zero-extension edges: pal 0 (skip), 1 (range+palette), 2 / -1 / -32768
(assert; 0x8000 exercises exe and-0xffff vs ours test-ax/cwde on the
SHORT minimum), with m_speed shl-1 edges (0; 3->6; 0x8000 self-wraps
to 0; 0xFFFF -> 0xFFFE) and field_E6 seeds 0xF7 (or 8 -> 0xFF), 8
(idempotent) and 0 across the sets.  The SetRange constants (0,0x21)
are part of the dropped inline_ok call record on both sides
identically (same fixture limit as the family).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x52cb2b-0x52cb3c): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileSparkle::CProjectileSparkle',
    'short': 'CProjectileSparkle::ctor',
    'exe': 0x52CA10,
    'ours': 'CProjectileSparkle::CProjectileSparkle',
    'convention': 'thiscall',
    'this_class': 'CProjectileSparkle',
    'this_size': 0x2BA,
    'members': ('m_speed', 'm_callBackProjectile', 'm_fireSoundRef',
                'm_sVisualEffect', 'm_animation',
                'field_1CA', 'field_1CE', 'field_1D2',
                'field_1BE', 'field_1C2', 'field_1C6', 'field_1D4',
                'field_1D8', 'field_1DA', 'm_nDirection', 'field_1DE',
                'field_29C', 'm_bLimitedLifetime', 'm_nLifetime',
                'field_E6'),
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
              'ua_orig': 0x780C00,
              'ua_ours': ('map', 'CUtil::UtilAssert'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    palarg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pal', palarg, 4, 'val')])
    m.set_arg('pal', 0, struct.pack('<i', inp['pal']))
    off = ctx['off'][side]
    m.set_this(off['m_speed'], struct.pack('<H', inp['speed'] & 0xFFFF))
    m.set_this(off['field_E6'], struct.pack('<I', inp['fE6'] & 0xFFFFFFFF))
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
    # base ctor records the two forwarded CResRef temp dwords (nargs 2,
    # pop 8) -- the resref-bytes witness, c5806c0's waiver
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
    # noreturn BOTH sides (c52c8c0): ours' assert arm ends call+int3; the
    # exe's UtilAssert does return, but only to `add esp,0x10; jmp` into
    # the tail the non-assert sets already cover -- the shared termination
    # record is the comparison for the assert sets; arg_masks 0 mask the
    # per-side line ids and unshareable string pointers.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'noreturn': True, 'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    # arm 1: nPaletteType 0 -> skip SetRange/SetPalette, straight to tail
    'set1-pal0-skip': dict(pal=0, speed=0, fE6=0),
    # arm 2: TYPE_RANGE -> SetRange(0, 0x21, master) + SetPalette
    'set2-pal1-range': dict(pal=1, speed=3, fE6=0xF7),   # shl -> 6; or 8 -> 0xFF
    # arm 3: everything else -> UtilAssert (noreturn, termination record)
    'set3-pal2-assert': dict(pal=2, speed=0, fE6=0),
    'set4-pal-neg1-assert': dict(pal=-1, speed=-32768, fE6=0),  # shl wraps -> 0
    # SHORT minimum: exe and-0xffff vs ours test-ax/cwde, both land in arm 3
    'set5-pal-min-assert': dict(pal=-32768, speed=0xFFFF, fE6=8),  # -> 0xFFFE; or idempotent
}
