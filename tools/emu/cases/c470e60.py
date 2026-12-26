"""Emulation case for exe CGameArea::IncrHeightDynamic 0x470E60.

Bumps the dynamic-height nibble for the grid cell under point.  Listing
(tmp/t122/470E60.txt) vs ours' src/CGameArea.cpp:3443:

- `mov esi,[esp+8]` 0x470e61 = &point (CPoint {x@0, y@4}, `ret 4`
  0x470eae -- one pushed arg, callee cleans).
- `mov edx,[esi+4]` 0x470e65 = point.y; y/12 via imul 0x2AAAAAAB
  0x470e68-0x470e6f, `shr eax,0x1f; add edx,eax` 0x470e71-0x470e76 sign
  fixup (truncation toward zero).
- `imul edi,[ecx+0x852]` 0x470e7d -- times m_search.m_GridSquareDimensions.cx
  (CSearchBitmap+0xE6, m_search at 0x76C).
- `mov ecx,[ecx+0x8b8]` 0x470e84 -- m_visibility.m_pDynamicHeight
  (CVisibilityMap+0x58, m_visibility at 0x860).
- x/16 via `cdq; and edx,0xf; add eax,edx; sar eax,4` 0x470e8a-0x470e90
  (same toward-zero idiom), `add eax,edi` 0x470e93, then index/2 via
  `cdq; sub eax,edx; sar eax,1` 0x470e95-0x470e98 -- the /2 must truncate
  toward zero for a negative odd sum (ours' C `/` does too).
- `mov al,[ecx]` 0x470e9c; `mov dl,al; and dl,0xf0; cmp dl,0xf; jae`
  0x470e9e-0x470ea8 -- since byte&0xF0 is a multiple of 16, `jae 0xf`
  skips whenever the high nibble is nonzero; else `add al,0x10; mov
  [ecx],al` 0x470eaa-0x470eac (byte store, wraps only when unreachable:
  high nibble 0 means <= 0x0F+0x10).

ours' `if ((p[index] & 0xF0) < 0xF)` is the same predicate in int
arithmetic (BYTE promotes 0..255, so < 0xF means == 0), and `+= 16`
matches `add al,0x10`.  ours' build has no calls -- pure computation on
both sides, no stubs.

Conventions:
1.  Fields: exe literals m_GridSquareDimensions.cx 0x852,
    m_pDynamicHeight 0x8B8; ours' live PDB offsets asserted via
    layout.nested_offset (CGameArea -> m_search -> m_GridSquareDimensions;
    CGameArea -> m_visibility -> m_pDynamicHeight).
2.  The fixture plants m_pDynamicHeight at height blob + 0x400 so the
    negative-index sets stay inside the blob (the exe/ours index is a
    raw byte offset from the pointer; negative sums are reachable with
    negative point coordinates and are exercised, not avoided).
3.  Set target bytes are planted at the Python-computed index
    (C-truncating division helper); the rest of the buffer is 0x55
    (high nibble set -> skip) so an index mismatch shows as a 0x55 read
    or a stray write, not a plausible value.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/t122/470E60.txt)
EXE_CX = 0x852
EXE_PDH = 0x8B8

CASE = {
    'name': 'CGameArea::IncrHeightDynamic',
    'short': 'IncrHeightDynamic bumps the cell nibble',
    'exe': 0x470E60,
    'ours': 'CGameArea::IncrHeightDynamic',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {},
}


def cdiv(a, b):
    """C truncating division (Python // floors negatives)."""
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def index_of(cx, x, y):
    return cdiv(cx * cdiv(y, 12) + cdiv(x, 16), 2)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    pt = blk_alloc(8)            # CPoint {x, y}
    heights = blk_alloc(0x800)   # dynamic-height buffer
    base = heights + 0x400       # planted m_pDynamicHeight

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('point', pt, 8, 'ref')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cx = layout.nested_offset(pdb, 'CGameArea',
                                  ('m_search', 'm_GridSquareDimensions'))
        pdh = layout.nested_offset(pdb, 'CGameArea',
                                   ('m_visibility', 'm_pDynamicHeight'))
        assert cx == EXE_CX, cx
        assert pdh == EXE_PDH, pdh
    else:
        cx, pdh = EXE_CX, EXE_PDH

    m.uc.mem_write(this + cx, pack('<i', inp['cx']))
    m.uc.mem_write(this + pdh, pack('<I', base))
    m.uc.mem_write(pt, pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(heights, b'\x55' * 0x800)
    idx = index_of(inp['cx'], inp['x'], inp['y'])
    m.uc.mem_write(base + idx, pack('<B', inp['cell']))
    return m


W = dict(cx=32, x=33, y=100, cell=0x00)

SETS = {
    # 129*? -> (32*8 + 2)/2 = 129: cell 0x00 -> 0x10
    'plain': dict(W),
    # high nibble already set: skipped, byte unchanged
    'nibble-set': dict(W, cell=0x10),
    # 0xFF: skipped -- pins the full-byte read (not a nibble store)
    'byte-ff': dict(W, cell=0xFF),
    # zero point: index 0
    'zero-point': dict(W, x=0, y=0, cell=0x0F),
    # negative y and negative x/16: y=-25 -> -2, x=-33 -> -2,
    # 32*(-2)+(-2) = -66, /2 = -33 -- negative index lands at base-33
    'neg-even': dict(W, x=-33, y=-25, cell=0x00),
    # odd negative sum truncates toward zero: cx=45, y=-13 -> -1,
    # x=8 -> 0, -45/2 = -22 (floor would be -23)
    'neg-odd': dict(W, cx=45, x=8, y=-13, cell=0x00),
}
