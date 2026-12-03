"""0x799C90 CUIControlButtonInventoryHistoryImage::Render(this, int) --
the inventory/history button image render.

Evidence docs/evidence/799C90.md: `mov eax,1; ret 4` -- the control
reports rendered without drawing (its image comes from the shared
interface mosaic, so per-frame render is a no-op success).  The int
argument (renderer context) is popped and ignored.  Ours
(src/CUIControlButtonInventoryHistoryImage.cpp) `return TRUE;` (marker
// 0x799C90).  returns 'u32' pins EAX==1; sets drive the ignored arg
with 0 and a nonzero value to show it never influences the result.
"""

import struct

CASE = {
    'name': 'CUIControlButtonInventoryHistoryImage::Render',
    'short': 'InventoryHistoryImage::Render',
    'exe': 0x799C90,
    'ours': '?Render@CUIControlButtonInventoryHistoryImage@@UAEHH@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('a3', a0, 4, 'val')])
    m.set_arg('a3', 0, struct.pack('<i', inp['a3']))
    return m


SETS = {
    'set1-zero':   dict(a3=0),
    'set2-neg':    dict(a3=-1),
}
