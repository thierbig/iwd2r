"""0x55D260 CGameAnimationType84EEB8::IsEndOfSequence().

One-line forward (survey-101c row 0x55d260): UTIL_ASSERT(m_currentVidCell
!= NULL) then `mov ecx,[this+0x3FE]; push 0; call CVidCell::IsEndOfSequence`.
Ours is the same forward at its own offset.  The cell pointer is planted
at each side's LIVE offset (ctx['off']: exe from the src headers, ours
from the build PDB -- nothing pinned; field_map normalizes the plant).
Task 107 packed the base class; ours' derived class still compiles at
default alignment, a uniform +2 (ours m_currentVidCell 0x400 vs exe
0x3FE, see task-103g-report), so the plant stays per-side.
CVidCell::IsEndOfSequence is stubbed on BOTH sides by address/map name
(`?IsEndOfSequence@CVidCell@@QAEHE@Z`), its ret pinned per set -- so
the compared behavior is the forward itself: assert-no-call, this
reload, one BOOLEAN arg pushed, tail return of the stub's ret.
"""

import struct

CASE = {
    'name': 'CGameAnimationType84EEB8::IsEndOfSequence',
    'short': 'CGameAnimationType84EEB8::IsEndOfSequence',
    'exe': 0x55d260,
    'ours': ('map', '?IsEndOfSequence@CGameAnimationType84EEB8@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 0x680,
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

    # per-side live offset (run.py fills ctx['off']; nothing pinned)
    cell_off = ctx['off'][side]['m_currentVidCell']
    BLK_PTR[0] = BLK_LO
    cell = blk_alloc(0x10)
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.uc.mem_write(this + cell_off, struct.pack('<I', cell))
    # plain stubs read their return through spec['default']['ret']
    # (machine.py's stub chain overwrites the top-level 'ret' with
    # default.get('ret', 0) for the plain action)
    m.add_stub(dict(name='CVidCell::IsEndOfSequence', kind='code',
                    addr=addrs['eos_' + side], conv='thiscall',
                    nargs=1, pop=4, default={'ret': inp['eos']}))
    return m


_W = dict(eos=1)
SETS = {
    'end': dict(_W, eos=1),
    'not-end': dict(_W, eos=0),
}
