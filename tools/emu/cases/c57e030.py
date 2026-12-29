"""0x57E030 CProjectile8510A4::CProjectile8510A4(nPaletteType) -- the
"MMissiT" missile projectile ctor (vtable 0x8510A4; DecodeProjectile
type 218; evidence docs/evidence/57E030.md; port src/CProjectileBAM.cpp
:1615; exe listing /tmp/task-89-t3b2/x57e030.txt, ours re-verified
2026-12-05 in the post-MFC-CList RelWithDebInfo exe:
??0CProjectile8510A4@@QAE@G@Z = 0x6dbe70 -- the 0x6da710 of the
pre-MFC build is a stale address; this WORD-taking ctor is the ONLY
linked public one, so the plain-name lookup resolves uniquely).

Shape: the exe builds a CResRef("MMissiT") temp on its frame
(0x78A9D0 at 0x57e05f) and calls the base ctor 0x52AD60 with NO stack
args (0x57e066); ours constructs the same temp (??0CResRef@@QAE@PBD@Z
via ILT 0x40171c -> 0x6efe60 from the literal
??_C@_07HMELEABD@MMissiT@ 0xc66da0) and passes it BY VALUE into
??0CProjectileBAM@@QAE@VCResRef@@@Z (ILT 0x408d82 -> 0x6dc040).
Both bases run real through the whole CProjectile member construction
(list ctor 0x5371A0, CSound ctor 0x7A8BB0, three CResRef ctors
0x78A960, the +0x17E m_sVisualEffect nil-pool inline store -- all
empirically allocation-free in this path per c530790's measured run,
so the derived ctor's real CString operator= 0x7FCD57 sees a valid
empty CString and takes the clean path).  Stubbed on BOTH sides, six
pairs: the CGameObject base ctor (exe 0x4C7B30, ours
??0CGameObject@@QAE@XZ -- the CAIObjectType 64-vs-60-byte divergence,
c530790/row-3 precedent) and the four BAM-level construction callees
c530790's family never reaches (see waivers below).  CResRef has a
trivial dtor, so neither side's temp needs cleanup and the differing
ABI shapes leave no state.

Derived body mirrors at the post-MFC layout (exe -> ours): m_animation
+0x192 -> +0x1b0, m_speed +0x70 -> +0x76, m_fireSoundRef +0x152 ->
+0x16c, m_palette +0x19a -> +0x1b8, m_bitmap +0x1e2 -> +0x204,
m_callBackProjectile +0x7a -> +0x84, field_E6 +0xe6 -> +0x104,
+0x1be/1c2/1c6/1ca/1ce/1d2/1d4 -> +0x1e0/1e4/1e8/1ec/1f0/1f4/1f8:
SequenceSet(0) through m_animation, m_speed <<= 1, the constant store
set, m_fireSoundRef = "" via the real CResRef assign helper (exe
0x78AD40 with (this=+0x152, &frame-local, 0x8C5CF8 empty static);
ours ??4CResRef@@QAE?AV0@PBD@Z via ILT 0x407405 -> 0x6effb0 with
(this=+0x170, hidden sret &frame-local, 0xC474CB empty literal) --
same helper shape, both run real), field_E6 |= 8, the nPaletteType
switch, then m_callBackProjectile and field_182 = [0x851878]/
[0xC568F4] -- both globals verified FFFFFFFF
(CGameObjectArray::INVALID_INDEX) in the binaries -- and
m_sVisualEffect = "" through the real CString operator= (exe
0x7FCD57, ours ??4CString@@QAEAAV0@PBD@Z via ILT 0x420243 ->
0x8ffea0).  m_sVisualEffect is a 4-byte MFC CString on BOTH sides
(src/CProjectile.h:76 CString -> compat/mfc_string.h; exe nil pool
0x8C1758), so the string lane names per-entry spans covering only the
divergent pointer store each -- the +0x182/+0x1A4 INVALID_INDEX pool
stores and m_animation (+0x192 -> +0x1b4) stay in the write lists and
compare for real, unlike rows 3/4/5 whose lane absorbed the whole
default-span region.

pdb_sizeof {'CProjectile8510A4': 712, 'CProjectileBAM': 712,
'CProjectile': 436}: the linked records (ti 115925 / 115847 / 115769)
vs stale first-wins 700 / 700 / 424 -- a with-members derivative and
its base chain cannot take a single int without leaving one class on
its stale record (row-3 precedent; per-class dicts are exactly what
forced layout._pick_full_record to accept one).

Stub waivers (arg_masks / placement), none hiding a semantic diff:
- UtilAssert noreturn on BOTH sides with line/file/expr masked: ours'
  compiled assert arm falls through into int3 (__declspec(noreturn))
  and the exe is noreturn TOO -- 0x780C00's tail is `jmp 0x7e9bb9`
  (push 0xa/0x16 CRT calls then push 3 / call 0x7e9dee exit path, no
  ret), so the call-site tail `add esp,0x10; jmp 0x57e145`
  (0x57e112/0x57e115) is DEAD exe code, not a resume path (a
  2026-12-05 draft note claimed the exe returns and continues -- it
  does not).  The post-assert stores (m_callBackProjectile,
  m_sVisualEffect, field_182) are covered by the main/palette1 sets,
  and which arm fired is carried by the trigger value (nPaletteType 2)
  in SETS.
- ours reaches the master bitmap through REAL accessors
  (CBaldurChitin::GetObjectGame ILT 0x40ca18 -> 0x48ef30,
  CInfGame::GetMasterBitmap ILT 0x412aa3 -> 0x63d740) where the exe
  inlines [0x8CF6DC] -> +0x1C54 -> +0x3672 -- stubbed 'inline_ok' on
  ours only, and SetRange's bitmap arg masked (exe game+0x3672 inline
  vs ours fixture from the accessor stub); the compared args (0, 33)
  and the SequenceSet(0) call stay unmasked.
- Member-offset pointer ARGS are masked, because _norm can only
  normalize whole-object pointers (this_addr/blk allocs/sentinels) --
  &m_palette (exe +0x19a vs ours +0x1bc) and the &m_bitmap slot
  (exe +0x1e2 vs ours +0x208) print per-side blk+0xNN and can never
  match: CVidPalette ctor [0,None], CVidBitmap ctor [0] (whose
  'ret': 'ecx' would echo the same unnormalizable pointer, so the
  stub returns a constant instead), SetRange [0,None,None,0],
  SetPalette [None,0].  SequenceSet's this is the whole newcell
  fixture and normalizes (blk+0x2090 on both sides); its unmasked
  argument (0) compares, as do SetRange's (0, 33) and
  CVidPalette ctor's nPaletteType (1).
- Four BAM-level base-ctor callees stubbed SYMMETRICALLY as whole
  functions (real targets, so ILT-thunked ours calls intercept too):
  CVidPalette ctor (exe 0x7BEEA0 / ours ??0CVidPalette@@QAE@G@Z via
  ILT 0x418660 -- exe mallocs through CRT thunk 0x7FC984 into the
  dead KERNEL32 HeapAlloc IAT slot 0x8471E8; ours' mirror allocates
  new RGBQUAD[256] and derefs g_pChitin ->
  GetCurrentVideoMode()->GetTransparentColor(), a cross-TU chain not
  under test here), CVidBitmap ctor (exe 0x7B2A40 / ours
  ??0CVidBitmap@@QAE@XZ), operator new (exe 0x7FC95B -- the body's
  `new CVidCell`, same dead CRT path / ours ??2@YAPAXI@Z, static
  MSVCRT:new_scalar) returning an identical fixture block, and
  CVidCell ctor (exe 0x7ACE50 / ours ??0CVidCell@@QAE@VCResRef@@H@Z
  -- nests SetResRef, a rabbit hole).  Do-nothing stubs leave the
  palette/bitmap member regions and the newcell fixture at seed-zero
  on both sides; the passed args (MMissiT temp dwords, TYPE_RANGE
  constant, BOOL FALSE) still compare unmasked.
- ORIG-ONLY iat stub for KERNEL32 lstrlenA (slot 0x84713C): the exe's
  real CString operator= 0x7FCD57 runs and calls SafeStrlen through
  that unbound slot; the argument is the verified-empty static ""
  (0x8C5CF8) so length 0 is faithful and AssignCopy's no-alloc path
  executes for real.  ours' compat operator= 0x8ffea0 is statically
  linked and runs real unwired (c572830 precedent: asymmetric CRT
  plumbing stubs).

The pre-relayout KNOWN-DIVERGENCE (exe writes m_nBlockSize = 10 at
+0x96 through the list ctor's `push 0xa`; ours' old compat CList
discarded blockSize, compat/mfc_list.h:40-43) is RESOLVED by Task 92:
compat CList grew to the MFC layout (m_nBlockSize at +0x18, stored by
the ctor; m_nCount at +0xC) and ours' base CProjectile ctor
constructs the CPtrList base with block size 10, so ours writes 10 at
list+0x18 = +0xA0, exactly where the field map puts exe +0x96 -- same
resolution as rows 0x530B60/0x57F210/0x577E40/0x530790.

MEASURED (oracle emu, 2026-12-05, post-MFC-CList): verdict:
EQUAL(state,layout) on main (`writes orig=274 ours=293 (kept 121/114)
calls 6/6 icount 647/718`) and palette1 (`280/301 (kept 121/114)
calls 8/8 icount 663/741`), EQUAL on assert (both sides terminate at
the UtilAssert noreturn stub with the identical recorded termination;
writes 252/277, calls 8/7 -- orig's extra call is the one-sided
lstrlenA).  ret both = this (0x12000000); string lane orig=b'' ours=
b''.  The kept write lists carry mapped ('this', 0xa0, 4, 10) on BOTH
sides (exe +0x96 -> map 0xa0; ours list+0x18): the pre-relayout
one-byte m_nBlockSize divergence is gone, and the palette1 sets also
ignore ours' two inline-ok accessors (GetObjectGame, GetMasterBitmap).
The write-seq delta is the codegen-shape story of rows 1-3 -- ours
runs a REAL out-of-line base ctor (entered with the by-value CResRef
temp; + CGameEffectList ctor + compat CString operator=) where the
exe inlines flat, and the compiler orders the derived-body stores
differently -- order-only deltas, every kept cell value-equal.
"""

