"""emu case 0x7BF020 CVidPalette::CalculateSubRanges (ours map).

void CVidPalette::CalculateSubRanges(): rebuild the subrange palettes
in place at the tail of the master palette buffer.  The exe listing
(/tmp/task132/vp1.txt, annotate output) is a pure loop nest with NO
calls: for each of the subranges it walks source entries starting at
entry 6 and writes averaged RGBQUADs starting at entry 88, reaching
dest entries 88..255 (byte span 0x160..0x3FF of the 0x400-byte
palette) and source entries up to 46; each output channel is
(src1 + src2) with the halving done by `sar ecx,1` in the exe.
Finally it stores m_bSubRangesCalculated (this+0x18) = 1 as a dword.
Ours (src/CVidPalette.cpp CalculateSubRanges) expresses the same
walk with 6x21 averaged entries into dest 88..255 and the same
final BOOL store.  The whole 0x400-byte palette buffer is pre-seeded
with a deterministic pattern per set so any src/dest misindexing
lands on a compared store with different data.

No stubs: the exe function makes no calls at all.
"""

import struct

# exe listing literals (/tmp/task132/vp1.txt, 0x7BF020).
EXE_PAL_OFF = 0x8     # m_pPalette (RGBQUAD*)
EXE_ENTRIES_OFF = 0xC # m_nEntries (dword count)
EXE_TYPE_OFF = 0x14   # m_nType (WORD)
EXE_SUB_OFF = 0x18    # m_bSubRangesCalculated, final dword store of 1

# ours: PDB-read in build() and asserted against these exe literals.
OURS_EXPECTED = (EXE_PAL_OFF, EXE_ENTRIES_OFF, EXE_TYPE_OFF, EXE_SUB_OFF)

CASE = {
    'name': 'CVidPalette::CalculateSubRanges',
    'short': 'subrange palette rebuild: averaged entries into dest '
             '88..255 of the master buffer, m_bSubRangesCalculated=1',
    'exe': 0x7BF020,
    'ours': ('map', '?CalculateSubRanges@CVidPalette@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {},
    'returns': 'void',
}

_OURS = {}


def _vp_offsets(side, pe):
    """CVidPalette member offsets, ours PDB-read with asserts."""
    if side not in _OURS:
        if side == 'orig':
            _OURS[side] = OURS_EXPECTED
        else:
            from pathlib import Path
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            offs = layout.our_offsets(pdb, 'CVidPalette')
            got = (offs['m_pPalette'][0], offs['m_nEntries'][0],
                   offs['m_nType'][0], offs['m_bSubRangesCalculated'][0])
            assert got == OURS_EXPECTED, \
                'CVidPalette offsets drift vs exe: %s' % (got,)
            _OURS[side] = got
    return _OURS[side]


def _pal_dword(seed, i):
    """Deterministic per-index fixture dword (identical both sides)."""
    if seed == 0:
        return 0
    if seed == 2:
        return 0xFFFFFFFF
    return (0x1F2E3D4C + i * 0x04040404) & 0xFFFFFFFF


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO  # per side: identical fixture addresses both sides
    pal_off, entries_off, type_off, sub_off = _vp_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    pal = blk_alloc(0x400)    # full master buffer: src entries 6..46,
                              # dest writes reach byte 0x3FF exactly

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    for i in range(0x100):
        m.uc.mem_write(pal + i * 4,
                       struct.pack('<I', _pal_dword(inp['seed'], i)))

    m.set_this(pal_off, struct.pack('<I', pal))
    m.set_this(entries_off, struct.pack('<I', 0x100))
    m.set_this(type_off, struct.pack('<H', 1))   # TYPE_RESOURCE
    m.set_this(sub_off, struct.pack('<I', 0))    # must end as 1
    return m


SETS = {
    # distinct nonzero dword per palette entry: any misindexing diffs.
    'baseline': dict(seed=1),
    # all-zero palette: averaged results must stay zero, flag still set.
    'zeros': dict(seed=0),
    # all-0xFF palette: halving saturation pinned ((0xFF+0xFF)>>1=0xFF).
    'maxes': dict(seed=2),
}
