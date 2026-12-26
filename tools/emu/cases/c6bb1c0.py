"""7057856 CGameAnimationTypeMonsterQuadrant::CalculateGCBoundsRect.

CalculateGCBoundsRect(CRect& rGCBounds, const CPoint& pos, const CPoint&
ptReference, LONG posZ, LONG nWidth, LONG nHeight), thiscall, `ret 0x18`
(6 stack arguments).  Ours src/CGameAnimationTypeMonsterQuadrant.cpp:323; direction +0x44C,
extend test BYTE +0x452, BOOL m_bExtendDir +0x458, MIRROR_BAM global.
The mirror arm is (!m_bExtendDir || MIRROR_BAM) && direction > extendTest.

Fixture: this block sized max(this_size, ours PDB end) with fields planted
through ctx['off'] (exe header offsets vs our build PDB), the output CRect
poisoned with 0xCC so all four stores are observed, and pos/ptReference/
posZ/nWidth/nHeight varied over both signs, zero sizes and 32-bit edges.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterQuadrant::CalculateGCBoundsRect',
    'short': 'Quadrant::GCBoundsRect',
    'exe': 0x6bb1c0,
    'ours': '?CalculateGCBoundsRect@CGameAnimationTypeMonsterQuadrant@@UAEXAAVCRect@@ABVCPoint@@1HHH@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterQuadrant',
    'this_size': 0x470,
    'members': ('m_currentBamDirection', 'm_extendDirectionTest', 'm_bExtendDir'),
    'field_mapped': True,
    'extra': {'mirror_orig': 9408020, 'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA')},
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
    m.uc.mem_write(addrs['mirror_' + side], struct.pack('<I', inp['mirror']))
    m.set_this(off['m_bExtendDir'], struct.pack('<I', inp['extend']))
    m.set_this(off['m_currentBamDirection'], struct.pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'], struct.pack('<B', inp['test'] & 0xFF))
    return m


SETS = {'s01-ext0-bam0-mirror': {'px': 11, 'py': 13, 'rx': 3, 'ry': 5, 'posz': 7, 'w': 101, 'h': 103, 'dir': 16, 'test': 15, 'extend': 0, 'mirror': 0}, 's02-ext0-bam1-mirror': {'px': 11, 'py': 13, 'rx': 3, 'ry': 5, 'posz': 7, 'w': 101, 'h': 103, 'dir': 16, 'test': 15, 'extend': 0, 'mirror': 1}, 's03-ext1-bam0-nomirror': {'px': 11, 'py': 13, 'rx': 3, 'ry': 5, 'posz': 7, 'w': 101, 'h': 103, 'dir': 16, 'test': 15, 'extend': 1, 'mirror': 0}, 's04-ext1-bam1-mirror': {'px': 11, 'py': 13, 'rx': 3, 'ry': 5, 'posz': 7, 'w': 101, 'h': 103, 'dir': 16, 'test': 15, 'extend': 1, 'mirror': 1}, 's05-ext1-bam1-equal': {'px': 100, 'py': 200, 'rx': 20, 'ry': 30, 'posz': 5, 'w': 64, 'h': 48, 'dir': 15, 'test': 15, 'extend': 1, 'mirror': 1}, 's06-ext0-bam0-below': {'px': -100, 'py': -200, 'rx': 50, 'ry': 70, 'posz': -9, 'w': 32, 'h': 16, 'dir': 2, 'test': 15, 'extend': 0, 'mirror': 0}, 's07-ext1-bam0-negative': {'px': -100, 'py': -200, 'rx': 50, 'ry': 70, 'posz': -9, 'w': 32, 'h': 16, 'dir': 16, 'test': 15, 'extend': 1, 'mirror': 0}, 's08-zero': {'px': 0, 'py': 0, 'rx': 0, 'ry': 0, 'posz': 0, 'w': 0, 'h': 0, 'dir': 0, 'test': 0, 'extend': 0, 'mirror': 0}}
