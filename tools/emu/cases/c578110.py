"""0x578110 CProjectileSingleTarget::CProjectileSingleTarget(CResRef)
(thiscall, ret 8 -- the 8-byte CResRef comes in by value on the stack).

Vanilla (exe disasm, /tmp/t97e/578110.asm): the base CProjectile ctor
body is inlined verbatim -- the SAME body c529ce0 measured for
0x529CE0 (SEH frame; CGameObject 0x4C7B30; effect list at +0x7E built
through the 0x5371A0 thunk -> 0x7FB239 CPtrList_Construct, m_nBlockSize
10, then the CGameEffectList vtable 0x848544 restamped by the caller;
CSound 0x7A8BB0 at +0xEE; CResRef ctors 0x78A960 at +0x152/+0x15E/
+0x18A; m_sVisualEffect +0x17E = [0x8C1758] nil pool; base vtable
0x84D7B8 mid-construction; the zero-store block W +0x6E/+0x70/+0x9A/
+0xE0/+0x16C/+0x16E, D +0x72/+0x76/+0xE6/+0xEA/+0xC4/+0xE2/+0x170/
+0x15A/+0x166/+0x186, B +0x17C/+0x16A; m_callBackProjectile +0x7A = -1;
two CResRef op= 0x78AD40 from "" global 0x8C5CF8; D +0x182 = [0x851878])
-- then the derived tail: final vtable 0x850CAC at 0x578276; m_speed
W +0x70 = 0x14 (20); position/velocity dwords +0x9C..+0xCC zeroed;
m_bLimitedLifetime B +0x29D = 0; m_nLifetime W +0x29E = 0x7FFF;
operator new 0x7FC95B (0xDA) -> NULL arm je 0x578316, else CVidCell
ctor 0x7ACE50(lo, hi, FALSE=ebx/0) with the INCOMING stack args read
back from [esp+0x34]/[esp+0x38]; m_animation D +0x192 = cell, m_shadow
D +0x196 = 0; field_1D4/field_1C6 = 0; field_E6 D +0xE6 = 0x20000;
field_1DA W = 0; field_29C B = 0; field_1DE D = 1; m_terrainTable
+0xD0..+0xDC = 4 dwords from [0x8A8154..0x8A8160] (the exe's default
visible-terrain table, re-stored as dwords not a memcpy call);
m_callBackProjectile D +0x7A = [0x851878] again; m_sVisualEffect
CString op= 0x7FCD57 from ""; field_1C2 D = 1; field_182 D = [0x851878]
again; m_bHasHeight B +0x16A = 1; field_2A0/field_2A1 B = 1; eax = this,
ret 8.  NO store to +0x1D8 (per the header NOTE, 0x578110 leaves
+0x1D8/+0x1BE/+0x1D2/+0x1DC to callers).

Ours (src/CProjectileSingleTarget.cpp:71): same shape out-of-line --
implicit ??0CProjectile@@QAE@XZ base-ctor call runs the base body at
ours' shifted layout (c529ce0's mapping: list +0x88, CSound +0x10C,
m_sVisualEffect +0x1A0, m_sourceRes +0x1AC, m_callBackProjectile +0x84),
m_palette(CVidPalette::TYPE_RANGE=1) in the init list, then the derived
stores with the same constants.  Ours ALSO stores field_1D8 = 0 (the
explicit = 0 initializer, bounded ruling P4-10 in the header NOTE):
exe leaves it to the zeroed allocation, ours writes it -- same final
value (0), ours-only store counted in the write-seq shape delta.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  CGameObject::CGameObject (exe 0x4C7B30 / ours ??0CGameObject@@QAE@XZ):
    c529ce0 verbatim -- thiscall 0 args, ret 'ecx'; the exe ctor stores
    non-zero state and makes nested CAIObjectType calls with the
    exe-image literal 0x8C76C8 (CAIObjectType layout is the known
    64-vs-60-byte divergence).
  operator new (exe 0x7FC95B / ours ??2@YAPAXI@Z): cdecl 1 arg, scripted
    rets = [cell] with the SAME block address both sides (no bump_new:
    a size-driven bump would drift if the sizeof literals differ).  The
    0xDA size literal is recorded UNMASKED: CVidCell is not
    CGameObject-derived so ours' sizeof should match; a DIFF here would
    be a real finding, not noise.
  CVidCell::CVidCell (exe 0x7ACE50 / ours ??0CVidCell@@QAE@VCResRef@@H@Z):
    thiscall 3 args, pop 12, ret 'ecx'.  OUT-OF-SCOPE SUBTREE: the exe
    ctor nests CVidImage 0x7ACA60 (a 23-call subtree -- /tmp/t97e/
    7ace50.asm) and ours' nests the same CVidImage class.  Stubbing
    keeps both interiors out of scope symmetrically while the recorded
    args still pin the by-value CResRef pass-through (lo, hi, 0) --
    the exe re-reads the incoming [esp+0x34]/[esp+0x38], ours re-passes
    its incoming by-value arg -- and the receiver pins the new'd
    address.
  CVidPalette::CVidPalette (exe 0x7BEEA0 / ours): thiscall 1 arg, pop 4,
    arg_masks [0, None] + constant ret 0 -- the receiver is &m_palette,
    a member-offset pointer that differs per side (blk+0x19a vs
    blk+0x1bc) and call streams compare RAW, so it is masked; 'ecx'
    would record that same pointer as the return (c577e40 pattern).
    OUT-OF-SCOPE SUBTREE: exe SetType 0x7BEF30 (TYPE_RANGE
    arm) operator-news an RGBQUAD[256] and vcalls
    [g_pChitin->GetCurrentVideoMode()] + 0xDC -> GetTransparentColor --
    undrivable without planting the whole chitin video stack; ours'
    mirrors it (src/CVidPalette.cpp:571).  The type ARG still compares
    (exe reads word [0x85E84A] = 1 from its image, ours pushes
    TYPE_RANGE = 1 -- verified both).  Palette interior bytes stay
    zeroed-alloc on both sides (stub writes nothing), unpinned by
    symmetry.
  CVidBitmap::CVidBitmap (exe 0x7B2A40 / ours): thiscall 0 args,
    arg_masks [0] + constant ret 0 (receiver &m_bitmap, member-offset
    per side: blk+0x1e2 vs blk+0x1fc).  OUT-OF-SCOPE SUBTREE: nests
    CVidImage 0x7ACA60 too
    (/tmp/t97e/7B2A40.asm); same rationale.

Real and unwatched on both sides: the inlined base body's callees
(0x5371A0 thunk -> CPtrList_Construct, CSound ctor, CResRef
ctors/op=s, VC6 CString op= from the "" nil-pool global -- the c529ce0
set), ours' implicit ??0CProjectile@@QAE@XZ call and its inner callees,
IcewindCVisualEffect ctor 0x586A40 (ZERO calls, pure byte/dword stores:
b0=0 b1=1 b2=0 b3=0, D+4=0, D+8=0x20000 -- runs real to pin
m_visualEffect), the /GS cookie and the [esp+0x2C] EH-state stores
(stack region, dropped by keep).  ours' terrain copy may go through an
IAT memcpy; if the run shows an unhandled ours-only call there, the
c5545e0 inline_ok 'iat' fill stub pattern goes in.

The derived tail's CString op= 0x7FCD57 (NOT in c529ce0's base body --
this row is the only driver of it) runs real except one slot: it
lengthens the source with `call dword ptr [0x84713c]` = kernel32!
lstrlenA through its IAT (orig).  Unstubbed IAT slots keep their raw
bound-import values in the emulator, so the first run jumped into
stale garbage and died reading .rdata as code (UC_ERR_READ_UNMAPPED at
eip=0x8607E0, the 0xE06D7363 EH-magic dword).  ours' op= computes the
length with std::strlen which MSVC inlines -- ours imports neither
strlen nor lstrlenA -- so this is a ONE-SIDED mechanism divergence, not
a port diff: stub the orig side only, kind 'iat', inline_ok=True
(c5545e0 memset precedent, mirrored), default ret 0 (the source is
always the "" literal 0x8C5CF8, whose length is 0 in every set).
Downstream of the stub the op= stays real: AssignCopy's nil-pool
refcount is -1 so 0x7FCBF1 skips release+alloc (0 fits), the 0-byte
memcpy is the exe's own in-image 0x7EACC0 (not an IAT thunk), and the
two header stores land on already-zero nil-pool bytes.  ours' Assign
early-outs on length 0 the same way -- no writes either side, no
CList node-pool traffic.

No CList node-pool traffic on either side (ctor-stage lists stamp
state only, no nodes), so the parked mfc_list pool rewrite is out of
scope entirely.

Not driven: the operator-new NULL arm (je 0x578316).  The exe arm is
clean (eax=0 -> D +0x192 = 0, ctor skipped) but ours' new-expression
compiles a throw-on-NULL check, so a scripted 0 walks ours into CRT
throw machinery the exe never runs -- copying that asymmetry is
forbidden, and the arm is dead boilerplate in a process where operator
new never returns NULL (c5545e0 precedent).

Expected verdict EQUAL(state), not EQUAL(state,layout): kept-write SHAPE
differs (exe's inlined-and-interleaved base body + byte-granularity
IcewindCVisualEffect stores vs ours' base-ctor-call order and
dword-granularity stores -- e.g. exe's field_2A0/field_2A1 are two byte
stores where ours compiles ONE word store 0x101 at +0x2b8; ours-only
field_1D8 store; the thunk's transient 0x84EA40 stamp; compat CString
pool init), so seq_eq is out of reach by construction; every mapped
CELL ends equal (state), call streams equal after the receiver masks,
ret = this on both sides.
"""

