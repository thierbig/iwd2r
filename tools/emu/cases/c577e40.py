"""0x577E40 CProjectileSingleTarget::CProjectileSingleTarget() -- the
single-target projectile default ctor (vtable 0x850CAC; sole caller
0x579B40; sibling 0x578110 differs only in seeding +0x192 m_animation;
evidence docs/evidence/577E40.md; port src/CProjectileSingleTarget.cpp
:21; exe listing /tmp/task-89-t3b2/x577e40.txt, ours re-verified
2026-12-05 in the post-MFC-CList RelWithDebInfo exe:
??0CProjectileSingleTarget@@QAE@XZ = 0x6e18d0 -- the 0x6e0170 of the
pre-MFC build is a stale address).

Shape: NO stack args on either side, and no branch arms -- one 'main'
set.  The exe inlines the whole CProjectile base construction FLAT
(CGameObject ctor 0x4C7B30, list ctor 0x5371A0 with `push 0xa`, CSound
ctor 0x7A8BB0, three CResRef ctors 0x78A960 at +0x152/+0x15E/+0x18A,
the +0x17E m_sVisualEffect nil-pool inline store from 0x8C1758, two
CResRef::operator= 0x78AD40) while ours calls the out-of-line base ctor
??0CProjectile@@QAE@XZ (ILT 0x41d9a8 -> 0x6baa90) which constructs the
same members (CGameEffectList ctor inlining the MFC-layout CList
stores, compat CString ctor replacing the exe's inline nil-pool store,
__security_check_cookie).  Both bases run real; allocation-free in
this path per c530790's measured runs.  Stubbed on BOTH sides,
four pairs: the CGameObject base ctor (exe 0x4C7B30, ours
??0CGameObject@@QAE@XZ -- the CAIObjectType 64-vs-60-byte divergence,
c530790/row-3 precedent) and the three embedded-object ctors
(CVidPalette / CVidBitmap / IcewindCVisualEffect) whose bodies are
cross-TU video chains not under test here (see waivers).

Derived body mirrors at the post-MFC layout (exe -> ours): m_speed
+0x70 -> +0x7a = 0x14 (20), the zero-store block joins byte-granular
through the field map, the terrain table 16 bytes (exe four dwords
from [0x8A8154..0x8A8160] into +0xd0 vs ours one movups from
[0xC56490] into +0xec -- all 16 bytes verified identical in the two
binaries), m_callBackProjectile +0x7a -> +0x84 and field_182
+0x182 -> +0x1a4 -- ours loads [0xC568F4] for BOTH (the exe's
[0x851878] analog; both globals verified 0xFFFFFFFF =
CGameObjectArray::INVALID_INDEX), m_sVisualEffect +0x17e -> +0x19c
= "" through the real CString operator= (exe 0x7FCD57, ours
??4CString@@QAEAAV0@PBD@Z via ILT 0x420243 -> 0x8ffea0),
field_1C2 +0x1c2 -> +0x1e4 = 1, field_182 second store, m_bHasHeight
byte 1 (+0x16a -> +0x188), the +0x29c/29d/29e triple -> packed dword
+0x2b4 = 0x7fff0000, +0x2a0/2a1 bytes 1 -> packed word +0x2b8 =
0x101, m_animation +0x192 -> +0x1b4, m_shadow +0x196 -> +0x1b8,
+0x1c6 -> +0x1e8, +0x1d4 -> +0x1ec, +0x1de -> +0x1f8, +0x1da ->
+0x1f2, field_E6 +0xe6 -> +0x104 = 0x20000.  The nPaletteType
argument to the CVidPalette ctor comes from each side's own data
global (exe word [0x85E84A], ours word [0xC7B4BC], both verified
1 = CVidPalette::TYPE_RANGE), not a stack arg.

pdb_sizeof {'CProjectileSingleTarget': 712, 'CProjectile': 436}: a
WITH-MEMBERS derivative cannot take the single int the memberless
rows use -- the linked derived record is 712 (ti 0x1C44A) vs stale
first-wins 700 (0x88A6), and the linked base CProjectile record is
436 (0x1C439) vs stale 424; a single int leaves whichever class it
does not name on its stale record (the base flattening landed on
424: m_sound 0x100, m_sVisualEffect 0x194, m_sourceRes 0x1a0 --
exactly the mixed wrong map this case originally ran with).

Stub waivers (arg_masks / placement), none hiding a semantic diff:
- Member-offset pointer ARGS are masked, because _norm can only
  normalize whole-object pointers (this_addr/blk allocs/sentinels):
  &m_palette (exe +0x19a vs ours +0x1bc) on the CVidPalette ctor
  [0,None]; &m_bitmap (exe +0x1e2 vs ours +0x1fc) on the CVidBitmap
  ctor [0]; &m_ice (exe +0x2a2 vs ours +0x2bc) on the
  IcewindCVisualEffect ctor [0].  The latter two use a constant ret
  because 'ret': 'ecx' would record the same unnormalizable member
  pointers.  CVidPalette ctor's nPaletteType (arg1) compares
  unmasked -- both sides read their own data global (verified 1).
- ORIG-ONLY iat stub for KERNEL32 lstrlenA (slot 0x84713C): the exe's
  real CString operator= 0x7FCD57 runs and calls SafeStrlen through
  that unbound slot; the argument is the verified-empty static ""
  (0x8C5CF8) so length 0 is faithful and AssignCopy's no-alloc path
  executes for real.  ours' compat operator= (0x8ffea0) is statically
  linked and takes its own length inline -- one-sided VC6 CRT
  plumbing, recorded inline_ok and excluded (c572830/c57e030
  precedent: asymmetric CRT plumbing stubs).
- ours-only real calls with no exe counterpart (the CProjectile base
  ctor itself, CGameEffectList ctor, compat CString ctor,
  __security_check_cookie) are not stubbed at all: they run real and
  their stores land where the exe's flat inlines land -- the verdict
  is final-state bytes plus stub calls, not raw icount.

The pre-relayout KNOWN-DIVERGENCE here (exe writes m_nBlockSize = 10
at +0x96 through the list ctor's `push 0xa`; ours' old compat CList
discarded blockSize) is RESOLVED by Task 92: compat CList grew to the
MFC layout (m_nBlockSize at +0x18, stored by the ctor; m_nCount at
+0xC) and ours' base CProjectile ctor constructs the CPtrList base
with block size 10, so ours writes 10 at list+0x18 = +0xA0, exactly
where the field map puts exe +0x96 -- same resolution as rows
0x57F210/0x530790.

MEASURED (oracle emu, 2026-12-05, post-MFC-CList): EQUAL(state,layout)
-- `writes orig=198 ours=209 (kept 112/100) calls 4/4 icount 369/434`,
ret both = this (0x12000000), string lane orig=b'' ours=b''.  calls
4/4: the four stub pairs compare clean -- CGameObject ctor, CVidPalette
ctor with nPaletteType 0x1 from each side's own data global, CVidBitmap
ctor, IcewindCVisualEffect ctor -- and the one-sided lstrlenA is
inline-ok (ignored).  The kept write lists include mapped
('this', 0xa0, 4, 10) on BOTH sides (exe +0x96 -> map 0xa0; ours
list+0x18): the pre-relayout one-byte m_nBlockSize divergence is gone.
The write-seq delta is the codegen-shape story of rows 1-2 -- ours
runs a REAL out-of-line base ctor (+ CGameEffectList ctor + compat
CString operator=) where the exe inlines flat, and the compiler
reorders the derived-body zero/granularity stores -- order-only
deltas, every kept cell value-equal.

TASK 259 (2026-12-28), read again side by side: the same on both sides --
every base store of the listing (0x577EC9..0x577F63: vptr, m_nSpellLevel
+0x186, the 0x6E/0x70 words, +0x72/+0x76, +0x9A, +0xE0, +0xE6/+0xEA,
+0x16C/+0x16E/+0x170, +0x17C, +0x7A, +0x16A, +0xC4, +0xE2, the two
CResRef operator= (""), +0x15A, +0x166, +0x182) is one line of ours'
CProjectile::CProjectile (0x529490), and every derived store (0x577FA6..
0x5780D7) one line of this ctor; no branch, no loop.  Two stale fixture
points fixed: the seeds now go to each side's live offsets (ctx['off'] --
ours' offsets are the exe's since the layout converged, the hard-coded
OURS_OFF seeded padding), and the ours string entry names +0x17E (0x198
is m_animation).  New set 'seed-a5': the WHOLE object starts 0xA5, so a
zero store that one side leaves out stays visible (blk_alloc zero-fills;
'main' only proves the five seeded members), and the palette/bitmap/
visual-effect ctor receivers carry tags 0x50/0x51/0x52 (arg_dwords on the
masked receiver slot) so WHICH member each builds is compared.  Measured:
2 sets EQUAL(state,layout) -- `writes orig=198 ours=202 (kept 112/97)
calls 4/4`, string lane b''/b'', the three tagged receivers 0x50/0x51/
0x52 with nPaletteType 1 on both sides.
"""

