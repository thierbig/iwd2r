"""emu case 0x7BF7D0 CVidPalette::SetRange (ours 0x8426C0).

void CVidPalette::SetRange(USHORT nRange, USHORT nValue, CVidBitmap&
bmpMasterPalette): assert m_nType == TYPE_RANGE (exe compares the
WORD at this+0x14 against 1; mismatch -> CUtil::UtilAssert and never
returns), store m_rangeColors[nRange] = (BYTE)nValue (this+0x1C table,
7 entries), Demand the master palette's CResBitmap (this = [bmp+0xA4]),
then for i in 0..11 call bmp.GetPixelColor(out, i, nValue, 1) with
out = m_pPalette + nRange*48 + 0x10 advancing by 4, Release the res,
and finally clear m_bSubRangesCalculated (this+0x18 = 0).  Source
parity verified arm-for-arm (exe /tmp/task97-nsb9h/exe-7BF7D0.txt,
ours /tmp/task97-nsb9h/ours-8426C0.txt).

Second read (2026-12-30): the whole function listed again
(0x7BF7D0-0x7BF860) against ours (0x885670..0x8856EB) and the source
(src/CVidPalette.cpp:848): same, instruction for instruction -- type
check, byte store before Demand, out = m_pPalette + nRange*48 + 0x10,
twelve GetPixelColor calls (signed `cmp esi,0xc; jl`, counter and out
pointer never reset early), Release on the re-read [bmp+0xA4], the
DWORD clear, `ret 0xc`.  The first note named the asserted constant
TYPE_RESOURCE; 1 is TYPE_RANGE (TYPE_RESOURCE is 0, and the exe's
assert string at 0x8BD710 reads "m_nType == TYPE_RANGE") -- a naming
slip only, both sides compare against 1.  Set 'assert-type0' added:
TYPE_RESOURCE is refused exactly like 2.  Coverage over the sets: 8 of
9 blocks; the one missed is 0x7BF7FB, the `add esp,0x10` right after
the noreturn UtilAssert.

Not tested: the bodies of Demand, GetPixelColor (the RGBQUAD it writes
through the out pointer is not modelled; the twelve out pointers are
compared as call arguments) and Release; nRange >= 7 (both sides store
past m_rangeColors[7] and walk past the palette -- the exe has no
guard and none was added).

Waivers (both sides listing-verified):

1. Assert-arm source metadata: on the m_nType != 1 arm the exe pushes
   UtilAssert(0, 0x8BD710, 0x8BD6E0, 0x3A6) (line/file/expr literals,
   0x7BF7E5-0x7BF7F6) while ours pushes (0, 0xC777CC, 0xC77784, 0x34D)
   (0x84273E..).  Line numbers and string-literal addresses are source
   metadata that differ by construction between independently compiled
   sources; the stub is noreturn on both sides with arg_masks
   [0, 0, 0, None] (raw cdecl args: [line, exprStr, fileStr, 0] --
   0x7BF7F1 push 0x3a6 first) so the termination zeroes the line and
   string-literal slots and compares arg3 full width.  The BEHAVIOR --
   assert iff m_nType != 1, proceed iff == 1, no further stores on the
   assert path -- is pinned by the sets.
2. Ours' arg-slot reuse: ours reuses the nRange stack slot [ebp+8] as
   the count local (write 0x842703, re-read 0x842708); the exe keeps
   its args at [esp+0x18..0x20].  Inert under the contract: callee
   stack args are pushed copies, not the tracked arg block.  Precedent
   c431140 waiver 9 / c7b0980 waiver 2.
3. CResBitmap::Demand (exe 0x77EC60 / ours map ?Demand@CResBitmap@@
   QAEPAXXZ), CVidBitmap::GetPixelColor (exe 0x7B2F60 / ours
   ?GetPixelColor@CVidBitmap@@QAEHAAURGBQUAD@@HHH@Z) and CResBitmap::
   Release (exe 0x77F190 / ours ?Release@CResBitmap@@QAEHXZ) are
   stubbed on both sides: the real functions walk the demanded bitmap
   resource's pixel data, which the fixture does not model.  The
   this-pointers ([bmp+0xA4] CResBitmap; bmp for GetPixelColor) and
   GetPixelColor's args (out RGBQUAD*, i, nValue, 1) are compared full
   width; identical blk_alloc order gives identical fake addresses.
   GetPixelColor's out-RGBQUAD write is callee behavior (stubbed, no
   writes); SetRange's own tracked writes are the m_rangeColors byte
   and m_bSubRangesCalculated only.
4. USHORT argument masking: exe `and eax,0xffff` / `and ebx,0xffff`
   (0x7BF80A / 0x7BF82A) vs ours movzx word loads -- same 16-bit
   masking of the GG parameters; set 'arg-garbage-upper' seeds garbage
   in the upper halves of both args and the recorded callee args still
   match.
5. this_size 0x24 is the covered-size choice: m_rangeColors spans
   0x1C..0x22 (PDB size 7), padded to the 4-byte alignment.  Ours'
   CVidPalette offsets are PDB-read in build() and asserted equal to
   the exe literals m_pPalette 0x8, m_nType 0x14, m_bSubRangesCalculated
   0x18, m_rangeColors 0x1C (no vptr on either side; both listings
   agree).
"""

import struct

# exe listing literals (/tmp/task97-nsb9h/exe-7BF7D0.txt).
EXE_PAL_OFF = 0x8     # m_pPalette (RGBQUAD*)
EXE_TYPE_OFF = 0x14   # m_nType, WORD, compared against 1 (TYPE_RANGE)
EXE_SUB_OFF = 0x18    # m_bSubRangesCalculated, cleared at the end
EXE_RC_OFF = 0x1C     # m_rangeColors[7], byte store at [nRange]
EXE_DEMAND = 0x77EC60
EXE_GETPIX = 0x7B2F60
EXE_RELEASE = 0x77F190
EXE_ASSERT = 0x780C00

