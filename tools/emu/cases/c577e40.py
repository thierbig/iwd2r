"""0x577E40 CProjectileSingleTarget::CProjectileSingleTarget() -- the
single-target projectile default ctor (vtable 0x850CAC; sole caller
0x579B40; sibling 0x578110 differs only in seeding +0x192 m_animation;
evidence docs/evidence/577E40.md; port src/CProjectileSingleTarget.cpp
:21; exe listing /tmp/task-89-t3b2/x577e40.txt, ours
/tmp/task-89-t3b2/o577e40.txt at 0x6e0170).

Shape: NO stack args on either side, and no branch arms -- one 'main'
set.  The exe inlines the whole CProjectile base construction FLAT
(CGameObject ctor 0x4C7B30, list ctor 0x5371A0 with `push 0xa`, CSound
ctor 0x7A8BB0, three CResRef ctors 0x78A960 at +0x152/+0x15E/+0x18A,
the +0x17E m_sVisualEffect nil-pool inline store from 0x8C1758, two
CResRef::operator= 0x78AD40) while ours calls the out-of-line base ctor
??0CProjectile@@QAE@XZ (ILT 0x41d9a8 -> 0x6b93a0) which constructs the
same members (CGameEffectList ctor inlining the compat CList stores,
compat CString ctor replacing the exe's inline nil-pool store,
__security_check_cookie).  Both bases run real; allocation-free in
this path per c530790/c57e030's measured runs.  Stubbed on BOTH sides,
four pairs: the CGameObject base ctor (exe 0x4C7B30, ours
??0CGameObject@@QAE@XZ -- the CAIObjectType 64-vs-60-byte divergence,
c530790/row-3 precedent) and the three embedded-object ctors
(CVidPalette / CVidBitmap / IcewindCVisualEffect) whose bodies are
cross-TU video chains not under test here (see waivers).

Derived body mirrors at the drifted layout (exe +0x70 -> ours +0x7a
m_speed, +0x7a -> +0x84 m_callBackProjectile, +0xd0 -> +0xe0 terrain,
+0xe6 -> +0xf8, +0x152 -> +0x164 m_fireSoundRef, +0x17e -> +0x194
m_sVisualEffect, +0x192 -> +0x1a8 m_animation, +0x19a -> +0x1b0
m_palette, +0x1be/1c2/1c6 -> +0x1d4/1d8/1dc, +0x1d4/1d8/1dc/1de ->
+0x1e0/1e4/1e8/1ec, +0x1e2 -> +0x1f0 m_bitmap, +0x29c/29d/29e ->
packed dword +0x2a8, +0x2a0/2a1 -> packed word +0x2ac): m_speed = 20,
the zero-store block, the terrain table 16 bytes (exe four dwords from
[0x8A8154..0x8A8160] vs ours one movups from [0xC54490] -- same bytes,
both verified identical), m_callBackProjectile and field_182 =
[0x851878]/[0xC548F4] -- both globals verified FFFFFFFF
(CGameObjectArray::INVALID_INDEX) in the binaries -- m_sVisualEffect =
"" through the real CString operator= (exe 0x7FCD57, ours 0x8fdac0),
field_1C2 = 1, field_182 second store, m_bHasHeight byte 1 (+0x16a ->
+0x17c), field_2A0/field_2A1 bytes 1 -> packed word 0x101 at +0x2ac.
The nPaletteType argument to the CVidPalette ctor comes from each
side's own data global (exe word [0x85E84A], ours word [0xC794BC],
both verified 1 = CVidPalette::TYPE_RANGE), not a stack arg.

Stub waivers (arg_masks / placement), none hiding a semantic diff:
- Member-offset pointer ARGS are masked, because _norm can only
  normalize whole-object pointers (this_addr/blk allocs/sentinels):
  &m_palette (exe +0x19a vs ours +0x1b0) on the CVidPalette ctor
  [0,None]; &m_bitmap (exe +0x1e2 vs ours +0x1f0) on the CVidBitmap
  ctor [0]; &m_ice (exe +0x2a2 vs ours +0x2b0) on the
  IcewindCVisualEffect ctor [0].  The latter two use a constant ret
  because 'ret': 'ecx' would record the same unnormalizable member
  pointers.  CVidPalette ctor's nPaletteType (arg1) compares
  unmasked -- both sides read their own data global (verified 1).
- ORIG-ONLY iat stub for KERNEL32 lstrlenA (slot 0x84713C): the exe's
  real CString operator= 0x7FCD57 runs and calls SafeStrlen through
  that unbound slot; the argument is the verified-empty static ""
  (0x8C5CF8) so length 0 is faithful and AssignCopy's no-alloc path
  executes for real.  ours' compat operator= 0x8FDAC0 is statically
  linked and takes its own length inline -- one-sided VC6 CRT
  plumbing, recorded inline_ok and excluded (c572830/c57e030
  precedent: asymmetric CRT plumbing stubs).
- ours-only real calls with no exe counterpart (the CProjectile base
  ctor itself, CGameEffectList ctor, compat CString ctor,
  __security_check_cookie) are not stubbed at all: they run real and
  their stores land where the exe's flat inlines land -- the verdict
  is final-state bytes plus stub calls, not raw icount.

KNOWN-DIVERGENCE (NEEDS-STATE, same as rows 3/4/5, 0x530790 and
0x57E030): the exe's base-construction chain stores m_nBlockSize = 10
through the list ctor's `push 0xa`; ours' compat CList deliberately
discards blockSize (compat/mfc_list.h:40-43).  The row-3 ruling
(a9991322f) applies unchanged -- NOT stubbed around.

MEASURED: verdict: DIFF writes orig=198 ours=206 (kept 112/97)
calls 4/4 icount 369/431.  The call lists align fully after the
masks: lstrlenA is inline-ok one-sided (ignored), the four stub pairs
compare clean (CGameObject ctor, CVidPalette ctor with nPaletteType 1
from each side's data global, CVidBitmap ctor, ICE ctor).  The
final-state diff is exactly ONE byte, printed at ours raw 0xa0:
orig's write log carries ('this', 150, 4, 10) (exe +0x96 =
m_nBlockSize 10) while ours' structural slot stays 0 -- identical to
rows 3/4/5, 0x530790 and 0x57E030 (same shared base-construction
chain; even the surrounding mapped write lists are byte-for-byte the
same); the printed write-seq deltas are ORDER-only (the same offsets
in the two sides' construction orders, the verdict is driven by the
byte).  ret is `this` on both sides (0x12000000, ptr).

NEEDS-STATE on the one byte per the row-3 ruling (a9991322f) and the
known-limitations clause (one run = the one check).  Fixing it would
resize CList -> CTypedPtrList -> the CProjectile list and shift every
containing object (CGameSprite is Bart's forbidden lane); masking the
list ctor on both sides would write agreed bytes and hide a real
difference, which the brief forbids.  Evidence stays kind: read-only;
this address must NOT join the --write-evidence set.
"""