import struct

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
    # a WITH-MEMBERS derivative: the linked codegen record is sizeof 712
    # (ti 0x1C44A) while the stale first-wins pick is 700 (0x88A6), and its
    # base CProjectile's linked record is 436 (0x1C439) vs stale 424 --
    # a single int cannot pick both, so per-class sizeofs it is.  Without
    # this the base flattens through the stale 424 fieldlist (m_sound
    # 0x100, m_sVisualEffect 0x194, m_sourceRes 0x1a0) while the derived
    # members use the linked 712 offsets (m_animation 0x1b4) -- a mixed,
    # wrong map (CProjectileSingleTarget + CProjectile are exactly the
    # pair that forced layout._pick_full_record to take a dict).
    'pdb_sizeof': {'CProjectileSingleTarget': 686, 'CProjectile': 402},
    # string lane: m_sVisualEffect is a 4-byte MFC CString on BOTH sides
    # (src/CProjectile.h:76 CString = compat/mfc_string.h single m_pchData;
    # exe nil-pool ptr at +0x17E) -- the spans narrow to the pointer store
    # itself, so the +0x182 INVALID_INDEX store and m_animation (+0x192)
    # stay in the write lists and must agree.  Task 259: the ours entry
    # said 0x198 from the days of the drifted layout; ours' live offsets
    # are the exe's now (layout.our_offsets: m_sVisualEffect 0x17E,
    # field_182 0x182, m_sourceRes 0x18A, m_animation 0x192), and reading
    # the lane at 0x198 looked at m_animation/padding -- with the object
    # pre-seeded it read 0xA5A5A5A5 as a size and reported None.
    'strings': [{'orig': 0x17E, 'ours': 0x17E,
                 'orig_span': (0x17E, 0x182), 'ours_span': (0x17E, 0x182)}],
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
    # seeds at each side's LIVE offsets (ctx['off']: ours == exe since the
    # layout converged; the old hard-coded OURS_OFF was stale and seeded
    # padding on the ours side)
    off = ctx['off'][side]
    # identical alloc order on both sides -> identical blk addresses
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # seed set: every byte of the object starts 0xA5, so a store of 0 that
    # one side leaves out stays visible (blk_alloc zero-fills, and a missing
    # zero store into zero memory is invisible); the three embedded-object
    # receivers carry 0x50/0x51/0x52 in their first dword -- arg_dwords on the
    # masked receiver slot records them, so WHICH member each ctor builds is
    # compared (per-side live offsets from ctx['off'])
    if inp.get('seed'):
        live = ctx['off'][side]
        m.set_this(0, b'\xa5' * CASE['this_size'])
        for name, tag in (('m_palette', 0x50), ('field_1E2', 0x51),
                          ('m_visualEffect', 0x52)):
            m.set_this(live[name], struct.pack('<I', tag))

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
                'arg_masks': [0, None], 'arg_dwords': {0: [0]}})
    m.add_stub({'name': 'CVidBitmap::CVidBitmap', 'kind': 'code',
                'addr': addrs['bm_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                # this = &m_bitmap member slot, same member-offset story as
                # the palette ctor; 'ret': 'ecx' would record that same
                # unnormalizable pointer, so the stub returns a constant
                'arg_masks': [0], 'arg_dwords': {0: [0]}})
    m.add_stub({'name': 'IcewindCVisualEffect::IcewindCVisualEffect',
                'kind': 'code',
                'addr': addrs['ice_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                # this = &m_ice member slot, same member-offset story as
                # the bitmap ctor
                'arg_masks': [0], 'arg_dwords': {0: [0]}})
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
    # the whole object 0xA5 before the ctor runs: every zero store must land
    # on both sides, and the palette/bitmap/visual-effect ctor receivers are
    # told apart by their tags
    'seed-a5': dict(seed=0xA5),
}