# ours: PDB-read in build() and asserted against these exe literals.
OURS_EXPECTED = (EXE_PAL_OFF, EXE_TYPE_OFF, EXE_SUB_OFF, EXE_RC_OFF)

CASE = {
    'name': 'CVidPalette::SetRange',
    'short': 'range-colors byte store from the master palette bitmap '
             '(assert m_nType==TYPE_RANGE, 12x GetPixelColor walk, '
             'm_bSubRangesCalculated cleared)',
    'exe': 0x7BF7D0,
    'ours': ('map', '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'demand_orig': EXE_DEMAND,
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'getpix_orig': EXE_GETPIX,
        'getpix_ours': ('map',
                        '?GetPixelColor@CVidBitmap@@QAEHAAURGBQUAD@@HHH@Z'),
        'release_orig': EXE_RELEASE,
        'release_ours': ('map', '?Release@CResBitmap@@QAEHXZ'),
        'assert_orig': EXE_ASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}

_OURS = {}


def _vp_offsets(side, pe):
    """CVidPalette member offsets, ours PDB-read with asserts (waiver 5)."""
    if side not in _OURS:
        if side == 'orig':
            _OURS[side] = OURS_EXPECTED
        else:
            from pathlib import Path
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            offs = layout.our_offsets(pdb, 'CVidPalette')
            got = (offs['m_pPalette'][0], offs['m_nType'][0],
                   offs['m_bSubRangesCalculated'][0],
                   offs['m_rangeColors'][0])
            assert got == OURS_EXPECTED, \
                'CVidPalette offsets drift vs exe: %s' % (got,)
            assert offs['m_rangeColors'][1] == 7
            _OURS[side] = got
    return _OURS[side]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO  # per side: identical fixture addresses both sides
    pal_off, type_off, sub_off, rc_off = _vp_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    pal = blk_alloc(0x180)    # m_pPalette target (8 subrange palettes)
    bmp = blk_alloc(0xA8)     # CVidBitmap fixture, only +0xA4 is read
    resbmp = blk_alloc(8)     # CResBitmap* at [bmp+0xA4]

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nRange', blk_alloc(4), 4, 'val'),
                 ('nValue', blk_alloc(4), 4, 'val'),
                 ('bmp', blk_alloc(4), 4, 'val')])
    m.set_arg('nRange', 0, struct.pack('<I', inp['range']))
    m.set_arg('nValue', 0, struct.pack('<I', inp['value']))
    m.set_arg('bmp', 0, struct.pack('<I', bmp))

    m.set_this(pal_off, struct.pack('<I', pal))
    m.set_this(type_off, struct.pack('<H', inp['type']))
    m.set_this(sub_off, struct.pack('<I', 1))    # seed: must be cleared
    m.set_this(rc_off, bytes((0x77,) * 7))       # seed: entry overwritten
    m.uc.mem_write(bmp + 0xA4, struct.pack('<I', resbmp))

    # UtilAssert is noreturn on both sides; raw cdecl args are
    # [line, exprStr, fileStr, 0] -- the line/string literals are source
    # metadata (waiver 1), arg3 compared full width.
    assert_masks = [0, 0, 0, None]
    if side == 'orig':
        m.add_stub({'name': 'CResBitmap::Demand', 'kind': 'code',
                    'addr': addrs['demand_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [0]})
        m.add_stub({'name': 'CVidBitmap::GetPixelColor', 'kind': 'code',
                    'addr': addrs['getpix_orig'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16, 'rets': [0]})
        m.add_stub({'name': 'CResBitmap::Release', 'kind': 'code',
                    'addr': addrs['release_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [0]})
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['assert_orig'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'noreturn': True,
                    'arg_masks': assert_masks})
    else:
        m.add_stub({'name': 'CResBitmap::Demand', 'kind': 'code',
                    'addr': addrs['demand_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [0]})
        m.add_stub({'name': 'CVidBitmap::GetPixelColor', 'kind': 'code',
                    'addr': addrs['getpix_ours'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16, 'rets': [0]})
        m.add_stub({'name': 'CResBitmap::Release', 'kind': 'code',
                    'addr': addrs['release_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [0]})
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['assert_ours'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'noreturn': True,
                    'arg_masks': assert_masks})
    return m


SETS = {
    # baseline: range 2 of 7, value 5; the out pointers walk
    # pal + 2*48 + 0x10 .. +0x2C and m_bSubRangesCalculated clears.
    'baseline': dict(range=2, value=5, type=1),
    # first and last valid table entries.
    'range0': dict(range=0, value=3, type=1),
    'range6': dict(range=6, value=1, type=1),
    # value 0: store of 0x00.
    'value0': dict(range=4, value=0, type=1),
    # value 0xFF: byte-width store pinned (bl only).
    'value255': dict(range=1, value=0xFF, type=1),
    # garbage upper halves on both USHORT args: exe and-eq-0xffff vs
    # ours movzx -- recorded callee args must match (waiver 4).
    'arg-garbage-upper': dict(range=0xABCD0003, value=0x98760007, type=1),
    # m_nType != 1: both sides terminate at CUtil::UtilAssert with no
    # stores at all (waiver 1).
    'assert-flag': dict(range=2, value=5, type=2),
    # m_nType == 0 (TYPE_RESOURCE): refused exactly like 2 -- the check
    # is == 1, not != 2.
    'assert-type0': dict(range=2, value=5, type=0),
}
