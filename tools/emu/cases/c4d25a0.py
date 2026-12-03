"""0x4D25A0 CUIControlBase::SetInactiveRender(this, BOOL) -- the control's
"render while inactive" flag setter.

Evidence docs/evidence/4D25A0.md: store of the argument into the flag at
this+0x32 -- m_bInactiveRender (/* 0032 */, src/CUIControlBase.h:70).
Ours is the same plain store (our disasm: mov dword ptr [ecx+0x32],eax
@0x7EDD50).  field_mapped stays OFF: our PDB carries TWO full
CUIControlBase records (ti=0x6B8A sizeof 84, flag at 0x34 -- wrong;
ti=0x1C1EC sizeof 82, flag at 0x32 -- matches the pack(2) codegen),
and layout.py's classes.setdefault keeps the FIRST one, so a mapped
compare would "correct" the exe's 0x32 store to 0x34 and DIFF against
our matching 0x32 store.  Comparing raw writes pins the actual store
offset on both sides.  Sets drive 0, 1, and a non-boolean 2 to catch
any masking difference between the sides.
"""

import struct

CASE = {
    'name': 'CUIControlBase::SetInactiveRender',
    'short': 'UIControlBase::SetInactiveRender',
    'exe': 0x4D25A0,
    'ours': '?SetInactiveRender@CUIControlBase@@UAEXH@Z',
    'convention': 'thiscall',
    'this_class': 'CUIControlBase',
    'this_size': 0x60,
    'members': ('m_bInactiveRender',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x60)
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60,
                [('bInactiveRender', a0, 4, 'val')])
    m.set_arg('bInactiveRender', 0, struct.pack('<i', inp['bInactiveRender']))
    return m


SETS = {
    'set1-zero':  dict(bInactiveRender=0),
    'set2-one':   dict(bInactiveRender=1),
    'set3-two':   dict(bInactiveRender=2),
}
