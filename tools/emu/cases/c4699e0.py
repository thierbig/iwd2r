"""0x4699E0 CGameAnimationType::GetEllipseRect(this) -> const CRect&.

Evidence docs/evidence/4699E0.md: exe `leal 0x8(%ecx), %eax; ret` (4 B) --
returns &m_rEllipse (this + 8) and reads nothing else.  Ours
(src/CGameAnimationType.cpp, `// 0x4699E0`) is `return m_rEllipse;`.  The base
class is pack(2) on both sides with static_asserts on the layout (m_rEllipse at
+8); the pointer is compared through the runner's 'ptr' normalization against
the same this-block base, so an offset drift (or returning this instead)
DIFFs.  Planted bytes at this+8 are never dereferenced.  returns 'ptr'; one
set, no writes, no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::GetEllipseRect',
    'short': 'CGameAnimationType::GetEllipseRect',
    'exe': 0x4699E0,
    'ours': ('map', '?GetEllipseRect@CGameAnimationType@@UAEABVCRect@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(8, struct.pack('<iiii', -16, -12, 16, 12))
    return m


SETS = {
    'set1-ellipse': dict(),
}
