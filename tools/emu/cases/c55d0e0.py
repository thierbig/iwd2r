"""0x55D0E0 CGameAnimationType::SetMoveScale(this, BYTE scale).

Evidence docs/evidence/55D0E0.md: exe `movb 0x4(%esp),%al; movb %al,0x7(%ecx);
ret 4` (10 B) -- a pure setter that stores the low byte of the argument into
m_moveScaleCurrent (exe +0x7) and returns void.  Ours (src/CGameAnimationType.cpp,
`// 0x55D0E0`) is `m_moveScaleCurrent = scale;`, the same thiscall byte store.
The argument block is a 4-byte slot whose low byte is the BYTE argument (the
larger patterns also pin that only the low byte lands).  The write is compared
through field_map at m_moveScaleCurrent's live per-side offset (ctx['off']).
No reads, no calls; returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::SetMoveScale',
    'short': 'CGameAnimationType::SetMoveScale',
    'exe': 0x55D0E0,
    'ours': ('map', '?SetMoveScale@CGameAnimationType@@UAEXE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType',
    'this_size': 0x400,
    'members': ('m_moveScaleCurrent',),
    'field_mapped': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    scale = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('scale', scale, 4, 'val')])
    m.set_arg('scale', 0, struct.pack('<I', inp['scale']))
    return m


SETS = {
    'scale-5a': dict(scale=0x5A),
    'scale-00': dict(scale=0x00),
    'scale-ff': dict(scale=0xFF),
    'scale-hi-ignored': dict(scale=0x12345678),
}
