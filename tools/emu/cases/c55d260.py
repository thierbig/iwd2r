"""0x55D260 CGameAnimationType84EEB8::IsEndOfSequence().

One-line forward (survey-101c row 0x55d260): UTIL_ASSERT(m_currentVidCell
!= NULL) then `mov ecx,[this+0x3FE]; push 0; call CVidCell::IsEndOfSequence`.
Ours is the same forward at its own -6 offset (m_currentVidCell 0x3F8,
asserted live from the PDB).  The cell pointer is planted at the offset
pair (field_map normalizes the plant); CVidCell::IsEndOfSequence is
stubbed on BOTH sides by address/map name (`?IsEndOfSequence@CVidCell@@
QAEHE@Z`), its ret pinned per set -- so the compared behavior is the
forward itself: assert-no-call, this reload, one BOOLEAN arg pushed,
tail return of the stub's ret.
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
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, CASE['this_class'])
        cell_off = offs['m_currentVidCell'][0]
        assert cell_off == 0x3F8, hex(cell_off)
    else:
        cell_off = 0x3FE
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
