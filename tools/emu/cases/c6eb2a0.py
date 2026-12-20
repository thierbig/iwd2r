"""0x6EB2A0 CGameAnimationTypeMonsterIcewindNew::IsEndOfSequence(this)

docs/evidence/6EB2A0.md: UTIL_ASSERT(m_currentVidCell != NULL) (Include\\ObjAnimation.h
line 2342), then a tail-forward to CVidCell::IsEndOfSequence(FALSE)
(0x7AE010, BOOLEAN in EAX passed straight through).  The cell pointer is
planted at each side's LIVE offset (ctx['off']: exe from the src headers,
ours from the build PDB -- field_mapped normalizes the plant).
CVidCell::IsEndOfSequence is stubbed on BOTH sides by address/map name
(`?IsEndOfSequence@CVidCell@@QAEHE@Z`), its ret pinned per set -- the
compared behavior is the forward itself: assert-no-call, this reload, one
BOOLEAN arg pushed, tail return of the stub's ret.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewindNew::IsEndOfSequence',
    'short': 'MonsterIcewindNew::IsEndOfSequence',
    'exe': 0x6eb2a0,
    'ours': 'CGameAnimationTypeMonsterIcewindNew::IsEndOfSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewindNew',
    'this_size': 0x3500,
    'members': ('m_currentVidCell',),
    'field_mapped': True,
    'extra': {
        'eos_orig': 0x7ae010,
        'eos_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    cell_off = ctx['off'][side]['m_currentVidCell']
    BLK_PTR[0] = BLK_LO
    cell = blk_alloc(0x10)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this + cell_off, struct.pack('<I', cell))
    m.add_stub(dict(name='CVidCell::IsEndOfSequence', kind='code',
                    addr=addrs['eos_' + side], conv='thiscall',
                    nargs=1, pop=4, default={'ret': inp['eos']}))
    return m


_W = dict(eos=1)
SETS = {
    'end': dict(_W, eos=1),
    'not-end': dict(_W, eos=0),
}
