"""0x55D180 CGameAnimationType::SetSequence(this, SHORT nSequence).

Evidence docs/evidence/55D180.md: exe `movw 0x4(%esp),%ax; ret 4` (8 B) --
the base virtual's identity stub: returns the 16-bit argument unchanged and
touches nothing.  Ours (src/CGameAnimationType.cpp, `// 0x55D180`) is
`return nSequence;`, the same SHORT return.  The argument is a 4-byte stack
slot (dword block, low word = the SHORT); sets sweep zero, positive, sign
magic boundaries.  returns 'u16' masks AX to the SHORT; no reads, no writes,
no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::SetSequence',
    'short': 'CGameAnimationType::SetSequence',
    'exe': 0x55D180,
    'ours': ('map', '?SetSequence@CGameAnimationType@@UAEFF@Z'),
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
    this = blk_alloc(CASE['this_size'])
    seq = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSequence', seq, 4, 'val')])
    m.set_arg('nSequence', 0, struct.pack('<I', inp['seq'] & 0xFFFF))
    return m


SETS = {
    'seq-0': dict(seq=0),
    'seq-1': dict(seq=1),
    'seq-5': dict(seq=5),
    'seq-7fff': dict(seq=0x7FFF),
    'seq-8000': dict(seq=0x8000),
    'seq-neg1': dict(seq=0xFFFF),
}
