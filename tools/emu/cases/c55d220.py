"""0x55D220 CGameAnimationType::GetCurrentSequenceAndFrame(this,
SHORT& nSequence, SHORT& nFrame) -- the base virtual's FALSE arm.

Evidence docs/evidence/55D220.md: five bytes, `xor al,al; ret 8` -- a
constant FALSE return that touches no memory (neither argument pointer
is written, no field is read). Ours (src/CGameAnimationType.cpp:431)
returns FALSE with the same signature; the reference args are passed
as 'ref' blocks prefilled with a sentinel so a stray write would DIFF.
Returns 'u8' (BOOLEAN; upper EAX bits are dead residue).
"""

CASE = {
    'name': 'CGameAnimationType::GetCurrentSequenceAndFrame',
    'short': 'AnimType::GetSeqFrame',
    'exe': 0x55D220,
    'ours': 'CGameAnimationType::GetCurrentSequenceAndFrame',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    seq = blk_alloc(4)
    frm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSequence', seq, 4, 'ref'), ('nFrame', frm, 4, 'ref')])
    m.uc.mem_write(seq, bytes([0x55, 0xAA, 0x55, 0xAA]))
    m.uc.mem_write(frm, bytes([0xAA, 0x55, 0xAA, 0x55]))
    return m


SETS = {
    'set1-zero': dict(),
}
