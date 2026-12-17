"""0x55D800 CGameAnimationType84EEB8::ChangeDirection(SHORT).

One-line setter (survey-101c row 0x55d800): `mov ax,[esp+4]; mov [this+
0x5E4],ax; ret 4` -- m_currentBamDirection = nDirection, nothing else.
field_map normalizes the WORD store across the offset pair (exe 0x5E4 /
ours 0x5DE, the class's -6 shift).  Sets drive sign-extension of the
SHORT arg into the 16-bit field: positive, zero, negative.
"""

import struct

CASE = {
    'name': 'CGameAnimationType84EEB8::ChangeDirection',
    'short': 'CGameAnimationType84EEB8::ChangeDirection',
    'exe': 0x55d800,
    'ours': ('map', '?ChangeDirection@CGameAnimationType84EEB8@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 0x680,
    'members': ('m_currentBamDirection',),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    arg = blk_alloc(4)
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, struct.pack('<I', inp['n']))
    return m


SETS = {
    'pos': dict(n=3),
    'zero': dict(n=0),
    'neg': dict(n=0xFFFB),
}
