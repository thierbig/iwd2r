"""0x6C2D70 CGameAnimationTypeMonsterAnkheg::GetCurrentSequenceAndFrame(this, pnSequence, pnFrame)

Evidence docs/evidence/6C2D70.md: *param_1 = *(word*)(*(int*)(this+0x402)
+ 0xC6) ; *param_2 = *(word*)(*(int*)(this+0x402) + 0xC4) ; return 1 --
sequence then frame stored THROUGH the argument pointers as 16-bit
words (that order), the values read from the current vidcell's
m_nCurrentSequence / m_nCurrentFrame, and TRUE in AL -- the measured
exe EAX is 0x12000E01, constant across sets (upper bits are dead
address residue from the this+0x402 load), so the case compares 'u8'.
One body shared by six vtables
at slot 51 (0xCC): Monster 0x85B138, MonsterLarge16 0x85B3B4,
MonsterMulti 0x85B488, MonsterQuadrant 0x85B560, MonsterLayered
0x85B634, MonsterAnkheg 0x85B7DC -- the case drives the Ankheg copy.

The evidence NOTE records the known divergence this case exists to
measure: our port declared SHORT VALUE parameters, so the stores fell
into the caller's discarded copies and only TRUE reached the caller
(no callers exist in our tree, which is how the divergence survived).
Expected behaviour is therefore the exe's: two 16-bit stores through
the argument pointers in sequence-then-frame order, upper poison bytes
of each argument block untouched, EAX 1 ('returns': 'u32', BOOLEAN).
The vidcell pointer is seeded with the runner's vidcell sentinel and
its 0xC4/0xC6 word pair with the set's values.
"""

import struct

from cases import SENT


CASE = {
    'name': 'CGameAnimationTypeMonsterAnkheg::GetCurrentSequenceAndFrame',
    'short': 'Ankheg::GetSeqAndFrame',
    'exe': 0x6C2D70,
    'ours': 'CGameAnimationTypeMonsterAnkheg::GetCurrentSequenceAndFrame',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterAnkheg',
    'this_size': 0xE60,
    'members': ('m_currentVidCell',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses on both sides
    off = ctx['off'][side]
    this = blk_alloc(0xE60)
    seq = blk_alloc(4)
    frm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xE60,
                [('nSequence', seq, 4, 'ref'), ('nFrame', frm, 4, 'ref')])
    m.set_arg('nSequence', 0, b'\xCC\xCC\xCC\xCC')
    m.set_arg('nFrame', 0, b'\xCC\xCC\xCC\xCC')
    m.set_this(off['m_currentVidCell'], struct.pack('<I', SENT['vidcell']))
    # frame word at +0xC4, sequence word at +0xC6 (adjacent: one write)
    m.uc.mem_write(SENT['vidcell'] + 0xC4,
                   struct.pack('<hh', inp['frame'], inp['seq']))
    return m


SETS = {
    'set1-typical':   dict(seq=5, frame=7),
    'set2-negative':  dict(seq=-1, frame=32767),
    'set3-small':     dict(seq=1, frame=2),
    'set4-zeros':     dict(seq=0, frame=0),
    'set5-edge':      dict(seq=0x7FFF, frame=-32768),
}
