"""0x55DBC0 CGameAnimationTypeEffect::SetSequence(this, SHORT nSequence) --
sequence setter for the effect animation type.

Evidence docs/evidence/55DBC0.md: `mov ax,7; ret 4` -- every animation
of this type snaps to CGAMESPRITE_SEQ_READY (7) regardless of the
requested sequence; the argument is popped and never read.  Ours
(src/CGameAnimationTypeEffect.cpp:547) `return CGAMESPRITE_SEQ_READY;`
with the same ignored SHORT parameter (mangled UAEFF).  returns 'u16'
pins the WORD EAX; sets drive the ignored argument with 0 and a real
sequence number to show it never leaks into the result.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeEffect::SetSequence',
    'short': 'AnimationTypeEffect::SetSequence',
    'exe': 0x55DBC0,
    'ours': '?SetSequence@CGameAnimationTypeEffect@@UAEFF@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('nSequence', a0, 4, 'val')])
    m.set_arg('nSequence', 0, struct.pack('<h', inp['nSequence']))
    return m


SETS = {
    'set1-zero':      dict(nSequence=0),
    'set2-seq-518':   dict(nSequence=518),
    'set3-neg':       dict(nSequence=-2),
}
