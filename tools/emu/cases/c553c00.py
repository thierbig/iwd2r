"""Differential case for CVisibilityMap::IsTileVisible (exe 0x553C00).

exe shape (listing, thiscall ret 4, BOOLEAN in al):
  nIndex = [esp+4]; if nIndex < 0 (jl 0x553C1D) or
  nIndex >= [this+0xA] (cmp/jge) -> xor al,al / ret 4
  in range: al = m_pMap[nIndex] ([ecx]+eax), and al, 0x3F
  (VISIBILITY_MASK), neg/sbb/neg -> 1 if any mask bit set.

Ours (src/CVisibility.cpp:1279) is the same range check + mask.  The exe
reads VISIBILITY_MASK as the immediate 0x3F; ours reads the static const
BYTE from .data, so a wrong constant value would still show up as a ret
DIFF on the partial-bit sets.

Fixture notes:
- this = 0x5C-byte CVisibilityMap; fields read: m_pMap (+0 exe) and
  m_nMapSize (+0xA exe), ours-side offsets from the build PDB.
- the map block is a 16-byte heap page seeded per set; m_nMapSize = 16.
- no calls, no stubs; sets cover both in-range arms (mask bits set,
  clear, and EXPLORED-only 0x40) plus negative / ==size / >>size indices.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVisibilityMap::IsTileVisible',
    'short': 'CVisibilityMap::IsTileVisible',
    'exe': 0x553C00,
    'ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x5C,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}

MAP_SIZE = 16


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, 'CVisibilityMap')
        map_off = offs['m_pMap'][0]
        size_off = offs['m_nMapSize'][0]
    else:
        map_off, size_off = 0x0, 0xA

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nIndex', blk_alloc(4), 4, 'val')])
    m.set_arg('nIndex', 0, struct.pack('<i', inp['index']))

    page = blk_alloc(MAP_SIZE)
    for off, val in inp['pages']:
        m.uc.mem_write(page + off, bytes([val]))
    m.uc.mem_write(this + map_off, struct.pack('<I', page))
    m.uc.mem_write(this + size_off, struct.pack('<i', MAP_SIZE))
    return m


def _s(name, index, pages):
    return {'name': name, 'index': index, 'pages': tuple(pages)}


SETS = {
    # in-range, all mask bits set -> TRUE
    'vis-in-range-set': _s('mid', 5, [(5, 0xFF)]),
    # in-range, byte clear -> FALSE
    'vis-in-range-clear': _s('zero', 5, [(5, 0x00)]),
    # in-range, only the EXPLORED bit (0x40, above VISIBILITY_MASK) -> FALSE
    'vis-explored-only': _s('explored', 5, [(5, 0x40)]),
    # boundary: index 0 set, index size-1 set -> TRUE both
    'vis-boundary-0': _s('first', 0, [(0, 0x3F)]),
    'vis-boundary-last': _s('last', MAP_SIZE - 1, [(MAP_SIZE - 1, 0x01)]),
    # out of range low / == size / far past -> FALSE
    'vis-neg-index': _s('neg', -1, [(5, 0xFF)]),
    'vis-at-size': _s('atsize', MAP_SIZE, [(5, 0xFF)]),
    'vis-far-past': _s('far', 0x7FFFFFFF, [(5, 0xFF)]),
}