import struct

CASE = {
    'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
    'short': 'CProjectileSingleTarget::ctor(CResRef)',
    'exe': 0x578110,
    'ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'this_size': 0x400,     # exe writes through +0x2A9; ours grows past
                            # it (base +0xA) -- 0x400 blankets both,
                            # c529ce0 precedent
    'members': ('m_callBackProjectile', 'm_effectList', 'm_sound',
                'm_sVisualEffect', 'm_sourceRes',
                # derived, exe-written tail (header comments = exe offsets)
                'm_speed', 'm_terrainTable', 'field_E6', 'm_bHasHeight',
                'm_animation', 'm_shadow', 'field_1C2', 'field_1C6',
                'field_1D4', 'field_1DA', 'field_1DE', 'field_29C',
                'm_bLimitedLifetime', 'm_nLifetime', 'field_2A0',
                'field_2A1', 'm_visualEffect'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: exe VC6 CString m_sVisualEffect (nil pool ptr at
    # +0x17E) vs ours compat CString at +0x1A0.  The member is a 4-byte
    # MFC CString on BOTH sides (compat/mfc_string.h one-store shape), so
    # the DEFAULT reaches (exe orig-4..orig+12, ours +0..+24) would
    # swallow neighbour stores the lane never ran -- exe's field_182
    # dword and ours' m_animation dword at +0x1B4 (dropped from wu while
    # orig's field-mapped 0x192->0x1B4 stayed kept => phantom state diff
    # at 0x1b4/0x1b5/0x1b7, since final_state is built from the FILTERED
    # write lists).  Explicit narrow spans, c577e40/c57e030 precedent:
    'strings': [{'orig': 0x17E, 'ours': 0x1A0,
                 'orig_span': (0x17E, 0x182),
                 'ours_span': (0x1A0, 0x1A4)}],
    'extra': {
        'base_orig': 0x4C7B30,      # frozen: CGameObject::CGameObject
        'base_ours': ('map', '??0CGameObject@@QAE@XZ'),
        'new_orig': 0x7FC95B,       # frozen: operator new
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'cell_orig': 0x7ACE50,      # frozen: CVidCell::CVidCell
        'cell_ours': ('map', '??0CVidCell@@QAE@VCResRef@@H@Z'),
        'pal_orig': 0x7BEEA0,       # frozen: CVidPalette::CVidPalette
        'pal_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
        'bmp_orig': 0x7B2A40,       # frozen: CVidBitmap::CVidBitmap
        'bmp_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
        # lstrlenA's orig-side IAT slot is NOT an 'extra' spec: ('import',
        # ...) resolves against OURS' import table only, and ours imports
        # no strlen -- build() takes the slot from the per-side pe.
    },
    'returns': 'ptr',       # mov eax, esi on both sides
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    this = blk_alloc(CASE['this_size'])
    resblk = blk_alloc(8)                  # the by-value CResRef arg
    cell = blk_alloc(0x100)                # operator-new receiver; the
                                           # stub writes nothing, so the
                                           # CVidCell interior stays
                                           # zeroed-alloc both sides

    lo, hi = struct.unpack('<II', inp['res'].encode().ljust(8, b' ')[:8])
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('res1', resblk + 4, 4, 'val'),    # pushed first, so
                 ('res0', resblk, 4, 'val')])       # res0 lands at [ESP+4]

    m.set_arg('res0', 0, struct.pack('<I', lo))
    m.set_arg('res1', 0, struct.pack('<I', hi))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    stub('CGameObject::CGameObject', addrs['base_' + side], 'thiscall',
         0, 0, ret='ecx')
    # operator new: the 0xDA size literal stays IN the record (unmasked)
    # -- a sizeof divergence would be a finding, not noise.
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0,
         rets=[cell])
    stub('CVidCell::CVidCell', addrs['cell_' + side], 'thiscall',
         3, 12, ret='ecx')
    # this = &m_palette, a member-offset pointer -- per-side blk+0x19a vs
    # blk+0x1bc can never normalize (call streams compare RAW; field_map
    # applies to writes only); nPaletteType (arg1) still compares.
    # 'ret': 'ecx' would record that same unnormalizable receiver as the
    # return, so the stub returns a constant (c577e40 pattern).
    stub('CVidPalette::CVidPalette', addrs['pal_' + side], 'thiscall',
         1, 4, default={'ret': 0}, arg_masks=[0, None])
    # this = &m_bitmap member slot, same member-offset story as the
    # palette ctor (blk+0x1e2 vs blk+0x1fc); mask arg0, constant ret.
    stub('CVidBitmap::CVidBitmap', addrs['bmp_' + side], 'thiscall',
         0, 0, default={'ret': 0}, arg_masks=[0])
    if side == 'orig':
        # one-sided: ours' std::strlen is MSVC-inlined (no import) --
        # mechanism divergence, see docstring.  The slot is read from the
        # per-side vanilla PE (ours has no strlen/lstrlenA import at all).
        slot = pe.import_slots()['kernel32.dll!lstrlenA']
        m.add_stub({'name': 'lstrlen', 'kind': 'iat',
                    'addr': slot, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})   # lstrlenA is WINAPI: it pops its
                                          # own 4-byte arg (pop 0 left the
                                          # arg stranded and the epilogue
                                          # ret'd into a stale this)
    return m


SETS = {
    # the 8-byte by-value CResRef is the only input: it flows into the
    # CVidCell ctor call (exe re-reads [esp+0x34]/[esp+0x38], ours
    # re-passes its incoming arg), recorded by the stub on both sides.
    # a1: a real area-style resref.
    'a1-ar1000':  dict(res='AR1000  '),
    # a2: all-distinct printable bytes, high bit clear -- pins the
    # exact (lo, hi) split of the pass-through.
    'a2-bytes':   dict(res='xY9?%!@#('),
    # not driven: the operator-new NULL arm (ours throws, exe doesn't --
    # see docstring).
}
