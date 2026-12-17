"""0x554B60 CVisualEffect::Render(CGameArea*, CVidMode*, int) -- the
empty override of CGameObject's Render virtual.

exe (objdump 0x554B60): `ret 0xC` -- an empty 3-arg thiscall COMDAT;
CVisualEffect contributes no drawing of its own.  ours
src/CVisualEffect.cpp (marker 0x554B60, port d77ba200c): empty body;
the declaration joins CGameObject's slot-004C virtual (CGameObject.h).

Shape: no stubs, no watches -- the function touches nothing.  this is
seeded with a stepped pattern so any stray store (ours or exe) shows
up as a memory diff; the three pointer/int arguments are distinct
non-null values so a dereference attempt faults instead of passing
silently.

MEASURED (oracle emu, 2026-12-17, fresh x86 RelWithDebInfo link of
this tree): 4/4 EQUAL -- both bodies are no-ops over identical seeded
memory.
"""

import struct

CASE = {
    'name': 'CVisualEffect::Render',
    'short': 'CVisualEffect::Render',
    'exe': 0x554B60,
    'ours': ('map', '?Render@CVisualEffect@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CVisualEffect',
    'this_size': 0x2C8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(4)
    vid = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', area, 4, 'val'),
                 ('pVidMode', vid, 4, 'val'),
                 ('a3', a3, 4, 'val')])

    m.set_this(0, bytes((i * 7 + 3) & 0xFF for i in range(size)))
    m.set_arg('pArea', 0, struct.pack('<I', inp['area']))
    m.set_arg('pVidMode', 0, struct.pack('<I', inp['vid']))
    m.set_arg('a3', 0, struct.pack('<i', inp['a3']))
    return m


W = dict(area=0x11111111, vid=0x22222222, a3=3)

SETS = {
    # ordinary values
    's1-basic': dict(W),
    # negative int, pointer args with high bits set
    's2-negative': dict(W, area=0x8A00000, vid=0x8B00000, a3=-1),
    # dword extremes
    's3-extreme': dict(W, area=0xFFFFFFFF, vid=0x80000000, a3=0x7FFFFFFF),
    # all zeros
    's4-zeros': dict(W, area=0, vid=0, a3=0),
}