import struct

EXE_OFF = {'m_animation': 0x192, 'm_speed': 0x70, 'm_fireSoundRef': 0x152,
           'm_callBackProjectile': 0x7A, 'field_E6': 0xE6,
           'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54}
OURS_OFF = {'m_animation': 0x1AC, 'm_speed': 0x70, 'm_fireSoundRef': 0x168,
            'm_callBackProjectile': 0x7C, 'field_E6': 0xFC,
            'game_in_chitin': 0x1C54}

CASE = {
    'name': 'CProjectile8510A4::CProjectile8510A4',
    'short': 'Proj8510A4::ctor',
    'exe': 0x57E030,
    'ours': 'CProjectile8510A4::CProjectile8510A4',
    'convention': 'thiscall',
    'this_class': 'CProjectile8510A4',
    'this_size': 0x400,
    # a WITH-MEMBERS derivative: the current (post-task-107) records are
    # CProjectile8510A4 672 and CProjectileBAM 672 while the stale
    # first-wins picks are 704/704, and the base CProjectile's current
    # record is 402 vs stale 428 -- a single int leaves one class on its
    # stale record and flattens a mixed, wrong map (the pair that forced
    # layout._pick_full_record to take a dict).
    'pdb_sizeof': {'CProjectile8510A4': 672, 'CProjectileBAM': 672,
                   'CProjectile': 402},
    'members': ('m_animation', 'm_fireSoundRef', 'm_sVisualEffect',
                'm_callBackProjectile'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: m_sVisualEffect is a 4-byte MFC CString on BOTH sides
    # (src/CProjectile.h:76 CString = compat/mfc_string.h single m_pchData;
    # exe nil-pool ptr at +0x17E) -- not the lane's canonical 16-byte
    # TString/24-byte std::string shapes -- so the spans are narrowed to the
    # representation-divergent pointer store itself.  Everything else in the
    # region then compares honestly: the +0x182/+0x1A4 INVALID_INDEX pool
    # stores (both verified FFFFFFFF) and m_animation (+0x192 -> +0x1b4 via
    # field_map) stay in the write lists and must agree.
    'strings': [{'orig': 0x17E, 'ours': 0x198,
                 'orig_span': (0x17E, 0x182), 'ours_span': (0x198, 0x19C)}],
    'extra': {'base_orig': 0x4C7B30,
              'base_ours': ('map', '??0CGameObject@@QAE@XZ'),
              'ua_orig': 0x780C00,
              'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'ss_orig': 0x7AE290,
              'ss_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              'sr_orig': 0x7BF7D0,
              'sr_ours': ('map', '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
              'sp_orig': 0x7AE300,
              'sp_ours': ('map', '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z'),
              'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gmb_ours': ('map', '?GetMasterBitmap@CInfGame@@QAEPAVCVidBitmap@@XZ'),
              'pal_orig': 0x7BEEA0,
              'pal_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
              'bm_orig': 0x7B2A40,
              'bm_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
              'new_orig': 0x7FC95B,
              'new_ours': ('map', '??2@YAPAXI@Z'),
              'vc_orig': 0x7ACE50,
              'vc_ours': ('map', '??0CVidCell@@QAE@VCResRef@@H@Z'),
              'ls_orig': 0x84713C},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = EXE_OFF if side == 'orig' else OURS_OFF
    # identical alloc order on both sides -> identical blk addresses
    this = blk_alloc(CASE['this_size'])
    vidcell = blk_alloc(0x10)   # CVidCell* value (stubs never deref it)
    chitin = blk_alloc(0x1C58)  # both chains deref +0x1C54 (exe inlined,
                                # ours now at CBaldurChitin.h:163 too)
    game = blk_alloc(0x10)
    apal = blk_alloc(4)
    newcell = blk_alloc(0xDA)   # operator-new fixture -> new CVidCell
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nPaletteType', apal, 4, 'val')])
    m.set_arg('nPaletteType', 0, struct.pack('<I', inp.get('palette', 0)))

    # members seeded with the SAME values at the drifted offsets; the
    # ctor overwrites every one of them, so nonzero seeds prove the
    # stores landed
    m.set_this(off['m_animation'], struct.pack('<I', vidcell))
    m.set_this(off['m_speed'], struct.pack('<H', 0x2A))
    m.set_this(off['m_fireSoundRef'], struct.pack('<II', 0x11223344,
                                                  0x55667788))
    m.set_this(off['m_callBackProjectile'], struct.pack('<I', 0x76543210))
    m.set_this(off['field_E6'], struct.pack('<I', 0x30))

    # g_pBaldurChitin -> chitin -> game chain (exe inlines it, ours
    # walks it through the stubbed accessors)
    gchitin = off['gchitin'] if side == 'orig' else addrs['gchitin_ours']
    m.uc.mem_write(gchitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], struct.pack('<I', game))

    # the CGameObject base ctor, stubbed on both sides (CAIObjectType
    # layout divergence; nested blk 'this' compared stubs impossible)
    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    # assert arm: noreturn on BOTH sides (see docstring waiver);
    # line/file/expr are source-placement diagnostics, arg4 compares
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['ss_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidPalette::SetRange', 'kind': 'code',
                'addr': addrs['sr_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                # this = &m_palette member (blk+0x19a vs blk+0x1bc) and the
                # bitmap arg (exe inline game+0x3672 vs ours accessor
                # fixture) are masked; (0, 33) compare
                'arg_masks': [0, None, None, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['sp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                # this = the newcell fixture (normalizes on both sides);
                # arg1 = &m_palette member -- masked
                'arg_masks': [None, 0]})
    # base-construction callees at the CProjectileBAM level (c530790's
    # family never reaches these): symmetric do-nothing stubs.  The exe
    # palette ctor mallocs through the dead CRT heap IAT (0x7FC984 ->
    # KERNEL32 HeapAlloc slot 0x8471E8), the body's `new CVidCell` runs
    # operator new 0x7FC95B into the same path, ours' mirror palette ctor
    # allocates new RGBQUAD[256] + derefs g_pChitin ->
    # GetCurrentVideoMode()->GetTransparentColor(); ours' CVidCell ctor
    # nests SetResRef.  Symmetric stubs leave the palette/bitmap member
    # regions at seed-zero on both sides; m_animation takes the
    # operator-new fixture identically.
    m.add_stub({'name': 'CVidPalette::CVidPalette', 'kind': 'code',
                'addr': addrs['pal_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                # this = &m_palette, a member-offset pointer -- per-side
                # blk+0x19a vs blk+0x1bc can never normalize; nPaletteType
                # (arg1) compares
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CVidBitmap::CVidBitmap', 'kind': 'code',
                'addr': addrs['bm_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                # this = &m_bitmap member slot, same member-offset story as
                # the palette ctor; 'ret': 'ecx' would record that same
                # unnormalizable pointer, so the stub returns a constant
                'arg_masks': [0]})
    # cdecl with CALLER cleanup: both call sites are `call` + `add esp,4`
    # (exe 0x52af3e/0x52af43), so the stub pops only the retaddr -- pop 4
    # here double-pops the arg and drifts the frame +4 (crash layer 4:
    # the base ctor's final `ret 8` then fetches the by-value CResRef
    # temp's first dword "MMIS" 0x53494d4d as EIP).
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': newcell}})
    m.add_stub({'name': 'CVidCell::CVidCell', 'kind': 'code',
                'addr': addrs['vc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'ret': 'ecx'})
    if side == 'orig':
        # the exe's REAL CString operator= 0x7FCD57 measures its source
        # through the KERNEL32 lstrlenA IAT slot 0x84713C, unbound by the
        # loader-less emulator.  Its argument is the verified-empty static
        # "" (0x8C5CF8), so the faithful length is 0 and AssignCopy takes
        # the no-alloc path (nil-pool nRefs=-1, nLen 0 <= nAllocLength).
        # ours' compat CString operator= (0x8ffea0) is statically linked
        # and takes its own length inline -- the SafeStrlen call is
        # one-sided VC6 CRT plumbing, so it is recorded inline_ok and
        # excluded from the comparison (c572830/c44be10 precedent:
        # asymmetric CRT plumbing stubs).
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': addrs['ls_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines chitin -> game -> +0x3672; ours calls the real
        # accessors (inline_ok: recorded, excluded from the comparison)

        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetMasterBitmap', 'kind': 'code',
                    'addr': addrs['gmb_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    return m


SETS = {
    # nPaletteType 0: no palette arm, straight to the tail stores
    'main': dict(),
    # nPaletteType 1: SetRange(0, 33, master) + SetPalette round trip
    'palette1': dict(palette=1),
    # nPaletteType 2: UtilAssert(FALSE) -- noreturn termination compare
    'assert': dict(palette=2),
}
