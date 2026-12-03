"""0x6C5AD0 CGameAnimationTypeCharacter::GetCurrentSequenceAndFrame(this, pnSequence, pnFrame)

Evidence docs/evidence/6C5AD0.md: *param_1 = *(word*)(*(int*)(this+0x414)
+ 0xC6) ; *param_2 = *(word*)(*(int*)(this+0x414) + 0xC4) ; return 1 --
sequence then frame stored THROUGH the argument pointers as 16-bit
words (that order), the values read from the current vidcell's
m_nCurrentSequence / m_nCurrentFrame, TRUE in AL.  One body shared by
the character vtables at slot 51 (0xCC), reached through vtable entry
0x85B8B0 -- the case drives the function directly.

Sibling of 0x6C2D70 (MonsterAnkheg, case c6c2d70, measured EAX
0x12000E01 constant: AL carries the return, the upper bytes are dead
vidcell-pointer residue from the mov-ax sequence -- exe returns through
AL, not a full eax=1), so 'returns': 'u8'.  Our port (fixed to SHORT&
refs in a2544460e -- before that the stores fell into the callers'
discarded copies) stores the same two words through the references and
returns TRUE; the case compares 'u8' for the same residue reason.

The vidcell pointer is seeded with the runner's vidcell sentinel and
its 0xC4/0xC6 word pair with the set's values; the argument blocks are
pre-poisoned with 0xCC so the 16-bit stores must leave the upper bytes
untouched.
"""

import struct

from cases import SENT


CASE = {
    'name': 'CGameAnimationTypeCharacter::GetCurrentSequenceAndFrame',
    'short': 'Character::GetSeqAndFrame',
    'exe': 0x6C5AD0,
    'ours': 'CGameAnimationTypeCharacter::GetCurrentSequenceAndFrame',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x1450,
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
    this = blk_alloc(0x1450)
    seq = blk_alloc(4)
    frm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1450,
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