import struct

EXE_OFF = {'m_animation': 0x192, 'm_speed': 0x70, 'm_fireSoundRef': 0x152,
           'm_callBackProjectile': 0x7A, 'field_E6': 0xE6}
OURS_OFF = {'m_animation': 0x1A8, 'm_speed': 0x7A, 'm_fireSoundRef': 0x164,
            'm_callBackProjectile': 0x84, 'field_E6': 0xF8}

CASE = {
    'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
    'short': 'ProjSingleTarget::ctor',
    'exe': 0x577E40,
    # mangled, because the plain Class::Class form is ambiguous -- this
    # class has TWO public ctors (0x578110 with the CResRef seed, this
    # one without) and _map_matches prefixes cannot disambiguate them
    'ours': '??0CProjectileSingleTarget@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'this_size': 0x400,
    'members': ('m_animation', 'm_fireSoundRef', 'm_sVisualEffect',
                'm_callBackProjectile'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: m_sVisualEffect is a 4-byte MFC CString on BOTH sides
    # (src/CProjectile.h:76 CString = compat/mfc_string.h single m_pchData;
    # exe nil-pool ptr at +0x17E) -- the spans narrow to the
    # representation-divergent pointer store itself, so the +0x182/+0x198
    # INVALID_INDEX pool stores and m_animation (+0x192 -> +0x1a8 via
    # field_map) stay in the write lists and must agree.
    'strings': [{'orig': 0x17E, 'ours': 0x194,
                 'orig_span': (0x17E, 0x182), 'ours_span': (0x194, 0x198)}],
    'extra': {'base_orig': 0x4C7B30,
              'base_ours': ('map', '??0CGameObject@@QAE@XZ'),
              'pal_orig': 0x7BEEA0,
              'pal_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
              'bm_orig': 0x7B2A40,
              'bm_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
              'ice_orig': 0x586A40,
              'ice_ours': ('map', '??0IcewindCVisualEffect@@QAE@XZ'),
              'ls_orig': 0x84713C},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = EXE_OFF if side == 'orig' else OURS_OFF
    # identical alloc order on both sides -> identical blk addresses
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # members seeded with the SAME values at the drifted offsets; the
    # ctor overwrites every one of them, so nonzero seeds prove the
    # stores landed
    m.set_this(off['m_animation'], struct.pack('<I', 0x11223344))
    m.set_this(off['m_speed'], struct.pack('<H', 0x2A))
    m.set_this(off['m_fireSoundRef'], struct.pack('<II', 0x11223344,
                                                  0x55667788))
    m.set_this(off['m_callBackProjectile'], struct.pack('<I', 0x76543210))
    m.set_this(off['field_E6'], struct.pack('<I', 0x30))

    # the CGameObject base ctor, stubbed on both sides (CAIObjectType
    # layout divergence; nested blk 'this' compared stubs impossible)
    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    # base-construction embedded-object ctors (c530790's family never
    # reaches these in the derived body): symmetric do-nothing stubs.
    # The exe palette ctor mallocs through the dead CRT heap IAT
    # (0x7FC984 -> KERNEL32 HeapAlloc slot 0x8471E8); ours' mirror
    # allocates new RGBQUAD[256] + derefs g_pChitin ->
    # GetCurrentVideoMode()->GetTransparentColor(); ours' CVidBitmap and
    # ICE ctor bodies are the same kind of cross-TU video chain.  The
    # stubs leave the palette/bitmap/ICE member regions at seed-zero on
    # both sides; the compared args (nPaletteType from each side's data
    # global) still compare unmasked.
    m.add_stub({'name': 'CVidPalette::CVidPalette', 'kind': 'code',
                'addr': addrs['pal_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                # this = &m_palette, a member-offset pointer -- per-side
                # blk+0x19a vs blk+0x1b0 can never normalize; nPaletteType
                # (arg1) compares
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CVidBitmap::CVidBitmap', 'kind': 'code',
                'addr': addrs['bm_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                # this = &m_bitmap member slot, same member-offset story as
                # the palette ctor; 'ret': 'ecx' would record that same
                # unnormalizable pointer, so the stub returns a constant
                'arg_masks': [0]})
    m.add_stub({'name': 'IcewindCVisualEffect::IcewindCVisualEffect',
                'kind': 'code',
                'addr': addrs['ice_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                # this = &m_ice member slot, same member-offset story as
                # the bitmap ctor
                'arg_masks': [0]})
    if side == 'orig':
        # the exe's REAL CString operator= 0x7FCD57 measures its source
        # through the KERNEL32 lstrlenA IAT slot 0x84713C, unbound by the
        # loader-less emulator.  Its argument is the verified-empty static
        # "" (0x8C5CF8), so the faithful length is 0 and AssignCopy takes
        # the no-alloc path (nil-pool nRefs=-1, nLen 0 <= nAllocLength).
        # ours' compat CString operator= (0x8FDAC0) is statically linked
        # and takes its own length inline -- the SafeStrlen call is
        # one-sided VC6 CRT plumbing, so it is recorded inline_ok and
        # excluded from the comparison (c572830/c57e030 precedent:
        # asymmetric CRT plumbing stubs).
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': addrs['ls_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    # no branch arms and no stack args -- a single set exercises the
    # whole function
    'main': dict(),
}
