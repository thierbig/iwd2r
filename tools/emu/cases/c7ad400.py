"""0x7AD400 CVidCell::DeleteRangeAffects(USHORT nRangeId) -- one range's tint/add/light frees.

exe (0x7AD400): `cmp si, word ptr [0x85E84E]` (NUM_RANGES == 7, 16-bit
compare, 0x7AD405); below -> 0x7AD42A, above -> UtilAssert 0x780C00
(push 0 / 0x8BACC0 / 0x8BAC90 / line 0x27B == 635 == ours' __LINE__,
0x7AD411-0x7AD427).  0x7AD42A `and esi, 0xffff`
masks the index, then three guard/delete/zero walks over
[this + esi*4 + 0x38] pRangeTints[nRangeId] (0x7AD430),
+0x5C pRangeAdds (0x7AD449), +0x80 pRangeLights (0x7AD462):
nonnull -> push; operator delete 0x7FC984; store 0.  The aRange*Periods
bytes are NOT touched (unlike DeleteResPaletteAffects 0x7AD3A0, which
zeroes period [0]).  cdecl ret 4.

Ours (src/CVidCell.cpp DeleteRangeAffects, marked #binary-identical):
UTIL_ASSERT(nRangeId < CVidPalette::NUM_RANGES) then the same three
walks.  UtilAssert is stubbed name-matched on both sides with all four
source-position args masked (line literal / string blob addresses
differ per image) and NORETURN: the exe's real 0x780C00 formats a
message and would return, but ours' UTIL_ASSERT is __declspec(noreturn)
(call 0x4069ec followed by bare int3 padding at 0x81F2AA-0x81F2AB), so
a returning stub walks ours into the trap -- both sides instead end AT
the assert call, which the termination comparison covers (same stub
name, equal masked args).  operator delete is stubbed name-matched
(exe 1-arg 0x7FC984, ours sized ??3@YAXPAXI@Z) so the freed pointers
compare by value through deterministic blk allocation.

Offsets: exe side pins the walk/period offsets from the disassembly
above; ours side resolves &CVidCell::m_paletteAffects live from the
build PDB (layout.our_offsets, the CVidCell class -- ours' CVidImage
is a DIFFERENT class whose m_paletteAffects sits at +40 and seeding
from it leaves ours' real slots at +44 all null, an invisible-to-
EQUAL(state) vacuous run) and adds the CVIDIMG_PALETTEAFFECT strides
(src/CVidPalette.h: pRangeTints +0x0C, aRangeTintPeriods +0x28,
pRangeAdds +0x30, aRangeAddPeriods +0x4C, pRangeLights +0x54,
aRangeLightPeriods +0x70) -- the same strides the exe image carries
(0x38-0x2C == 0x0C etc.).

Sets cover: a valid range with all three pointers live (3 frees, slots
zeroed, period bytes intact -- pinning the no-period-zeroing shape);
an all-null range (no calls, nothing written); a mixed range (2 frees,
the null slot stays null); the out-of-range assert with nRangeId == 7
(UtilAssert fires on BOTH sides and the run ends at the call --
noreturn termination compared equal); and the 16-bit truncation set
nRangeId == 0x10003 (si == 3 passes the assert compare on both sides,
the walk uses 3 -- neither side asserts); the last range 6.
Second read (2026-12-29): listing 0x7AD400-0x7AD483 against the source
start to end: same. The assert's four arguments were all masked; the
expression text ("nRangeId < CVidPalette::NUM_RANGES") and the last 0
are compared now. NOT TESTED: the line number (exe 635, ours' own
__LINE__) and the file path (build paths differ), both masked by design.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVidCell::DeleteRangeAffects',
    'short': 'VidCell::DelRangeAffects',
    'exe': 0x7AD400,
    'ours': ('map', '?DeleteRangeAffects@CVidCell@@QAEXG@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# exe CVidCell offsets, pinned from 0x7AD400's own disassembly and the
# DeleteResPaletteAffects 0x7AD3A0 period stores.
EXE_OFF = dict(tints=0x38, tintp=0x54, adds=0x5C, addp=0x78,
               lights=0x80, lightp=0x9C)
# CVIDIMG_PALETTEAFFECT strides (src/CVidPalette.h), added to the live
# ours-side base of m_paletteAffects.
TYP = dict(tints=0x0C, tintp=0x28, adds=0x30, addp=0x4C,
           lights=0x54, lightp=0x70)


def _off(side, pe):
    if side == 'orig':
        return dict(EXE_OFF)
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    pa = layout.our_offsets(pdb, 'CVidCell')['m_paletteAffects'][0]
    return {k: pa + v for k, v in TYP.items()}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    p1 = blk_alloc(0x10)
    p2 = blk_alloc(0x10)
    p3 = blk_alloc(0x10)
    rid = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nRangeId', rid, 4, 'val')])
    m.uc.mem_write(rid, p('<I', inp['rid']))

    off = _off(side, pe)
    # period bytes seeded nonzero: neither side may zero them here.
    for k in ('tintp', 'addp', 'lightp'):
        m.uc.mem_write(this + off[k] + inp['idx'], p('<B', 0x5A))
    live = dict(tints=p1, adds=p2, lights=p3)
    for k in ('tints', 'adds', 'lights'):
        val = live[k] if inp['live'][k] else 0
        m.uc.mem_write(this + off[k] + 4 * inp['idx'], p('<I', val))

    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                # line literal / string blob addresses differ per image;
                # exe returns in reality, ours is noreturn (int3 padding
                # 0x81F2AA) -- end both sides at the call (fix 3)
                # second read: the expression text and the last 0 are the
                # same claim on both sides; only the line number (635 there,
                # ours' own __LINE__) and the file path differ by design
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [False, False, True, False],
                'noreturn': True})
    return m


def _s(rid, idx, tints=True, adds=True, lights=True):
    return dict(rid=rid, idx=idx,
                live=dict(tints=tints, adds=adds, lights=lights))


SETS = {
    'del_r2': _s(2, 2),
    'del_r0_null': _s(0, 0, tints=False, adds=False, lights=False),
    'del_mixed': _s(5, 5, adds=False),
    'assert_rid7': _s(7, 7),
    'mask_high': _s(0x10003, 3),
    # second read: the last range before the assert bound (cmp si, 7)
    'del_r6': _s(6, 6),
}
