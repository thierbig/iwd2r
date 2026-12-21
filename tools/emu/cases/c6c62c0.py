"""7103168 CGameAnimationTypeCharacter::CalculateGCBoundsRect.

CalculateGCBoundsRect(CRect& rGCBounds, const CPoint& pos, const CPoint&
ptReference, LONG posZ, LONG nWidth, LONG nHeight), thiscall, `ret 0x18`
(6 stack arguments).  Ours src/CGameAnimationTypeCharacter.cpp:753; direction +0x1426, extend
test BYTE +0x143D.  No MIRROR_BAM global read (92-byte exe body, 0x6C62C0-
0x6C631B).  Finding: the port gated the mirror arm with `MIRROR_BAM &&`
too, caught by s03-extend-mirror/s04/s06 (exe mirrors with MIRROR_BAM=0)
and fixed in src/CGameAnimationTypeCharacter.cpp.

Fixture: this block sized max(this_size, ours PDB end) with fields planted
through ctx['off'] (exe header offsets vs our build PDB), the output CRect
poisoned with 0xCC so all four stores are observed, and pos/ptReference/
posZ/nWidth/nHeight varied over both signs, zero sizes and 32-bit edges.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacter::CalculateGCBoundsRect',
    'short': 'Character::GCBoundsRect',
    'exe': 0x6c62c0,
    'ours': '?CalculateGCBoundsRect@CGameAnimationTypeCharacter@@UAEXAAVCRect@@ABVCPoint@@1HHH@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x1440,
    'members': ('m_currentBamDirection', 'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rfx = blk_alloc(16)
    pos = blk_alloc(8)
    ptref = blk_alloc(8)
    pz = blk_alloc(4)
    w = blk_alloc(4)
    h = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rGCBounds', rfx, 16, 'ref'), ('pos', pos, 8, 'ref'),
                 ('ptReference', ptref, 8, 'ref'), ('posZ', pz, 4, 'val'),
                 ('nWidth', w, 4, 'val'), ('nHeight', h, 4, 'val')])
    m.set_arg('rGCBounds', 0, b'\xCC' * 16)
    m.set_arg('pos', 0, struct.pack('<ii', inp['px'], inp['py']))
    m.set_arg('ptReference', 0, struct.pack('<ii', inp['rx'], inp['ry']))
    m.set_arg('posZ', 0, struct.pack('<i', inp['posz']))
    m.set_arg('nWidth', 0, struct.pack('<i', inp['w']))
    m.set_arg('nHeight', 0, struct.pack('<i', inp['h']))
    m.set_this(off['m_currentBamDirection'], struct.pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'], struct.pack('<B', inp['test'] & 0xFF))
    return m


SETS = {'s01-no-mirror': {'px': 100, 'py': 200, 'rx': 20, 'ry': 30, 'posz': 5, 'w': 64, 'h': 48, 'dir': 2, 'test': 15}, 's02-equal-boundary': {'px': 100, 'py': 200, 'rx': 20, 'ry': 30, 'posz': 5, 'w': 64, 'h': 48, 'dir': 15, 'test': 15}, 's03-extend-mirror': {'px': 11, 'py': 13, 'rx': 3, 'ry': 5, 'posz': 7, 'w': 101, 'h': 103, 'dir': 16, 'test': 15}, 's04-negative-mirror': {'px': -100, 'py': -200, 'rx': 50, 'ry': 70, 'posz': -9, 'w': 32, 'h': 16, 'dir': 16, 'test': 15}, 's05-zero': {'px': 0, 'py': 0, 'rx': 0, 'ry': 0, 'posz': 0, 'w': 0, 'h': 0, 'dir': 0, 'test': 0}, 's06-edge': {'px': 2147483647, 'py': -2147483647, 'rx': 1, 'ry': -1, 'posz': 1, 'w': 1, 'h': -1, 'dir': 1, 'test': 0}}
