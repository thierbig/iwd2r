"""0x700FE0 CGameSprite::GetNumSounds(SHORT offset, SHORT max) -> SHORT
(exe end 0x701098, ret 8).

With a sound set (m_secondarySounds not empty) the answer is max.  Without one
the m_speech strrefs from offset on are counted up to the first unused slot,
which is -1 (0x701061) or 0 (0x701066).  Ours stopped only at -1 until
2026-12-25 (the 'zero-*' sets DIFF on that build).  No callee is stubbed: the
CResRef comparison and the CString temporary run for real on both sides.
"""

import struct

CASE = {
    'name': 'CGameSprite::GetNumSounds',
    'short': 'GetNumSounds',
    'exe': 0x700FE0,
    'ours': 'CGameSprite::GetNumSounds',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x7300,
    'members': ('m_baseStats', 'm_secondarySounds'),
    'field_mapped': True,
    'strings': [],
    'extra': {},
    'returns': 'u16',
}

SPEECH = 0xA4       # CCreatureFileHeader::m_speech, a file layout


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    a, b = blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('offset', a, 4, 'val'), ('max', b, 4, 'val')])
    off = ctx['off'][side]
    m.set_arg('offset', 0, struct.pack('<i', inp['offset']))
    m.set_arg('max', 0, struct.pack('<i', inp['max']))
    m.set_this(off['m_secondarySounds'], inp.get('set', b'').ljust(8, b'\0'))
    for i, v in enumerate(inp.get('speech', ())):
        m.set_this(off['m_baseStats'] + SPEECH + 4 * (inp['offset'] + i),
                   struct.pack('<I', v & 0xFFFFFFFF))
    return m


SETS = {
    'sound-set': dict(offset=15, max=7, set=b'MALE1', speech=[-1]),
    'all-used': dict(offset=7, max=2, speech=[100, 101, 102]),
    'none-used': dict(offset=15, max=7, speech=[-1] * 7),
    'stops-at-minus-one': dict(offset=15, max=7, speech=[5, 6, -1, 8]),
    'zero-first': dict(offset=22, max=7, speech=[0, 9, 9]),
    'zero-third': dict(offset=22, max=7, speech=[5, 6, 0, 8, 9, 10, 11]),
    'max-zero': dict(offset=22, max=0, speech=[5]),
    'max-negative': dict(offset=22, max=-1, speech=[5]),
}
