"""0x6D3DB0 CGameAnimationTypeCharacterOld::GetCurrentSequenceAndFrame(this, pnSequence, pnFrame)

Evidence docs/evidence/6D3DB0.md: same shape as 0x6C5AD0 but the
current vidcell lives at this+0x410: *param_1 = *(word*)(*(int*)
(this+0x410) + 0xC6) ; *param_2 = *(word*)(*(int*)(this+0x410) + 0xC4) ;
return 1 -- sequence then frame stored THROUGH the argument pointers as
16-bit words (that order), read from the vidcell's
m_nCurrentSequence / m_nCurrentFrame, TRUE in AL.  Reached through
vtable entry 0x85B984 (slot 51, 0xCC); the case drives the function
directly.

Sibling of 0x6C2D70 / 0x6C5AD0 (cases c6c2d70 / c6c5ad0): the exe
returns through AL with dead vidcell-pointer residue in the upper EAX
bytes, so 'returns': 'u8'.  Our port (src/CGameAnimationTypeCharacter
Old.cpp:399, SHORT& refs since a2544460e) stores the same two words
through the references and returns TRUE.

The vidcell pointer is seeded with the runner's vidcell sentinel and
its 0xC4/0xC6 word pair with the set's values; the argument blocks are
pre-poisoned with 0xCC so the 16-bit stores must leave the upper bytes
untouched.
"""

import struct

from cases import SENT


CASE = {
    'name': 'CGameAnimationTypeCharacterOld::GetCurrentSequenceAndFrame',
    'short': 'CharacterOld::GetSeqAndFrame',
    'exe': 0x6D3DB0,
    'ours': 'CGameAnimationTypeCharacterOld::GetCurrentSequenceAndFrame',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34B8,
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
    this = blk_alloc(0x34B8)
    seq = blk_alloc(4)
    frm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x34B8,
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
